"""Phone remote: the QR encoder and the HTTP side (real sockets on localhost, no Qt needed)."""
import json, os, sys, unittest, urllib.error, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests", "qtstub"))
sys.path.insert(0, ROOT)
from flow import qr
from flow.remote import COMMANDS, RemoteHub


class QrCode(unittest.TestCase):
    def test_sizes_grow_with_text(self):
        self.assertEqual(len(qr.make_matrix("a")), 21)                      # version 1
        self.assertEqual(len(qr.make_matrix("x" * 15)), 25)                 # version 2
        self.assertEqual(len(qr.make_matrix("x" * 106)), 41)                # version 6
        with self.assertRaises(ValueError):
            qr.make_matrix("x" * 107)

    def test_finders_timing_and_dark_module(self):
        m = qr.make_matrix("http://192.168.1.20:8765/?t=abcdefghijklmnop")
        n = len(m)
        for (x0, y0) in ((0, 0), (n - 7, 0), (0, n - 7)):
            ring = [m[y0][x0 + i] for i in range(7)] + [m[y0 + 6][x0 + i] for i in range(7)]
            self.assertTrue(all(ring))
            self.assertFalse(m[y0 + 1][x0 + 1]); self.assertTrue(m[y0 + 3][x0 + 3])
        self.assertEqual([m[6][i] for i in range(8, n - 8)], [i % 2 == 0 for i in range(8, n - 8)])
        self.assertTrue(m[n - 8][8])                                        # the always-dark module

    def test_format_bits_known_value(self):
        self.assertEqual(qr._bch_format(0), 0b101010000010010)             # level M, mask 0 (from the spec)

    def test_reed_solomon_known_vector(self):
        # the classic "HELLO WORLD" 1-M example from the QR tutorial: 16 data bytes -> 10 EC bytes
        data = [32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17]
        self.assertEqual(qr._rs(data, 10), [196, 35, 39, 119, 235, 215, 231, 226, 93, 23])


class Hub(unittest.TestCase):
    def setUp(self):
        self.got = []
        self.hub = RemoteHub(lambda c, v: self.got.append((c, v)))
        self.port = self.hub.start("secret-token", 18900)
        self.base = f"http://127.0.0.1:{self.port}"
        self.hub.set_state({"title": "Song", "playing": True})
    def tearDown(self): self.hub.stop()

    def call(self, path, body=None, tok="secret-token", header=True):
        h = {}
        if tok and header: h["X-Flow-Token"] = tok
        if body is not None: h["Content-Type"] = "application/json"
        req = urllib.request.Request(self.base + path, data=None if body is None else json.dumps(body).encode(),
                                     method="GET" if body is None else "POST", headers=h)
        try:
            with urllib.request.urlopen(req, timeout=5) as r: return r.status, r.read()
        except urllib.error.HTTPError as e: return e.code, e.read()

    def test_needs_the_token(self):
        self.assertEqual(self.call("/", tok=None)[0], 403)
        self.assertEqual(self.call("/?t=wrong", tok=None)[0], 403)
        self.assertEqual(self.call("/api/state", tok="wrong")[0], 403)
        self.assertEqual(self.call("/api/cmd", {"cmd": "toggle"}, tok=None)[0], 403)
        self.assertEqual(self.got, [])

    def test_page_and_state(self):
        st, body = self.call("/?t=secret-token", tok=None)
        self.assertEqual(st, 200); self.assertIn(b"Flow~ remote", body); self.assertNotIn(b"__TOKEN__", body)
        st, body = self.call("/api/state")
        self.assertEqual(json.loads(body)["title"], "Song")

    def test_commands(self):
        self.assertEqual(self.call("/api/cmd", {"cmd": "toggle"})[0], 200)
        self.assertEqual(self.call("/api/cmd", {"cmd": "seek", "value": 5000})[0], 200)
        self.assertEqual(self.call("/api/cmd", {"cmd": "volume", "value": 0.5})[0], 200)
        self.assertEqual(self.got, [("toggle", None), ("seek", 5000), ("volume", 0.5)])

    def test_rejects_bad_commands(self):
        for body in ({"cmd": "shell", "value": 1}, {"cmd": "seek"}, {"cmd": "seek", "value": "9"},
                     {"cmd": "seek", "value": True}, {"cmd": "volume", "value": float("nan")},
                     {"cmd": "seek", "value": 1e30}, {}):
            self.assertEqual(self.call("/api/cmd", body)[0], 400, body)
        self.assertEqual(self.got, [])

    def test_picture_commands(self):
        self.assertEqual(self.call("/api/cmd", {"cmd": "fxPreset", "value": "hdr"})[0], 200)
        self.assertEqual(self.call("/api/cmd", {"cmd": "fxContrast", "value": 0.2})[0], 200)
        self.assertEqual(self.call("/api/cmd", {"cmd": "fxPreset", "value": "rm -rf"})[0], 400)
        self.assertEqual(self.call("/api/cmd", {"cmd": "fxPreset", "value": 5})[0], 400)
        self.assertEqual(self.got, [("fxPreset", "hdr"), ("fxContrast", 0.2)])

    def test_client_counting_and_stop(self):
        self.call("/api/state")
        self.assertEqual(self.hub.clients(), 1)
        self.hub.stop()
        self.assertFalse(self.hub.running)
        with self.assertRaises(Exception):
            self.call("/api/state")

    def test_busy_port_moves_on(self):
        other = RemoteHub(lambda c, v: None)
        try:
            self.assertEqual(other.start("t", self.port), self.port + 1)
        finally:
            other.stop()

    def test_every_command_is_known_to_the_page(self):
        from flow.remote_page import PAGE
        for name in ("toggle", "prev", "next", "seek", "seekBy", "volume", "mute", "speed", "subtitle", "audio",
                     "repeat", "shuffle", "playIndex", "continueRecent", "openRecent"):
            self.assertIn(name, COMMANDS)
        for used in ("toggle", "seekBy", "mute", "seek", "volume", "subtitle", "audio", "playIndex", "continueRecent"):
            self.assertIn(used, PAGE)


if __name__ == "__main__":
    unittest.main()


class Upload(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.dir = tempfile.mkdtemp()
        self.got = []
        self.hub = RemoteHub(lambda c, v: None, "", os.path.join(self.dir, "in"), lambda p, m: self.got.append((p, m)))
        self.port = self.hub.start("tok", 18950)
    def tearDown(self):
        import shutil
        self.hub.stop(); shutil.rmtree(self.dir, ignore_errors=True)

    def post(self, name, data, tok="tok", mode="play"):
        from urllib.parse import quote
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/upload?name={quote(name)}&mode={mode}", data=data,
                                     method="POST", headers={"X-Flow-Token": tok} if tok else {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r: return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")

    def test_file_arrives_and_app_is_told(self):
        data = os.urandom(3 * 1024 * 1024 + 17)
        st, body = self.post("My Movie.mp4", data)
        self.assertEqual(st, 200)
        path, mode = self.got[0]
        self.assertEqual(mode, "play")
        self.assertEqual(open(path, "rb").read(), data)
        self.assertEqual(os.listdir(os.path.join(self.dir, "in")), ["My Movie.mp4"])

    def test_same_name_is_not_overwritten_and_queue_mode(self):
        self.post("a.mp3", b"1" * 10); st, body = self.post("a.mp3", b"2" * 10, mode="queue")
        self.assertEqual(body["name"], "a (1).mp3"); self.assertEqual(self.got[1][1], "queue")

    def test_refuses_bad_things(self):
        self.assertEqual(self.post("x.mp4", b"1", tok="wrong")[0], 403)
        self.assertEqual(self.post("virus.exe", b"1")[0], 415)
        self.assertEqual(self.post("script.bat", b"1")[0], 415)
        self.assertEqual(self.post("noext", b"1")[0], 415)
        self.assertEqual(self.post("", b"1")[0], 400)
        self.assertEqual(self.got, [])

    def test_path_tricks_stay_inside_folder(self):
        st, body = self.post("../../evil.mp4", b"1")
        self.assertEqual(st, 200)
        self.assertTrue(os.path.dirname(self.got[0][0]) == os.path.join(self.dir, "in"))

    def test_cleanup_removes_only_old_partials(self):
        from flow.remote import clean_partials
        d = os.path.join(self.dir, "in"); os.makedirs(d, exist_ok=True)
        old_part, old_saved, new_part = (os.path.join(d, n) for n in ("a.mp4.part", "keep.mp4", "b.mp4.part"))
        for f in (old_part, old_saved, new_part): open(f, "w").close()
        os.utime(old_part, (1, 1)); os.utime(old_saved, (1, 1))
        clean_partials(d)
        self.assertEqual(sorted(os.listdir(d)), ["b.mp4.part", "keep.mp4"])


class Streaming(unittest.TestCase):
    """The computer plays a file that stays on the phone: every byte is fetched from the phone on demand."""
    DATA = bytes(range(256)) * 20000                      # ~5 MB

    def setUp(self):
        import threading
        self.opened = []
        self.hub = RemoteHub(lambda c, v: None, "", "", None, lambda u, m, n: self.opened.append((u, m, n)))
        self.port = self.hub.start("tok", 18990)
        self.base = f"http://127.0.0.1:{self.port}"
        self.stop = False
        self.served = []
        self.phone = threading.Thread(target=self._phone, daemon=True); self.phone.start()

    def tearDown(self):
        self.stop = True; self.hub.stop()

    def _phone(self):                                      # what the phone page does
        while not self.stop:
            job = self.hub.stream_poll(0.2)
            if job:
                self.served.append((job["start"], job["end"]))
                self.hub.stream_data(job["sid"], job["rid"], self.DATA[job["start"]:job["end"] + 1])

    def open(self, name="clip.mp4"):
        req = urllib.request.Request(f"{self.base}/api/stream/open?name={name}&size={len(self.DATA)}&mode=play", data=b"", method="POST", headers={"X-Flow-Token": "tok"})
        with urllib.request.urlopen(req, timeout=5) as r: return json.loads(r.read())

    def test_whole_file_and_ranges(self):
        self.assertTrue(self.open()["ok"])
        url, mode, name = self.opened[0]
        self.assertEqual((mode, name), ("play", "clip.mp4")); self.assertIn("/stream/", url)
        url = url.replace("127.0.0.1", "127.0.0.1")
        with urllib.request.urlopen(url, timeout=10) as r:
            self.assertEqual(r.status, 200); self.assertEqual(r.headers["Accept-Ranges"], "bytes")
            self.assertEqual(r.read(), self.DATA)
        for hdr, want in (("bytes=1000-1999", self.DATA[1000:2000]), ("bytes=4999000-", self.DATA[4999000:]), ("bytes=-500", self.DATA[-500:])):
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": hdr}), timeout=10) as r:
                self.assertEqual(r.status, 206); self.assertEqual(r.read(), want, hdr)

    def test_only_asked_for_bytes_are_fetched(self):
        self.open(); url = self.opened[0][0]
        self.served.clear()
        with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=2000000-2000099"}), timeout=10) as r:
            r.read()
        self.assertEqual(self.served, [(2000000, 2000099)])

    def test_bad_range_and_unknown_stream(self):
        self.open(); url = self.opened[0][0]
        with self.assertRaises(urllib.error.HTTPError) as c:
            urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={len(self.DATA)}-"}), timeout=5)
        self.assertEqual(c.exception.code, 416)
        with self.assertRaises(urllib.error.HTTPError) as c:
            urllib.request.urlopen(url.replace("/stream/", "/stream/nope"), timeout=5)
        self.assertEqual(c.exception.code, 404)

    def test_phone_api_needs_token_and_media_only(self):
        req = urllib.request.Request(f"{self.base}/api/stream/open?name=a.mp4&size=5", data=b"", method="POST")
        with self.assertRaises(urllib.error.HTTPError) as c: urllib.request.urlopen(req, timeout=5)
        self.assertEqual(c.exception.code, 403)
        for name in ("evil.exe", "x.srt"):
            req = urllib.request.Request(f"{self.base}/api/stream/open?name={name}&size=5", data=b"", method="POST", headers={"X-Flow-Token": "tok"})
            with self.assertRaises(urllib.error.HTTPError) as c: urllib.request.urlopen(req, timeout=5)
            self.assertEqual(c.exception.code, 415)
        self.assertEqual(self.opened, [])

    def test_closing_a_stream_stops_playback_of_it(self):
        self.open(); url = self.opened[0][0]; sid = url.split("/stream/")[1].split("/")[0]
        self.hub.stream_close(sid)
        with self.assertRaises(urllib.error.HTTPError) as c: urllib.request.urlopen(url, timeout=5)
        self.assertEqual(c.exception.code, 404)

    def test_lost_phone_is_reaped(self):
        import flow.remote as R
        self.open(); self.assertEqual(self.hub.stream_count(), 1)
        sid = next(iter(self.hub._streams)); self.hub._streams[sid].last_poll -= R.STREAM_LOST + 1
        self.hub.reap_streams(); self.assertEqual(self.hub.stream_count(), 0)
