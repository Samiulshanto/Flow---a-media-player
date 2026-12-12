"""
Search.

  * SearchIndex   - Qt-free engine. Holds every media file (and folder) the library scanner found on
                    this computer in one big lower-case text blob, so a keystroke is answered with a few
                    C-speed string searches. Fuzzy (typo / missing letter) matching, ranking, filters,
                    word completion. Safe to call from any thread; a rebuild swaps the data in one go.
  * SearchControl - the QObject the interface talks to (`search` in QML): runs queries on a worker thread
                    (latest keystroke wins), keeps the results/suggestions lists, plays/queues/reveals.

Query language (all optional, combine freely):
    avatar 2022             every word must match (file name first, then folder names)
    "dark knight"           exact phrase
    -trailer                leave out anything containing the word
    type:video | audio | movie | series | extra | folder
    ext:mkv                 file type
    in:downloads            only inside a folder whose path contains this
    size:>1gb  size:<500mb  size:100mb-2gb
"""
from __future__ import annotations

import bisect
import heapq
import os
import re
import subprocess
import sys
import threading
import time
from collections import OrderedDict
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot

from .constants import AUDIO_EXTS, IS_WIN, VIDEO_EXTS
from .utils import fmt_size, media_kind

# item tuple layout
PATH, NAME, DIR, SIZE, CAT, KIND, NHAY, DHAY, COUNT = range(9)

_SEP = str.maketrans({c: " " for c in "._-[](){}+,;:'~!@#$%^&=|\\/\"\t\n\x01"})
_URL = re.compile(r"^(?:https?|rtsp|rtmp)://\S+$", re.I)
_TOKEN = re.compile(r'(-?)"([^"]*)"|(\S+)')
_SIZE = re.compile(r"^(\d+(?:\.\d+)?)\s*(b|kb|mb|gb|tb)?$", re.I)
_UNITS = {"b": 1, "kb": 1 << 10, "mb": 1 << 20, "gb": 1 << 30, "tb": 1 << 40, None: 1 << 20}
_TYPE_ALIASES = {
    "video": "video", "videos": "video", "vid": "video", "audio": "audio", "music": "audio", "song": "audio",
    "movie": "movies", "movies": "movies", "film": "movies", "series": "series", "show": "series", "tv": "series",
    "extra": "extras", "extras": "extras", "folder": "folder", "folders": "folder", "dir": "folder",
}
MAX_RESULTS = 40
MAX_CANDIDATES = 40000
OPERATORS = ["type:video", "type:audio", "type:series", "type:movie", "type:folder", "ext:mkv", "ext:mp3",
             "size:>1gb", "in:", "-word", '"exact phrase"']


def norm(s: str) -> str:
    """Lower-case with punctuation turned into spaces. Same length as the input, so positions line up."""
    return s.lower().translate(_SEP)


def _size_value(text: str):
    m = _SIZE.match(text.strip())
    return int(float(m.group(1)) * _UNITS[(m.group(2) or "").lower() or None]) if m else None


class Query:
    __slots__ = ("terms", "excl", "type", "ext", "inn", "smin", "smax", "raw", "empty", "folders_only")

    def __init__(self, text: str):
        self.raw = text
        self.terms: list[str] = []
        self.excl: list[str] = []
        self.type = ""
        self.ext = ""
        self.inn: list[str] = []
        self.smin = None
        self.smax = None
        self.folders_only = False
        for m in _TOKEN.finditer(text[:300]):
            neg, phrase, word = m.group(1), m.group(2), m.group(3)
            if phrase is not None:
                p = norm(phrase).strip()
                if p:
                    (self.excl if neg else self.terms).append(p)
                continue
            w = word
            if w.startswith("-") and len(w) > 1 and ":" not in w:
                n = norm(w[1:]).strip()
                if n:
                    self.excl.extend(n.split())
                continue
            key, _, val = w.partition(":")
            key = key.lower()
            if val and key == "type" and val.lower() in _TYPE_ALIASES:
                self.type = _TYPE_ALIASES[val.lower()]
                self.folders_only = self.type == "folder"
            elif val and key in ("ext", "format"):
                self.ext = val.lower().lstrip(".")
            elif val and key in ("in", "dir", "path", "folder"):
                self.inn.append(norm(val).strip())
            elif val and key == "size":
                self._size(val)
            elif key in ("type", "ext", "in", "size", "dir", "path", "format") and not val:
                continue                                         # operator typed, value not yet
            else:
                self.terms.extend(norm(w).split())
        self.empty = not (self.terms or self.type or self.ext or self.inn or self.smin is not None
                          or self.smax is not None)

    def _size(self, v: str):
        v = v.replace(" ", "")
        if v[:2] in (">=", "<="):
            op, v = v[:2], v[2:]
        elif v[:1] in "<>":
            op, v = v[0], v[1:]
        else:
            op = ""
        if not op and "-" in v:
            a, _, b = v.partition("-")
            self.smin, self.smax = _size_value(a), _size_value(b)
            return
        n = _size_value(v)
        if n is None:
            return
        if op.startswith(">"):
            self.smin = n
        elif op.startswith("<"):
            self.smax = n
        else:
            self.smin, self.smax = int(n * 0.9), int(n * 1.1)


def make_item(path: str, size: int = 0, cat: str = "") -> tuple:
    d, name = os.path.split(path)
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    kind = "audio" if ext in AUDIO_EXTS else "video"
    return (path, name, d, size, cat or ("audio" if kind == "audio" else "movies"), kind,
            norm(name), norm(d), 0)


class _Data:
    __slots__ = ("items", "blob", "starts", "words", "sorted_words", "files", "folders")

    def __init__(self, items):
        self.items = items
        lines, starts, pos = [], [], 0
        for it in items:
            line = it[NHAY] + "\x01" + it[DHAY]
            starts.append(pos)
            lines.append(line)
            pos += len(line) + 1
        self.blob = "\n".join(lines)
        self.starts = starts
        words: dict[str, int] = {}
        for it in items:
            for w in it[NHAY].split():
                if len(w) >= 3 and not w.isdigit():
                    words[w] = words.get(w, 0) + 1
        self.words = words
        self.sorted_words = sorted(words)
        self.folders = sum(1 for it in items if it[KIND] == "folder")
        self.files = len(items) - self.folders


class SearchIndex:
    def __init__(self):
        self._data = _Data(())
        self._issued: OrderedDict[str, str] = OrderedDict()
        self._lock = threading.Lock()
        self._keys: dict[str, str] = {}

    # -- building ---------------------------------------------------------------------------
    def rebuild(self, snapshot: dict) -> None:
        """snapshot = LibraryModel._snapshot: {root: {label, dirs: {dir: [[name, size, cat, ...], ...]}}}"""
        items, folders = [], []                         # folders first, so a huge result set never cuts them off
        for root in list(snapshot.values()):
            for d, files in list(root.get("dirs", {}).items()):
                base = os.path.basename(d.rstrip("\\/")) or d
                dn = norm(base)
                folders.append((d, base, os.path.dirname(d.rstrip("\\/")), 0, "folder", "folder", dn,
                              norm(os.path.dirname(d.rstrip("\\/"))), len(files)))
                dh = norm(d)
                for f in files:
                    name = f[0]
                    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
                    items.append((os.path.join(d, name), name, d, f[1], f[2],
                                  "audio" if ext in AUDIO_EXTS else "video", norm(name), dh, 0))
        self._data = _Data(folders + items)

    @property
    def total(self) -> int:
        return self._data.files

    @property
    def folders(self) -> int:
        return self._data.folders

    # -- result keys (the phone never sends a path, only a key it was given) ----------------------
    def issue(self, path: str) -> str:
        # No hashlib here: Python 3.15's blake2 build hits an illegal CPU instruction (0xc000001d) on some Windows PCs.
        # A key is just a random 16-hex token that stays the same for the same path.
        with self._lock:
            key = self._keys.get(path)
            if key is None:
                key = os.urandom(8).hex()
                self._keys[path] = key
            self._issued[key] = path
            self._issued.move_to_end(key)
            while len(self._issued) > 3000:
                _, old = self._issued.popitem(last=False)
                self._keys.pop(old, None)
        return key

    def resolve(self, key: str) -> str | None:
        with self._lock:
            return self._issued.get(key)

    # -- searching --------------------------------------------------------------------------
    def complete(self, prefix: str, n: int = 6) -> list[str]:
        prefix = norm(prefix).strip()
        if len(prefix) < 2 or " " in prefix:
            return []
        d = self._data
        lo = bisect.bisect_left(d.sorted_words, prefix)
        hi = bisect.bisect_right(d.sorted_words, prefix + "￿")
        if hi <= lo:
            return []
        best = heapq.nlargest(n + 1, d.sorted_words[lo:hi], key=lambda w: d.words[w])
        return [w for w in best if w != prefix][:n]

    def search(self, text: str, limit: int = MAX_RESULTS, boosts: dict | None = None,
               extras: list | None = None) -> list[dict]:
        """Ranked results for `text`. boosts: {path: bonus}. extras: extra items (recent/queue) to include."""
        q = Query(text)
        if q.empty:
            return []
        d = self._data
        cands = self._candidates(d, q)
        seen = set()
        scored = []
        boosts = boosts or {}
        for it in list(extras or []) + cands:
            if it[PATH] in seen:
                continue
            seen.add(it[PATH])
            s = self._score(it, q, boosts)
            if s is not None:
                scored.append((s, it))
        top = heapq.nlargest(limit, scored, key=lambda x: (x[0], -len(x[1][NAME])))
        return [self._result(it, q, s) for s, it in top]

    def _candidates(self, d: _Data, q: Query) -> list[tuple]:
        items = d.items
        if not items:
            return []
        terms = sorted(set(q.terms), key=len, reverse=True)
        idxs: list[int] | None = None
        if terms:
            idxs = self._lines_with(d, terms[0], fuzzy=False)
            if len(terms) > 1:
                idxs = [i for i in idxs if all(t in d.blob[d.starts[i]: d.starts[i] + len(items[i][NHAY]) + len(items[i][DHAY]) + 1]
                                               for t in terms[1:])]
            if len(idxs) < 6 and any(len(t) >= 3 for t in terms):         # typos: letters in order
                fz = self._fuzzy_lines(d, terms)
                have = set(idxs)
                idxs = idxs + [i for i in fz if i not in have]
        else:
            idxs = range(len(items))
        out = []
        for i in idxs:
            it = items[i]
            if self._filter(it, q):
                out.append(it)
                if len(out) >= MAX_CANDIDATES:
                    break
        return out

    @staticmethod
    def _lines_with(d: _Data, term: str, fuzzy: bool) -> list[int]:
        blob, starts, out, pos, last = d.blob, d.starts, [], 0, -1
        while len(out) < MAX_CANDIDATES:
            k = blob.find(term, pos)
            if k < 0:
                break
            i = bisect.bisect_right(starts, k) - 1
            if i != last:
                out.append(i)
                last = i
            nxt = starts[i + 1] if i + 1 < len(starts) else len(blob)
            pos = nxt                                                  # next line: one hit per line is enough
        return out

    @staticmethod
    def _fuzzy_lines(d: _Data, terms: list[str]) -> list[int]:
        usable = [t for t in terms if len(t) >= 3]
        if not usable:
            return []
        first = usable[0]
        rx = re.compile("[^\n]*?".join(re.escape(c) for c in first))
        out, last, n = [], -1, 0
        for m in rx.finditer(d.blob):
            i = bisect.bisect_right(d.starts, m.start()) - 1
            if i == last:
                continue
            line_end = d.starts[i + 1] - 1 if i + 1 < len(d.starts) else len(d.blob)
            if m.end() > line_end:                                     # the match ran over a line break
                continue
            last = i
            it = d.items[i]
            nh = it[NHAY]
            if all(t in nh or t in it[DHAY] or _subseq(t, nh) for t in terms):
                out.append(i)
                n += 1
                if n >= 3000:
                    break
        return out

    @staticmethod
    def _filter(it: tuple, q: Query) -> bool:
        kind = it[KIND]
        if q.folders_only != (kind == "folder"):
            return False
        t = q.type
        if t == "video" and kind != "video":
            return False
        if t == "audio" and kind != "audio":
            return False
        if t in ("movies", "series", "extras") and it[CAT] != t:
            return False
        if q.ext and not it[NAME].lower().endswith("." + q.ext):
            return False
        if q.inn:
            dh = it[DHAY] if kind != "folder" else it[NHAY] + " " + it[DHAY]
            if not all(x in dh for x in q.inn):
                return False
        if q.smin is not None and it[SIZE] < q.smin:
            return False
        if q.smax is not None and it[SIZE] > q.smax:
            return False
        for x in q.excl:
            if x in it[NHAY]:
                return False
        return True

    @staticmethod
    def _score(it: tuple, q: Query, boosts: dict) -> float | None:
        nh, dh = it[NHAY], it[DHAY]
        s = 0.0
        for t in q.terms:
            i = nh.find(t)
            if i >= 0:
                start = i == 0 or nh[i - 1] == " "
                whole = start and (i + len(t) == len(nh) or nh[i + len(t)] == " ")
                s += 100 if whole else 80 if start else 50
                s -= min(i, 60) * 0.15
                continue
            j = dh.find(t)
            if j >= 0:
                s += 25 if (j == 0 or dh[j - 1] == " ") else 15
                continue
            if _subseq(t, nh):
                s += 18
                continue
            return None
        if q.terms:
            phrase = " ".join(q.terms)
            if phrase in nh:
                s += 45
            if nh.startswith(q.terms[0]):
                s += 40
            s += 30.0 * min(1.0, len(phrase) / max(len(nh), 1))
        if it[KIND] == "folder":
            s -= 12
        elif it[CAT] == "extras" and q.type != "extras":
            s -= 18
        s += boosts.get(it[PATH], 0)
        return s

    def _result(self, it: tuple, q: Query, score: float) -> dict:
        nh = it[NHAY]
        spans = []
        for t in q.terms:
            i = nh.find(t)
            if i >= 0:
                spans.append([i, i + len(t)])
            else:
                spans.extend([[p, p + 1] for p in _subseq_positions(t, nh)])
        spans = _merge(spans)
        kind = it[KIND]
        base = os.path.basename(it[DIR].rstrip("\\/")) or it[DIR]
        return {
            "key": self.issue(it[PATH]), "path": it[PATH], "title": it[NAME], "spans": spans,
            "kind": kind, "cat": it[CAT], "size": it[SIZE], "folder": base, "dir": it[DIR],
            "count": it[COUNT], "score": round(score, 1),
        }


def _subseq(t: str, s: str) -> bool:
    it = iter(s)
    return all(c in it for c in t)


def _subseq_positions(t: str, s: str) -> list[int]:
    out, k = [], 0
    for c in t:
        k = s.find(c, k)
        if k < 0:
            return []
        out.append(k)
        k += 1
    return out


def _merge(spans: list) -> list:
    spans = sorted(spans)
    out: list = []
    for a, b in spans:
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def highlight_html(title: str, spans: list, color: str) -> str:
    """StyledText for QML: matched letters coloured and bold."""
    def esc(x):
        return x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    out, pos = [], 0
    for a, b in spans:
        a, b = max(a, pos), min(b, len(title))
        if a >= b:
            continue
        out.append(esc(title[pos:a]))
        out.append('<font color="%s"><b>%s</b></font>' % (color, esc(title[a:b])))
        pos = b
    out.append(esc(title[pos:]))
    return "".join(out)


def describe(r: dict) -> str:
    """The small grey line under a result: where it is and how big."""
    if r["kind"] == "folder":
        d, home = r["dir"], str(Path.home())
        if home and d.startswith(home):
            d = "~" + d[len(home):]
        return "%d files · %s" % (r["count"], d)
    bits = [r["folder"]]
    if r["size"]:
        bits.append(fmt_size(r["size"]))
    bits.append({"audio": "audio", "series": "series", "extras": "extra"}.get(r["cat"], r["kind"]))
    return " · ".join(bits)


# ============================================================================= Qt side
def trace(msg: str) -> None:
    """Breadcrumb in data/crash.log (opened, written and closed each time, so it survives a hard crash)."""
    try:
        from .paths import data_dir
        with open(os.path.join(str(data_dir()), "crash.log"), "a", encoding="utf-8", errors="replace") as f:
            f.write("[search %.3f] %s\n" % (time.time() % 10000, msg))
    except Exception:
        pass


class SearchControl(QObject):
    resultsChanged = Signal()
    statusChanged = Signal()

    def __init__(self, library, player, parent=None):
        super().__init__(parent)
        self._lib = library
        self._ctl = player
        self.index = SearchIndex()
        self._accent = "#ffffff"
        self._results: list[dict] = []
        self._hints: list[str] = []
        self._status = ""
        self._busy = False
        self._query = ""
        self._typed = False
        self._dirty = True                       # the library changed since the index was built
        self._last_rescan = 0.0
        self._rq: tuple[list, list] = ([], [])
        for sig in (player.recentChanged, player.queueChanged):
            sig.connect(self._refresh_rq)
        self._refresh_rq()
        # Everything runs on the interface thread: no worker threads, no cross-thread signals.
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(90)
        self._timer.timeout.connect(self._run)
        self._rebuild_timer = QTimer(self)
        self._rebuild_timer.setSingleShot(True)
        self._rebuild_timer.setInterval(600)
        self._rebuild_timer.timeout.connect(self._sync_index)
        library.indexChanged.connect(self._mark_dirty)
        self._mark_dirty()

    # -- index ------------------------------------------------------------------------------
    def _mark_dirty(self):
        self._dirty = True
        self._rebuild_timer.start()              # rebuild shortly after the library stops changing

    def _sync_index(self):
        """Rebuild the index from the library already in memory (fast; runs on the interface thread)."""
        if not self._dirty:
            return
        self._dirty = False
        trace('index rebuild start')
        try:
            self.index.rebuild(self._lib.snapshot())
            trace('index rebuild done total=%d' % self.index.total)
        except Exception as e:
            print("[Flow~] search index failed: %r" % (e,), flush=True)
        self._update_status()
        if self._query:
            self._timer.start()

    def _update_status(self):
        n = self.index.total
        if n:
            s = "%s files indexed" % format(n, ",")
            if self._lib.scanning:
                s += " · updating…"
        else:
            s = "indexing your drives…" if self._lib.scanning else "nothing indexed yet"
        if s != self._status:
            self._status = s
            self.statusChanged.emit()

    def shutdown(self):
        self._timer.stop()
        self._rebuild_timer.stop()

    @Slot()
    def focusSearch(self):
        trace('focusSearch scanning=%s' % self._lib.scanning)
        """Search box clicked/opened: rescan the library once (not more than every 30 s, never while a scan runs)."""
        now = time.monotonic()
        if not self._lib.scanning and now - self._last_rescan > 30:
            self._last_rescan = now
            try:
                trace('rescan start'); self._lib.rescan(); trace('rescan returned')
            except Exception as e:
                print("[Flow~] search rescan failed: %r" % (e,), flush=True)
        self._update_status()

    ensureIndex = focusSearch

    @Slot(str)
    def mark(self, what):
        trace('qml ' + str(what))

    @Slot(result=str)
    def clipboard(self):
        """Clipboard text as one line, for Ctrl+V in the search box."""
        try:
            from PySide6.QtGui import QGuiApplication
            return " ".join((QGuiApplication.clipboard().text() or "").split())[:200]
        except Exception:
            return ""

    # -- properties -------------------------------------------------------------------------
    @Property("QVariantList", notify=resultsChanged)
    def results(self): return self._results

    @Property("QVariantList", notify=resultsChanged)
    def hints(self): return self._hints

    @Property(str, notify=statusChanged)
    def status(self): return self._status

    @Property(bool, notify=resultsChanged)
    def busy(self): return self._busy

    @Slot(str)
    def setAccent(self, color):
        c = str(color)
        if re.fullmatch(r"#[0-9a-fA-F]{6,8}", c):
            self._accent = c

    # -- querying -------------------------------------------------------------------------------
    @Slot(str)
    def query(self, text):
        self._query = str(text)
        self._typed = bool(self._query.strip())
        self._timer.start()                      # debounce: search 90 ms after the last key

    def _run(self):
        trace('run %r' % self._query[:40])
        try:
            if self._dirty:
                self._sync_index()
            res, hints = self.run_query(self._query)
        except Exception:                        # a bad file name must not break search
            res, hints = [], []
        self._show(res, hints)

    def _show(self, res, hints):
        try:
            rows = [self._decorate(r) for r in res]
            if not self._typed:                                      # suggestions: add a heading above each group
                labels = {"continue": "CONTINUE WATCHING", "recent": "RECENTLY PLAYED", "queue": "IN QUEUE", "folder": "FOLDERS"}
                grouped, last = [], None
                for r in rows:
                    if r["src"] != last and r["src"] in labels:
                        grouped.append({"key": "", "path": "", "title": labels[r["src"]], "kind": "header", "src": "header",
                                        "count": 0, "html": "", "sub": ""})
                    last = r["src"]
                    grouped.append(r)
                rows = grouped
            self._results = rows
        except Exception:
            self._results = []
        self._hints = [str(h) for h in hints]
        trace('show %d rows' % len(self._results))
        self._busy = False
        self._update_status()
        self.resultsChanged.emit()

    # shared with the phone endpoint ---------------------------------------------------------------
    def run_query(self, text: str, limit: int = MAX_RESULTS) -> tuple[list[dict], list[str]]:
        """-> (results, completions). Runs on any thread; touches only the index and a snapshot of recent/queue."""
        text = text.strip()
        recents, queue = self._recent_queue()
        if not text:
            return self._suggestions(recents, queue, limit), []
        res: list[dict] = []
        if _URL.match(text):
            res.append({"key": "", "path": text, "title": text, "spans": [], "kind": "url", "cat": "stream",
                        "size": 0, "folder": "stream", "dir": "", "count": 0, "score": 999.0, "src": "stream"})
        else:
            p = text.strip('"')
            if os.path.isabs(p) and os.path.exists(p):
                it = make_item(p, 0) if os.path.isfile(p) else (p, os.path.basename(p) or p, os.path.dirname(p), 0,
                                                                "folder", "folder", norm(os.path.basename(p)), "", 0)
                res.append(self._tag(self.index._result(it, Query(""), 900.0), "recent"))
        boosts, extras, srcs = {}, [], {}
        for rank, e in enumerate(recents):
            boosts[e["path"]] = max(boosts.get(e["path"], 0), 40 - min(rank, 30))
            extras.append(make_item(e["path"]))
            srcs[e["path"]] = "recent"
        for e in queue:
            boosts[e["path"]] = boosts.get(e["path"], 0) + 12
            extras.append(make_item(e["path"]))
            srcs.setdefault(e["path"], "queue")
        found = self.index.search(text, limit, boosts, extras)
        for r in found:
            r["src"] = srcs.get(r["path"], "library" if r["kind"] != "folder" else "folder")
        res.extend(found)
        res = res[:limit]
        last = text.split()[-1] if text and not text.endswith(" ") and text.split() else ""
        hints = self.index.complete(last) if last and ":" not in last and not last.startswith("-") else []
        return res, hints

    def _tag(self, r, src):
        r["src"] = src
        return r

    def _refresh_rq(self):
        """Recent + queue as plain lists, read on the interface thread so other threads can use them safely."""
        recents, queue = [], []
        try:
            for r in self._ctl.recent:
                p = QUrl(r["url"]).toLocalFile()
                if p:
                    recents.append({"path": p, "resume": r.get("resume", 0), "total": r.get("total", 0)})
            for q in self._ctl.queue:
                p = QUrl(q["url"]).toLocalFile()
                if p:
                    queue.append({"path": p})
        except Exception:
            pass
        self._rq = (recents, queue)

    def _recent_queue(self):
        return self._rq

    def _suggestions(self, recents, queue, limit):
        out: list[dict] = []
        seen = set()

        def add(path, src, extra=None):
            if path in seen or not os.path.exists(path):
                return
            seen.add(path)
            r = self.index._result(make_item(path), Query(""), 0.0)
            r["src"] = src
            if extra:
                r.update(extra)
            out.append(r)

        for e in recents:
            if e["resume"] and e["total"] and e["resume"] < e["total"] * 0.97:
                add(e["path"], "continue", {"progress": round(e["resume"] / e["total"], 3)})
        for e in recents:
            add(e["path"], "recent")
        for e in queue[:6]:
            add(e["path"], "queue")
        d = self.index._data
        if d.folders:
            big = heapq.nlargest(5, (it for it in d.items if it[KIND] == "folder"), key=lambda it: it[COUNT])
            for it in big:
                r = self.index._result(it, Query(""), 0.0)
                r["src"] = "folder"
                out.append(r)
        return out[:limit]

    # -- actions on the desktop list ----------------------------------------------------------------
    def _decorate(self, r: dict) -> dict:
        """What the interface gets: only short strings and small numbers (no 64-bit sizes, no nested lists)."""
        out = {"key": r.get("key", ""), "path": r["path"], "title": r["title"], "kind": r["kind"],
               "src": r.get("src", "library"), "count": int(r.get("count", 0)),
               "html": highlight_html(r["title"], r["spans"], self._accent), "sub": describe(r)}
        if "progress" in r:
            out["progress"] = float(r["progress"])
        return out

    def _item(self, i):
        r = self._results[i] if 0 <= int(i) < len(self._results) else None
        return r if r and r.get("kind") != "header" else None

    @Slot(int)
    def play(self, i):
        try:
            r = self._item(i)
            if not r:
                return
            if r["kind"] == "url":
                self._ctl.openUrls([r["path"]])
            elif r["kind"] == "folder":
                self._ctl.openUrls([QUrl.fromLocalFile(r["path"])])
            else:
                self._ctl.playFromLibrary(r["path"])
        except Exception as e:                                   # a failed action must never take the app down
            print("[Flow~] search play failed: %r" % (e,), flush=True)

    @Slot(int)
    def enqueue(self, i):
        try:
            r = self._item(i)
            if not r:
                return
            self._ctl.enqueueUrls([r["path"] if r["kind"] == "url" else QUrl.fromLocalFile(r["path"])])
        except Exception as e:                                   # a failed action must never take the app down
            print("[Flow~] search enqueue failed: %r" % (e,), flush=True)

    @Slot(int)
    def reveal(self, i):
        try:
            r = self._item(i)
            if r and r["kind"] != "url":
                reveal_in_file_manager(r["path"])
        except Exception as e:                                   # a failed action must never take the app down
            print("[Flow~] search reveal failed: %r" % (e,), flush=True)


    # -- actions for the phone (key resolved here, so a phone can only touch indexed paths) ---------------
    def phone_play(self, key: str, queue: bool):
        p = self.index.resolve(key)
        if not p or not os.path.exists(p):
            return
        if queue:
            self._ctl.enqueueUrls([QUrl.fromLocalFile(p)])
        elif os.path.isdir(p):
            self._ctl.openUrls([QUrl.fromLocalFile(p)])
        else:
            self._ctl.playFromLibrary(p)


def reveal_in_file_manager(path: str) -> None:
    try:
        if IS_WIN:
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)] if os.path.isfile(path)
                             else ["explorer", os.path.normpath(path)])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", path] if os.path.isfile(path) else ["open", path])
        else:
            subprocess.Popen(["xdg-open", path if os.path.isdir(path) else os.path.dirname(path)])
    except OSError:
        pass
