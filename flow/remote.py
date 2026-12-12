"""Phone remote: a tiny web server on the local network plus the QR code that opens it.

The server speaks plain HTTP from the standard library (no extra packages). Everything needs the
secret token that is baked into the QR code, so only a phone that scanned it can steer the player.
`RemoteHub` knows nothing about Qt (it is unit-tested on its own); `RemoteControl` is the QObject
that the interface talks to.
"""
from __future__ import annotations

import collections
import hmac
import itertools
import json
import mimetypes
import os
import re
import secrets
import shutil
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable
from urllib.parse import parse_qs, quote, unquote, urlparse

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from .constants import APP_NAME, FLOW_PALETTES, FX_PRESETS, MEDIA_EXTS
from .glyphs import ICONS
from .paths import data_dir, resource_path
from .qr import MAX_BYTES, make_matrix
from .remote_page import PAGE

DEFAULT_PORT = 8765
PORT_TRIES = 20
ACTIVE_SECS = 6.0          # a phone counts as connected while it polled this recently
MAX_BODY = 4096
# files a phone may send: media and subtitles only (never programs or scripts)
UPLOAD_EXTS = set(MEDIA_EXTS) | {"srt", "ass", "ssa", "vtt", "sub"}
MAX_UPLOAD = 24 * 1024 ** 3          # 24 GB per file
KEEP_FREE = 512 * 1024 ** 2          # always leave this much disk free
CHUNK = 1024 * 1024
STREAM_FIRST = 512 * 1024             # a small first piece so playback starts at once
STREAM_CHUNK = 2 * 1024 * 1024        # then bigger pieces, always one piece ahead of the player
STREAM_WAIT = 25.0                    # give up on a piece the phone doesn't send within this many seconds
STREAM_LOST = 60.0                    # a stream whose phone stopped polling this long ago is closed
MAX_STREAMS = 12


def safe_name(raw: str) -> str:
    """A file name that cannot escape the upload folder or confuse the OS."""
    name = os.path.basename(unquote(raw or "").replace("\\", "/")).strip(" .")
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    if len(name) > 150:
        stem, dot, ext = name.rpartition(".")
        name = (stem[:140] + dot + ext) if dot else name[:150]
    return name


def clean_partials(folder: str, days: float = 1):
    """Remove half-finished downloads (.part) left behind by a lost connection. Saved files are never touched."""
    try:
        now = time.time()
        for f in os.listdir(folder):
            fp = os.path.join(folder, f)
            if f.endswith(".part") and os.path.isfile(fp) and now - os.path.getmtime(fp) > days * 86400:
                os.remove(fp)
    except OSError:
        pass


# commands a phone may send -> expected value type (None = no value)
COMMANDS = {
    "toggle": None, "play": None, "pause": None, "next": None, "prev": None, "mute": None,
    "repeat": None, "shuffle": None, "startOver": None,
    "seek": int, "seekBy": int, "volume": float, "speed": float,
    "subtitle": int, "audio": int, "playIndex": int, "continueRecent": int, "openRecent": int,
    # play / queue a search result by the key the search gave the phone (never a path)
    "playKey": "key", "queueKey": "key",
    # picture: a preset by name, or one slider at a time
    "fxPreset": str,
    "fxBrightness": float, "fxContrast": float, "fxSaturation": float, "fxWarmth": float, "fxVignette": float,
}
# allowed range of each picture slider (same as the sliders in the player)
FX_RANGES = {"fxBrightness": (-0.3, 0.3), "fxContrast": (-0.3, 0.5), "fxSaturation": (-0.6, 0.8),
             "fxWarmth": (-1.0, 1.0), "fxVignette": (0.0, 1.0)}


# the app's own glyphs, handed to the phone page so both look the same
_ICONS_JSON = json.dumps(ICONS)


def lan_addresses() -> list[str]:
    """IPv4 addresses this computer can be reached on, the one used for internet traffic first."""
    found: list[str] = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.2)
        s.connect(("10.255.255.255", 1))           # no packet is sent; this only picks the interface
        found.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if ip not in found:
                found.append(ip)
    except OSError:
        pass
    good = [ip for ip in found if not ip.startswith(("127.", "169.254.", "0."))]
    return good or ["127.0.0.1"]


_PROBE = bytes(512 * 1024)


class _Stream:
    __slots__ = ("name", "size", "ctype", "sent", "last_poll")

    def __init__(self, name: str, size: int):
        self.name, self.size, self.sent = name, size, 0
        self.ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        self.last_poll = time.monotonic()


class _QuietServer(ThreadingHTTPServer):
    """A phone that closes its connection mid-request (screen off, Wi-Fi switch) is normal, not an error."""
    daemon_threads = True

    def handle_error(self, request, client_address):
        import sys
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError, OSError)):
            return
        super().handle_error(request, client_address)


class RemoteHub:
    """The HTTP side. `on_command(name, value)` is called from a server thread."""

    def __init__(self, on_command: Callable[[str, object], None], logo_path: str = "",
                 upload_dir: str = "", on_upload: Callable[[str, str], None] | None = None,
                 on_stream: Callable[[str, str, str], None] | None = None,
                 on_search: Callable[[str], dict] | None = None):
        self._on_search = on_search
        self._on_command = on_command
        self._upload_dir = upload_dir
        self._on_upload = on_upload
        self._on_stream = on_stream
        self._cv = threading.Condition()
        self._jobs: collections.deque = collections.deque()      # pieces the player wants: (sid, rid, start, end)
        self._waits: dict[int, dict] = {}
        self._streams: dict[str, _Stream] = {}
        self._rid = itertools.count(1)
        self._logo_path = logo_path
        self._lock = threading.Lock()
        self._state: dict = {}
        self._seen: dict[str, float] = {}
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.token = ""
        self.port = 0

    # -- lifecycle ------------------------------------------------------------------------
    @property
    def running(self) -> bool:
        return self._server is not None

    def start(self, token: str, port: int = DEFAULT_PORT, host: str = "0.0.0.0") -> int:
        self.stop()
        hub = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            timeout = 20                          # drop idle keep-alive connections
            server_version = "FlowRemote"

            def log_message(self, *a):            # keep the console quiet
                pass

            def _send(self, code: int, body: bytes, ctype: str = "application/json"):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.end_headers()
                self.wfile.write(body)

            def _authed(self, query: dict) -> bool:
                got = self.headers.get("X-Flow-Token") or (query.get("t") or [""])[0]
                return hub.token_ok(got)

            def _stream_reply(self, head_only: bool):
                parts = urlparse(self.path).path.split("/")           # ['', 'stream', sid, name]
                st = hub._streams.get(parts[2]) if len(parts) >= 4 else None
                if st is None:
                    self._send(404, b"{}")
                    return
                size, start, end, status = st.size, 0, st.size - 1, 200
                rng = (self.headers.get("Range") or "").strip()
                if rng:
                    m = re.match(r"bytes=(\d*)-(\d*)$", rng)
                    if not m or (m.group(1) == "" and m.group(2) == ""):
                        status = 200
                    else:
                        a, b = m.groups()
                        if a == "":
                            start = max(0, size - int(b))
                        else:
                            start = int(a)
                            if b:
                                end = min(int(b), size - 1)
                        if start > end or start >= size:
                            self.send_response(416)
                            self.send_header("Content-Range", f"bytes */{size}")
                            self.send_header("Content-Length", "0")
                            self.end_headers()
                            return
                        status = 206
                self.send_response(status)
                self.send_header("Content-Type", st.ctype)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(end - start + 1))
                if status == 206:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if head_only:
                    return
                self.connection.settimeout(120)       # a paused player may leave the socket idle for a while
                sid, pos = parts[2], start
                ahead = hub._request(sid, pos, min(pos + STREAM_FIRST - 1, end))
                try:
                    while pos <= end:
                        data = hub._await(ahead)
                        if not data:
                            raise ConnectionError("phone did not send the next piece")
                        nxt = pos + len(data)
                        ahead = hub._request(sid, nxt, min(nxt + STREAM_CHUNK - 1, end)) if nxt <= end else 0
                        self.wfile.write(data)
                        pos = nxt
                except OSError:
                    hub._cancel(ahead)
                    self.close_connection = True

            def do_HEAD(self):
                if self.path.startswith("/stream/"):
                    self._stream_reply(True)
                else:
                    self._send(404, b"{}")

            def do_GET(self):
                u = urlparse(self.path)
                q = parse_qs(u.query)
                if u.path.startswith("/stream/"):             # the player's own address: the secret is in the path
                    self._stream_reply(False)
                    return
                if not self._authed(q):
                    self._send(403, b"<h3 style='font-family:sans-serif'>Scan the QR code in Flow~ again.</h3>", "text/html; charset=utf-8")
                    return
                hub.touch(self.client_address[0])
                if u.path == "/":
                    self._send(200, hub.page().encode(), "text/html; charset=utf-8")
                elif u.path == "/font.ttf":
                    name = "JetBrainsMono-SemiBold.ttf" if (q.get("w") or [""])[0] == "600" else "JetBrainsMono-Medium.ttf"
                    try:
                        with open(resource_path("fonts/" + name), "rb") as f:
                            self._send(200, f.read(), "font/ttf")
                    except OSError:
                        self._send(404, b"{}")
                elif u.path == "/api/state":
                    self._send(200, json.dumps(hub.state()).encode())
                elif u.path == "/api/search":
                    text = (q.get("q") or [""])[0][:200]
                    out = hub._on_search(text) if hub._on_search else {"results": [], "hints": [], "status": ""}
                    self._send(200, json.dumps(out).encode())
                elif u.path == "/api/probe":                      # for the phone's speed meter
                    self._send(200, _PROBE, "application/octet-stream")
                elif u.path == "/api/stream/poll":
                    job = hub.stream_poll()
                    self._send(200, json.dumps(job or {"idle": True}).encode())
                elif u.path == "/logo.png":
                    try:
                        with open(hub._logo_path, "rb") as f:
                            self._send(200, f.read(), "image/png")
                    except OSError:
                        self._send(404, b"{}")
                else:
                    self._send(404, b"{}")

            def do_POST(self):
                u = urlparse(self.path)
                if not self._authed(parse_qs(u.query)):
                    self._send(403, b"{}")
                    return
                hub.touch(self.client_address[0])
                qs = parse_qs(u.query)
                if u.path == "/api/stream/open":
                    try:
                        size = int((qs.get("size") or ["0"])[0])
                    except ValueError:
                        size = 0
                    code, msg = hub.stream_open((qs.get("name") or [""])[0], size, (qs.get("mode") or ["play"])[0])
                    self._send(code, json.dumps(msg).encode())
                    return
                if u.path == "/api/stream/close":
                    hub.stream_close((qs.get("sid") or [""])[0])
                    self._send(200, b'{"ok":true}')
                    return
                if u.path == "/api/stream/data":
                    try:
                        n = int(self.headers.get("Content-Length") or 0)
                    except ValueError:
                        n = -1
                    if n < 0 or n > STREAM_CHUNK * 2:
                        self.close_connection = True
                        self._send(413, b"{}")
                        return
                    body = self.rfile.read(n) if n else b""
                    ok = hub.stream_data((qs.get("sid") or [""])[0], int((qs.get("rid") or ["0"])[0] or 0),
                                         None if self.headers.get("X-Error") else body)
                    self._send(200 if ok else 410, b"{}")
                    return
                if u.path == "/api/upload":
                    try:
                        size = int(self.headers.get("Content-Length") or 0)
                    except ValueError:
                        size = 0
                    code, msg = hub.receive(self.rfile, size,
                                            (parse_qs(u.query).get("name") or [""])[0],
                                            (parse_qs(u.query).get("mode") or ["play"])[0])
                    if code != 200:
                        self.close_connection = True          # the unread body would confuse the next request
                    self._send(code, json.dumps(msg).encode())
                    return
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    if n > MAX_BODY:
                        raise ValueError("too big")
                    data = json.loads(self.rfile.read(n) or b"{}")
                    ok = u.path == "/api/cmd" and hub.command(str(data.get("cmd", "")), data.get("value"))
                except (ValueError, TypeError):
                    ok = False
                if not ok:
                    self._send(400, b'{"ok":false}')
                    return
                self._send(200, json.dumps({"ok": True, "state": hub.state()}).encode())

        last_err = None
        for p in range(port, port + PORT_TRIES):
            try:
                srv = _QuietServer((host, p), Handler)
            except OSError as e:
                last_err = e
                continue
            srv.daemon_threads = True
            self._server = srv
            self.port = p
            self.token = token
            self._thread = threading.Thread(target=srv.serve_forever, name="flow-remote", daemon=True)
            self._thread.start()
            return p
        raise OSError(f"no free port from {port} to {port + PORT_TRIES - 1}: {last_err}")

    def stop(self):
        srv, self._server = self._server, None
        if srv is not None:
            try:
                srv.shutdown()
                srv.server_close()
            except OSError:
                pass
        for sid in list(self._streams):
            self.stream_close(sid)
        with self._cv:
            self._cv.notify_all()
        self.port = 0
        self._seen.clear()

    def receive(self, rfile, length: int, raw_name: str, mode: str = "play") -> tuple[int, dict]:
        """Store a file sent by the phone, then tell the app. Returns (HTTP status, JSON body)."""
        name = safe_name(raw_name)
        ext = name.rpartition(".")[2].lower() if "." in name else ""
        if not self._upload_dir or not name:
            return 400, {"ok": False, "error": "bad name"}
        if ext not in UPLOAD_EXTS:
            return 415, {"ok": False, "error": "That file type can\u2019t be played"}
        if length <= 0:
            return 411, {"ok": False, "error": "empty file"}
        if length > MAX_UPLOAD:
            return 413, {"ok": False, "error": "file is too big"}
        try:
            os.makedirs(self._upload_dir, exist_ok=True)
            if shutil.disk_usage(self._upload_dir).free < length + KEEP_FREE:
                return 507, {"ok": False, "error": "Not enough free space on the computer"}
        except OSError:
            return 500, {"ok": False, "error": "can\u2019t write on the computer"}
        stem, dot, e = name.rpartition(".")
        final = os.path.join(self._upload_dir, name)
        n = 1
        while os.path.exists(final):                                  # never overwrite an earlier file
            final = os.path.join(self._upload_dir, f"{stem} ({n}).{e}")
            n += 1
        part = final + ".part"
        left = length
        try:
            with open(part, "wb") as f:
                while left > 0:
                    b = rfile.read(min(CHUNK, left))
                    if not b:
                        raise ConnectionError("phone stopped sending")
                    f.write(b)
                    left -= len(b)
            os.replace(part, final)
        except OSError as e:
            try:
                os.remove(part)
            except OSError:
                pass
            return 400, {"ok": False, "error": str(e)}
        if self._on_upload:
            self._on_upload(final, "queue" if mode == "queue" else "play")
        return 200, {"ok": True, "name": os.path.basename(final)}

    # -- streaming straight from the phone ----------------------------------------------------
    def stream_open(self, raw_name: str, size: int, mode: str = "play") -> tuple[int, dict]:
        name = safe_name(raw_name)
        ext = name.rpartition(".")[2].lower() if "." in name else ""
        if ext not in MEDIA_EXTS:
            return 415, {"ok": False, "error": "That file type can\u2019t be played"}
        if size <= 0:
            return 411, {"ok": False, "error": "empty file"}
        if len(self._streams) >= MAX_STREAMS or not self.running:
            return 429, {"ok": False, "error": "too many streams open"}
        sid = secrets.token_urlsafe(16)
        self._streams[sid] = _Stream(name, size)
        if self._on_stream:
            self._on_stream(f"http://127.0.0.1:{self.port}/stream/{sid}/{quote(name)}", "queue" if mode == "queue" else "play", name)
        return 200, {"ok": True, "sid": sid}

    def _request(self, sid: str, start: int, end: int) -> int:
        rid = next(self._rid)
        self._waits[rid] = {"ev": threading.Event(), "data": None, "sid": sid}
        with self._cv:
            self._jobs.append((sid, rid, start, end))
            self._cv.notify()
        return rid

    def _await(self, rid: int):
        w = self._waits.get(rid)
        if not w:
            return None
        ok = w["ev"].wait(STREAM_WAIT)
        self._waits.pop(rid, None)
        return w["data"] if ok else None

    def _cancel(self, rid: int):
        self._waits.pop(rid, None)
        with self._cv:
            self._jobs = collections.deque(j for j in self._jobs if j[1] != rid)

    def stream_poll(self, timeout: float = 20.0):
        """The phone asks "what do you need from me?". Blocks until the player wants a piece."""
        now = time.monotonic()
        for st in list(self._streams.values()):
            st.last_poll = now
        with self._cv:
            if not self._jobs:
                self._cv.wait(timeout)
            if self._jobs:
                sid, rid, start, end = self._jobs.popleft()
                return {"sid": sid, "rid": rid, "start": start, "end": end}
        return None

    def stream_data(self, sid: str, rid: int, data) -> bool:
        w = self._waits.get(rid)
        st = self._streams.get(sid)
        if not w or st is None:
            return False
        w["data"] = data or None
        st.sent += len(data or b"")
        w["ev"].set()
        return True

    def stream_close(self, sid: str):
        self._streams.pop(sid, None)
        for rid, w in list(self._waits.items()):
            if w["sid"] == sid:
                w["data"] = None
                w["ev"].set()

    def reap_streams(self):
        """Close streams whose phone has gone away (page closed, screen locked, Wi-Fi lost)."""
        now = time.monotonic()
        for sid, st in list(self._streams.items()):
            if now - st.last_poll > STREAM_LOST:
                self.stream_close(sid)

    def stream_count(self) -> int:
        return len(self._streams)

    def page(self) -> str:
        return PAGE.replace("__TOKEN__", self.token).replace("__ICONS__", _ICONS_JSON)

    # -- shared state -----------------------------------------------------------------------
    def token_ok(self, got: str) -> bool:
        return bool(self.token) and hmac.compare_digest(got.encode(), self.token.encode())

    def touch(self, ip: str):
        self._seen[ip] = time.monotonic()

    def clients(self) -> int:
        now = time.monotonic()
        return sum(1 for t in list(self._seen.values()) if now - t < ACTIVE_SECS)

    def set_state(self, state: dict):
        with self._lock:
            self._state = state

    def state(self) -> dict:
        with self._lock:
            return self._state

    def command(self, name: str, value) -> bool:
        """Validate a command from a phone and pass it on. Returns False if it is not allowed."""
        if name not in COMMANDS:
            return False
        kind = COMMANDS[name]
        if kind is None:
            value = None
        elif kind == "key":
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{16}", value):
                return False
        elif kind is str:
            if not isinstance(value, str) or value not in FX_PRESETS:
                return False
        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return False
            value = kind(value)
            if value != value or abs(value) > 1e12:               # NaN / absurd
                return False
        self._on_command(name, value)
        return True


class RemoteControl(QObject):
    """What the interface sees: switch the remote on, show the link and QR code, count phones."""

    changed = Signal()
    _command = Signal(str, object)         # hops from a server thread to the interface thread
    _uploaded = Signal(str, str)
    _streamed = Signal(str, str, str)
    streaming = Signal(str)                # a phone started streaming a file to the player (its name)
    received = Signal(str)                 # a file arrived from a phone (its name) - the interface shows a note

    def __init__(self, controller, prefs, search=None, parent=None):
        super().__init__(parent)
        self._ctl = controller
        self._search = search
        self._prefs = prefs
        self._upload_dir = self._save_folder()
        self._hub = RemoteHub(lambda c, v: self._command.emit(c, v), resource_path("logo.png"),
                              self._upload_dir, lambda p, m: self._uploaded.emit(p, m),
                              lambda u, m, n: self._streamed.emit(u, m, n), self._phone_search)
        self._command.connect(self._apply)
        self._uploaded.connect(self._on_uploaded)
        self._streamed.connect(self._on_streamed)
        clean_partials(self._upload_dir)
        self._url = ""
        self._rows: list[str] = []
        self._error = ""
        self._clients = 0
        self._dirty = True
        self._rev = 0
        self._tick = QTimer(self)
        self._tick.setInterval(400)
        self._tick.timeout.connect(self._refresh)
        for sig in (controller.queueChanged, controller.recentChanged, controller.tracksChanged, controller.mediaChanged):
            sig.connect(self._mark_dirty)
        self._lists: dict = {}

    def _phone_search(self, text: str) -> dict:
        """Runs on a server thread: ranked results for the phone's search box (keys instead of paths)."""
        if self._search is None:
            return {"results": [], "hints": [], "status": "search is not available"}
        res, hints = self._search.run_query(text, 30)
        out = []
        for r in res:
            row = {k: r[k] for k in ("key", "title", "spans", "kind", "cat", "size", "folder", "count", "src") if k in r}
            if "progress" in r:
                row["progress"] = r["progress"]
            if r["kind"] != "url":                       # stream links are for the desktop box only
                out.append(row)
        return {"q": text, "results": out, "hints": hints, "status": self._search.status}

    # -- properties for QML -------------------------------------------------------------------
    @Property(bool, notify=changed)
    def running(self): return self._hub.running

    @Property(str, notify=changed)
    def url(self): return self._url

    @Property("QVariantList", notify=changed)
    def qrRows(self): return list(self._rows)

    @Property(str, notify=changed)
    def error(self): return self._error

    @Property(int, notify=changed)
    def clients(self): return self._clients

    # -- control ------------------------------------------------------------------------------
    @Slot(bool)
    def setEnabled(self, on: bool):
        self._prefs.set("remoteEnabled", bool(on))
        if on:
            self.start()
        else:
            self.stop()

    @Slot()
    def start(self):
        self._error = ""
        token = self._prefs.get("remoteToken")
        if not token:
            token = self._new_token()
            self._prefs.set("remoteToken", token)
        try:
            port = self._hub.start(token, DEFAULT_PORT)
        except OSError as e:
            self._error = f"Couldn’t start the remote: {e}"
            self._url, self._rows = "", []
            self.changed.emit()
            return
        ip = lan_addresses()[0]
        self._url = f"http://{ip}:{port}/?t={token}"
        try:
            self._rows = ["".join("1" if v else "0" for v in row) for row in make_matrix(self._url)]
        except ValueError:
            self._rows = []
        if ip == "127.0.0.1":
            self._error = "No network found — connect to Wi‑Fi so your phone can reach this computer"
        self._dirty = True
        self._refresh()
        self._tick.start()
        self.changed.emit()

    @Slot()
    def stop(self):
        self._tick.stop()
        self._hub.stop()
        self._url, self._rows, self._clients, self._error = "", [], 0, ""
        self.changed.emit()

    @Slot()
    def newCode(self):
        """Make a new secret: phones that scanned the old code are locked out."""
        self._prefs.set("remoteToken", self._new_token())
        if self._hub.running:
            self.start()

    def shutdown(self):
        self._tick.stop()
        self._hub.stop()

    def autostart(self):
        if self._prefs.get("remoteEnabled"):
            self.start()

    @staticmethod
    def _save_folder() -> str:
        """Where files sent with "Upload & save" are kept: Videos/Flow from phone (or the app's data folder)."""
        from PySide6.QtCore import QStandardPaths
        base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.MoviesLocation)
        for d in ([os.path.join(base, "Flow from phone")] if base else []) + [os.path.join(data_dir(), "from-phone")]:
            try:
                os.makedirs(d, exist_ok=True)
                if os.access(d, os.W_OK):
                    return d
            except OSError:
                continue
        return os.path.join(data_dir(), "from-phone")

    @staticmethod
    def _new_token() -> str:
        return secrets.token_urlsafe(12)

    def _mark_dirty(self, *a):
        self._dirty = True

    # -- phone -> player ----------------------------------------------------------------------
    def _apply(self, name: str, value):
        c = self._ctl
        if name == "toggle": c.togglePlay()
        elif name == "play":
            if not c.playing: c.togglePlay()
        elif name == "pause":
            if c.playing: c.togglePlay()
        elif name == "next": c.next()
        elif name == "prev": c.prev()
        elif name == "mute": c.toggleMute()
        elif name == "repeat": c.cycleRepeat()
        elif name == "shuffle": c.toggleShuffle()
        elif name == "startOver": c.startOver()
        elif name == "seek": c.seek(value)
        elif name == "seekBy": c.seekBy(value)
        elif name == "volume": c.setVolume(max(0.0, min(1.0, value)))
        elif name == "speed": c.setSpeed(max(0.25, min(4.0, value)))
        elif name == "subtitle": c.selectSubtitle(value)
        elif name == "audio": c.selectAudioTrack(value)
        elif name in ("playKey", "queueKey"):
            if self._search is not None:
                self._search.phone_play(value, name == "queueKey")
        elif name == "playIndex":
            if 0 <= value < len(c.queue): c.playIndex(value)
        elif name == "continueRecent": c.continueRecent(value)
        elif name == "openRecent": c.openRecent(value)
        elif name == "fxPreset":
            for k, v in FX_PRESETS[value].items():
                if k != "fxLetterbox":                        # cinematic bars are a separate switch
                    self._prefs.set(k, v)
            self._prefs.set("fxPreset", value)
        elif name in FX_RANGES:
            lo, hi = FX_RANGES[name]
            self._prefs.set(name, max(lo, min(hi, value)))
            self._prefs.set("fxPreset", "custom")
        self._refresh()

    def _on_streamed(self, url: str, mode: str, name: str):
        from PySide6.QtCore import QUrl
        u = QUrl(url)
        if mode == "queue" and self._ctl.hasMedia:
            self._ctl.enqueueUrls([u])
        else:
            self._ctl.openUrls([u])
        self.streaming.emit(name)

    def _on_uploaded(self, path: str, mode: str):
        from PySide6.QtCore import QUrl
        url = QUrl.fromLocalFile(path)
        if mode == "queue" and self._ctl.hasMedia:
            self._ctl.enqueueUrls([url])
        else:
            self._ctl.openUrls([url])
        self.received.emit(os.path.basename(path))

    # -- player -> phone ----------------------------------------------------------------------
    def _refresh(self):
        c = self._ctl
        if self._dirty:
            self._dirty = False
            self._lists = {
                "queue": [{"title": q.get("title", "")} for q in c.queue],
                "index": c.index,
                "subs": [{"label": t.get("label", ""), "usable": bool(t.get("usable", False))} for t in c.subtitleTracks],
                "activeSub": c.activeSubtitle,
                "audio": [{"label": t.get("label", "")} for t in c.audioTracks],
                "activeAudio": c.activeTrack,
                "recent": [{"title": r.get("title", ""), "resume": int(r.get("resume", 0))} for r in c.recent[:25]],
            }
        pal = FLOW_PALETTES.get(self._prefs.get("flowPalette")) or FLOW_PALETTES["drift"]
        self._rev += 1
        st = {
            "rev": self._rev, "app": APP_NAME,
            "hasMedia": c.hasMedia, "title": c.title, "subtitle": c.subtitle,
            "playing": c.playing, "pos": int(c.position), "dur": int(c.duration),
            "volume": float(c.volume), "muted": bool(c.muted), "speed": float(c.speed),
            "repeat": int(c.repeatMode), "shuffle": bool(c.shuffle), "isAudio": bool(c.isAudio),
            "saveDir": self._upload_dir, "colors": list(pal["c"][:5]), "accent": pal.get("accent", "#ffd2a8"), "hasVideo": bool(c.hasVideo),
            "fx": {"preset": self._prefs.get("fxPreset"), **{k: self._prefs.get(k) for k in FX_RANGES}},
        }
        st.update(self._lists)
        self._hub.set_state(st)
        self._hub.reap_streams()
        n = self._hub.clients()
        if n != self._clients:
            self._clients = n
            self.changed.emit()
