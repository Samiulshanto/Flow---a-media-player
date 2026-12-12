"""Search: query language, ranking, typo tolerance, filters, completion, result keys, and the phone endpoints."""
import json, os, sys, time, unittest, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests", "qtstub"))
sys.path.insert(0, ROOT)
from flow.remote import COMMANDS, RemoteHub
from flow.search import Query, SearchControl, SearchIndex, highlight_html, norm

MB, GB = 1 << 20, 1 << 30
SNAP = {"/h": {"label": "~", "dirs": {
    "/h/Movies/Avatar Collection": [
        ["Avatar.2009.1080p.BluRay.mkv", 3 * GB, "movies"],
        ["Avatar.The.Way.of.Water.2022.2160p.mkv", 4 * GB, "movies"],
        ["Avatar.Trailer.mp4", 10 * MB, "extras"]],
    "/h/Movies": [["Inception.2010.720p.mp4", 1 * GB, "movies"], ["Interstellar.2014.IMAX.mkv", 5 * GB, "movies"],
                  ["The.Dark.Knight.2008.mkv", 2 * GB, "movies"]],
    "/h/Music/Chill": [["Lofi Night Drive.mp3", 8 * MB, "audio"], ["Midnight City.flac", 30 * MB, "audio"]],
    "/h/TV/Breaking Bad/Season 1": [["Breaking.Bad.S01E01.mkv", 700 * MB, "series"]],
}}}


def titles(res): return [r["title"] for r in res]


class QueryParsing(unittest.TestCase):
    def test_terms_exclusions_and_phrases(self):
        q = Query('dark "way of" -trailer -"bad idea"')
        self.assertEqual(q.terms, ["dark", "way of"])
        self.assertEqual(q.excl, ["trailer", "bad idea"])

    def test_operators(self):
        q = Query("type:video ext:.MKV in:Downloads size:>1gb avatar")
        self.assertEqual((q.type, q.ext, q.inn, q.smin, q.terms), ("video", "mkv", ["downloads"], GB, ["avatar"]))
        q = Query("size:100mb-2gb"); self.assertEqual((q.smin, q.smax), (100 * MB, 2 * GB))
        self.assertEqual(Query("size:<500mb").smax, 500 * MB)
        self.assertTrue(Query("").empty); self.assertTrue(Query("   ").empty)
        self.assertTrue(Query("type:").empty)                              # operator typed, value not yet
        self.assertEqual(Query("nosuch:thing").terms, ["nosuch", "thing"])  # unknown operators are just words

    def test_norm_keeps_positions(self):
        self.assertEqual(len(norm("A.B-c_[d]")), len("A.B-c_[d]"))


class Engine(unittest.TestCase):
    def setUp(self):
        self.ix = SearchIndex(); self.ix.rebuild(SNAP)

    def test_counts(self):
        self.assertEqual(self.ix.total, 9); self.assertEqual(self.ix.folders, 4)

    def test_all_words_must_match(self):
        self.assertEqual(titles(self.ix.search("avatar water")), ["Avatar.The.Way.of.Water.2022.2160p.mkv"])
        self.assertEqual(self.ix.search("avatar zebra"), [])

    def test_whole_word_beats_partial(self):
        r = titles(self.ix.search("inter"))
        self.assertEqual(r[0], "Interstellar.2014.IMAX.mkv")

    def test_typos_and_missing_letters(self):
        self.assertEqual(titles(self.ix.search("avtar"))[0][:6], "Avatar")
        self.assertIn("Interstellar.2014.IMAX.mkv", titles(self.ix.search("intrstlr")))
        self.assertIn("Midnight City.flac", titles(self.ix.search("mdnght")))

    def test_folder_names_count(self):
        self.assertEqual(titles(self.ix.search("breaking season")), ["Breaking.Bad.S01E01.mkv"])
        self.assertIn("Lofi Night Drive.mp3", titles(self.ix.search("chill lofi")))

    def test_phrase_and_exclusion(self):
        self.assertEqual(titles(self.ix.search('"way of water"')), ["Avatar.The.Way.of.Water.2022.2160p.mkv"])
        r = titles(self.ix.search("avatar -trailer -2009"))
        self.assertEqual(r, ["Avatar.The.Way.of.Water.2022.2160p.mkv"])

    def test_filters(self):
        self.assertTrue(all(r["kind"] == "audio" for r in self.ix.search("type:audio")))
        self.assertEqual(len(self.ix.search("type:audio")), 2)
        self.assertEqual(titles(self.ix.search("ext:flac")), ["Midnight City.flac"])
        self.assertEqual(titles(self.ix.search("avatar size:>3.5gb")), ["Avatar.The.Way.of.Water.2022.2160p.mkv"])
        self.assertEqual(set(titles(self.ix.search("in:chill"))), {"Lofi Night Drive.mp3", "Midnight City.flac"})
        self.assertEqual({r["title"] for r in self.ix.search("type:series")}, {"Breaking.Bad.S01E01.mkv"})
        self.assertEqual({r["title"] for r in self.ix.search("type:folder avatar")}, {"Avatar Collection"})
        self.assertTrue(all(r["kind"] != "folder" for r in self.ix.search("avatar")[:3]))

    def test_extras_rank_lower(self):
        r = titles(self.ix.search("avatar"))
        self.assertEqual(r[-1] if "Avatar Collection" not in r[-1] else r[-2], "Avatar.Trailer.mp4")

    def test_boosts_move_results_up(self):
        base = titles(self.ix.search("avatar"))
        boosted = titles(self.ix.search("avatar", boosts={"/h/Movies/Avatar Collection/Avatar.Trailer.mp4": 500}))
        self.assertNotEqual(base[0], "Avatar.Trailer.mp4"); self.assertEqual(boosted[0], "Avatar.Trailer.mp4")

    def test_spans_line_up_with_the_title(self):
        r = self.ix.search("water")[0]
        a, b = r["spans"][0]
        self.assertEqual(r["title"][a:b].lower(), "water")
        html = highlight_html("A<b>&c", [[0, 1]], "#fff")
        self.assertIn("&lt;b&gt;&amp;c", html); self.assertNotIn("<b>&", html.replace("<b>A</b>", ""))

    def test_completion(self):
        self.assertEqual(self.ix.complete("inte"), ["interstellar"])
        self.assertEqual(self.ix.complete("x"), []); self.assertEqual(self.ix.complete("zzz"), [])

    def test_keys_are_opaque_and_resolvable(self):
        r = self.ix.search("midnight")[0]
        self.assertRegex(r["key"], r"^[0-9a-f]{16}$")
        self.assertEqual(self.ix.resolve(r["key"]), "/h/Music/Chill/Midnight City.flac")
        self.assertIsNone(self.ix.resolve("0" * 16)); self.assertIsNone(self.ix.resolve("../../etc/passwd"))

    def test_a_rebuild_swaps_cleanly(self):
        self.ix.rebuild({}); self.assertEqual(self.ix.search("avatar"), [])
        self.ix.rebuild(SNAP); self.assertTrue(self.ix.search("avatar"))

    def test_large_index_is_fast(self):
        snap = {"/h": {"label": "~", "dirs": {}}}
        for d in range(2000):
            snap["/h"]["dirs"]["/h/m/f%d" % d] = [["movie %d part %d.mkv" % (d, i), MB, "movies"] for i in range(50)]
        ix = SearchIndex(); ix.rebuild(snap)                                  # 100k files
        t = time.time(); r = ix.search("movie 1999 part 49"); dt = time.time() - t
        self.assertEqual(titles(r)[0], "movie 1999 part 49.mkv"); self.assertLess(dt, 1.5)


class _Sig:
    def __init__(self): self.slots = []
    def connect(self, f): self.slots.append(f)


class FakePlayer:
    def __init__(self):
        self.recentChanged, self.queueChanged = _Sig(), _Sig()
        self.recent, self.queue = [], []


class FakeLib:
    indexChanged = _Sig()
    scanning = False
    def snapshot(self): return SNAP


class Control(unittest.TestCase):
    def test_empty_query_gives_suggestions_and_urls_play(self):
        pl = FakePlayer(); ctl = SearchControl(FakeLib(), pl)
        ctl.index.rebuild(SNAP)
        res, hints = ctl.run_query("")
        self.assertTrue(res and all(r["src"] in ("folder", "continue", "recent", "queue") for r in res))
        res, _ = ctl.run_query("https://example.com/a.m3u8")
        self.assertEqual((res[0]["kind"], res[0]["src"]), ("url", "stream"))
        res, hints = ctl.run_query("inter")
        self.assertEqual(hints, ["interstellar"]); self.assertEqual(res[0]["src"], "library")
        ctl.shutdown()


class Simple(unittest.TestCase):
    def test_click_rescans_once_and_search_uses_loaded_index(self):
        class Lib(FakeLib):
            def __init__(s): s.n = 0
            def rescan(s): s.n += 1
        lib = Lib(); ctl = SearchControl(lib, FakePlayer())
        ctl.focusSearch(); ctl.focusSearch(); ctl.focusSearch()
        self.assertEqual(lib.n, 1)                      # clicking again does not rescan again
        ctl.query("inter"); ctl._run()                  # what the debounce timer does
        self.assertTrue(ctl._results and ctl._results[0]["title"].lower().startswith("interstellar"))
        self.assertFalse(hasattr(ctl, "_worker"))       # no background thread any more
        ctl.shutdown()


class PhoneApi(unittest.TestCase):
    def setUp(self):
        self.seen = []
        def on_search(q):
            self.seen.append(q); return {"q": q, "results": [{"key": "a" * 16, "title": "x"}], "hints": [], "status": "ok"}
        self.cmds = []
        self.hub = RemoteHub(lambda c, v: self.cmds.append((c, v)), on_search=on_search)
        self.port = self.hub.start("tok", 18950)

    def tearDown(self): self.hub.stop()

    def get(self, path, tok="tok"):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (self.port, path), headers={"X-Flow-Token": tok} if tok else {})
        try:
            with urllib.request.urlopen(req, timeout=5) as r: return r.status, r.read()
        except urllib.error.HTTPError as e: return e.code, e.read()

    def test_search_endpoint_needs_the_token_and_passes_the_query(self):
        self.assertEqual(self.get("/api/search?q=hi", tok=None)[0], 403)
        self.assertEqual(self.get("/api/search?q=hi", tok="bad")[0], 403)
        st, body = self.get("/api/search?q=av%20tar")
        self.assertEqual(st, 200); self.assertEqual(json.loads(body)["results"][0]["key"], "a" * 16)
        self.assertEqual(self.seen, ["av tar"])
        self.get("/api/search?q=" + "x" * 900); self.assertEqual(len(self.seen[-1]), 200)    # capped

    def test_play_and_queue_commands_only_accept_keys(self):
        self.assertIn("playKey", COMMANDS); self.assertIn("queueKey", COMMANDS)
        self.assertTrue(self.hub.command("playKey", "0123456789abcdef"))
        self.assertTrue(self.hub.command("queueKey", "fedcba9876543210"))
        for bad in ("/etc/passwd", "../x", "0123456789ABCDEF", "short", "0123456789abcdef0", 5, None, ["a" * 16]):
            self.assertFalse(self.hub.command("playKey", bad), bad)
        self.assertEqual(self.cmds, [("playKey", "0123456789abcdef"), ("queueKey", "fedcba9876543210")])


if __name__ == "__main__":
    unittest.main()
