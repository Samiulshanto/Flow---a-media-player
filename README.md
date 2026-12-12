<div align="center">

<img src="logo.png" alt="Flow~ logo" width="120">

# Flow~

### A small, quiet media player that stays out of your way.

Video, music and streams · instant search · phone remote · two moods

[![Version](https://img.shields.io/badge/version-1.4.0-white?style=for-the-badge&labelColor=111111)](https://github.com/YOUR_USER/YOUR_REPO/releases/latest)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](#-download)
[![Linux](https://img.shields.io/badge/Linux-build%20it%20yourself-444444?style=for-the-badge&logo=linux&logoColor=white)](#-build-it-yourself)
[![macOS](https://img.shields.io/badge/macOS-build%20it%20yourself-444444?style=for-the-badge&logo=apple&logoColor=white)](#-build-it-yourself)
[![License](https://img.shields.io/badge/license-personal%20use%20only-c0392b?style=for-the-badge&labelColor=111111)](LICENSE)

[**Download**](#-download) · [**Features**](#-features) · [**Search**](#-search) · [**Phone remote**](#-phone-remote) · [**Build it**](#-build-it-yourself) · [**Developer guide**](#-developer-guide) · [**License**](#-license)

<br>

<img src="docs/screenshots/library.jpg" alt="Flow~ library" width="880">

</div>

<br>

> **Free for personal use. The source is public, but it is not for sale.**
> You can read it, build it and tweak it for yourself. You may not sell it, use it commercially or publish modified copies.
> Details in the [license](#-license). (This is *source-available*, not "open source" in the OSI sense.)

---

## ⬇ Download

<div align="center">

<a href="https://github.com/Samiulshanto/Flow---a-media-player/releases/tag/Flow">
  <img src="https://img.shields.io/badge/%E2%AC%87%20%20Download%20for%20Windows-Flow~%20Setup-0078D6?style=for-the-badge&logo=windows&logoColor=white&labelColor=111111" alt="Download Flow~ for Windows" height="64">
</a>

**Windows 10 / 11 · 64-bit · free**

<sub>Open the page, then under <b>Assets</b> click <code>Flow-Setup-&lt;version&gt;-x64.exe</code>.</sub>

</div>

| Windows file | What it is |
|:--|:--|
| `Flow-Setup-<version>-x64.exe` | **Recommended.** Normal installer. No admin rights needed. Shortcuts, *Open with*, uninstaller. |
| `Flow-<version>-x64-single-file.exe` | One file, no install, just double-click. First start is a bit slower. |
| `Flow-<version>-windows-portable.zip` | Unzip anywhere and run `Flow.exe`. Settings stay in the folder. |

> Windows may show a blue **SmartScreen** box ("Windows protected your PC") because the app is new and not code-signed.
> Click **More info → Run anyway**.

**Uninstall.** *Settings → Apps → Flow~ → Uninstall*. It asks if you also want your settings and history removed; your media files are never touched.

### 🐧 Linux and 🍎 macOS

I only publish the Windows download. Flow~ is written in cross-platform Python and Qt, and you are free to **build it yourself** for Linux or macOS
(an AppImage, `.deb`, or `.dmg` is one command, see [Build it yourself](#-build-it-yourself)). Those builds are for your own use under the [license](LICENSE);
they are not tested or supported as well as the Windows one.

<details>
<summary><b>Linux: libraries Flow~ needs</b></summary>

Most desktops already have them. On a bare install:

```bash
sudo apt install libegl1 libgl1 libxkbcommon-x11-0 libxcb-cursor0 libpulse0
```

On WSL, Windows 11 (WSLg) is needed to show the window.
</details>

---

## ✨ Features

| | |
|:--|:--|
| 🎬 **Plays almost anything** | Video, audio and network streams (`http`, `https`, `rtsp`, `rtmp`) with a clean black-and-white interface. |
| 🔎 **Instant search** | Type and see matches from every video and song on your computer, even with typos. Also from your phone. |
| ⏯ **Resume** | Continue exactly where you stopped. The *Continue* button on the home screen takes you back. |
| 🎨 **Picture looks** | HDR, Cinema and Vibrant presets, plus brightness, contrast, colour, warmth, vignette and 2.39:1 bars. |
| 💬 **Subtitles** | Automatic `.srt .ass .ssa .vtt .sub`, embedded text tracks, drag and drop, sync with `Z` / `X`. |
| 🌗 **Two moods** | *Minimal* (black and white) or *Flow* (soft animated glow; Neon Drift, Eclipse, Neuro, Auro). |
| 📱 **Phone remote** | Scan a QR code, control playback, search, or send a video from the phone and play it on the computer. |
| 🔒 **Private** | No account, no ads, no telemetry. Everything stays on your computer. |

<table>
<tr>
<td width="50%"><img src="docs/screenshots/flow-mood.jpg" alt="Flow mood"><br><sub><b>Flow mood</b> - soft glow, four colour schemes</sub></td>
<td width="50%"><img src="docs/screenshots/search-home.jpg" alt="Search suggestions"><br><sub><b>Suggestions</b> - continue, recent, queue, big folders</sub></td>
</tr>
</table>

**Formats**

| Type | Extensions |
|:--|:--|
| Video | mp4 m4v mkv avi mov webm flv m2ts mts wmv mpg mpeg 3gp ogv vob asf divx |
| Audio | mp3 flac wav aac m4a ogg oga opus wma aiff ape mka |
| Streams | http, https, rtsp, rtmp links |

Image-based subtitles (PGS, VobSub, DVB) are not supported. Use `.srt`.

---

## 🎮 Using Flow~

Drop files or folders on the window, press `Ctrl+O`, or use **Open with → Flow~** in your file manager.
`Ctrl+B` opens the library, `Ctrl+L` the queue, `Ctrl+,` the settings.

<details open>
<summary><b>Keyboard shortcuts</b></summary>

| Key | Action |
|:--|:--|
| `Space` `K` | play / pause |
| `←` `→` | skip back / forward (`Shift` = bigger jump) |
| `↑` `↓` | volume |
| `M` | mute |
| `N` `P` (or `Ctrl+→` `Ctrl+←`) | next / previous |
| `[` `]` (or `-` `=`) | slower / faster |
| `V` | cycle picture look |
| `C` / `Shift+C` | cycle subtitles / load a subtitle file |
| `Z` `X` | subtitle sync -0.1 s / +0.1 s |
| `F` `F11` | fullscreen |
| `Ctrl+K` `Ctrl+F` `/` | search |
| `Ctrl+O` | open files |
| `Ctrl+B` | library |
| `Ctrl+L` | queue |
| `Ctrl+M` | switch Minimal / Flow mood |
| `Ctrl+Shift+R` | phone remote |
| `Ctrl+,` | settings |
| `Esc` | back / close |

While the search bar is focused, the single-key shortcuts pause (so typing `m` does not mute). They come back when you leave the search.
</details>

---

## 🔎 Search

<div align="center">
<img src="docs/screenshots/search-typed.jpg" alt="Search results as you type" width="800">
</div>

The search bar sits at the **top centre of the file view** (it is hidden while a video plays). Click it, or press `Ctrl+K`, `Ctrl+F` or `/`, and type.
Flow~ searches the library it has already loaded (home folder and all drives). Clicking the bar also refreshes the library once in the background, so new files show up.

- **Typo-friendly.** `avtar` finds *Avatar*, `intrstlr` finds *Interstellar*. All words must match in the file name or its folder names.
- **Suggestions.** An empty box shows *Continue watching*, recent files, your queue and your biggest folders. Press `Tab` to complete a word.
- **Paste a link or a path.** `https://...` plays the stream; a full file or folder path opens it.
- **Keys.** `Enter` plays (the rest of the folder queues behind it), `Shift+Enter` adds to the queue, `Alt+Enter` shows the file in your file manager, `Esc` clears and closes.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/search-typo.jpg" alt="Typo search"><br><sub>A typo still finds the file</sub></td>
<td width="50%"><img src="docs/screenshots/search-operators.jpg" alt="Operators"><br><sub>Operators narrow it down</sub></td>
</tr>
</table>

| Operator | Example | Meaning |
|:--|:--|:--|
| words | `dark knight` | every word must match |
| phrase | `"way of water"` | exact phrase |
| exclude | `-trailer` | leave out anything with that word |
| kind | `type:video` `type:audio` `type:series` `type:movie` `type:folder` | only that kind |
| format | `ext:mkv` | only that file type |
| place | `in:downloads` | only inside a folder whose path contains the word |
| size | `size:>1gb` `size:<500mb` `size:100mb-2gb` | file size |

Files you just added appear after the next library scan (it runs when you click the search bar, on *Rescan*, or on start-up if *scan on launch* is on).

---

## 📱 Phone remote

<div align="center">
<img src="docs/screenshots/phone-remote.jpg" alt="Phone remote" width="880">
</div>

1. Click the phone icon at the top right (or press `Ctrl+Shift+R`) and switch **Phone remote** on.
2. Scan the QR code with your phone camera. Phone and computer must be on the **same Wi-Fi**.
3. The page controls playback, volume, speed, subtitles, audio tracks, picture looks, the queue and *Recent*.
4. **Search from the phone.** Tap the search bar under the header; it uses the same index as the computer. Tap a result to play it on the computer, **+** to queue it. All operators work.

**Send a file from the phone** (upload icon in the bottom bar):

| Mode | What happens |
|:--|:--|
| **Stream now** | The file stays on the phone and plays on the computer live. No copy, starts at once, seeking works. Keep the phone page open with the screen on. |
| **Upload & save** | The file is copied to the computer (`Videos/Flow from phone`), then played. |

Either way you can **Play now** or **Add to queue**. The top right of the phone page shows connection quality (Max / Good / Poor / Bad) with the measured speed.

> **Security.** The remote is **off by default**. When on, only devices on your local network that know the secret in the QR code can use it. *New code* makes a new secret and signs out every phone. Only media and subtitle files are accepted for upload. It is plain HTTP on your LAN; never forward its port to the internet.

---

## 🩺 Troubleshooting

| Problem | What to try |
|:--|:--|
| Phone can't open the page | Same Wi-Fi? Some guest / "AP isolation" networks block device-to-device traffic. Allow Flow~ on **private networks** in the firewall prompt. |
| Stream is choppy | Use 5 GHz Wi-Fi, or **Upload & save** for very high-bitrate 4K files. |
| No picture button | It only appears while a video is loaded. |
| Subtitles missing | Image subtitles (PGS/VobSub) are unsupported; use `.srt`. |
| Old icon after an update (Windows) | Restart Explorer or sign out and in once; Windows caches icons. |
| Crash or odd behaviour | Open `crash.log` and `flow.log` in the data folder below and attach them to a GitHub issue. |
| Settings acting up | Close Flow~, rename the data folder below, start again. |

**Where data lives.** `%LOCALAPPDATA%\flow-media-player` (Windows), `~/.local/share/flow-media-player` (Linux),
`~/Library/Application Support/flow-media-player` (macOS). Portable and per-user Windows installs keep it in a `data` folder next to the program when that is writable.

---

## 🛠 Build it yourself

This is how you get Flow~ on **Linux or macOS** (only Windows is published), or make your own Windows copy. You need **Python 3.10+**. Nothing else is installed by hand: the build script installs PyInstaller, Pillow, PySide6 and NumPy for you.

```bash
git clone https://github.com/Samiulshanto/Flow---a-media-player.git
cd Flow---a-media-player
python build.py
```

`build.py` asks what you want to make for the system you are on:

| System | Choices |
|:--|:--|
| 🪟 Windows | Installer (`Setup.exe`) · one single `Flow.exe` · portable folder (`.zip`) · all |
| 🐧 Linux | AppImage · `.deb` · `.tar.gz` with `install.sh` · one single binary · all |
| 🍎 macOS | `.dmg` · `Flow.app` in a `.zip` · both |

Results land in `dist/`. To skip the question (scripts, CI): `python build.py --target installer` (also `onefile`, `portable`, `appimage`, `deb`, `tar`, `binary`, `dmg`, `app`, `all`).
Other flags: `--clean` (wipe `build/` and `dist/` first), `--icons-only`, `--no-install` (do not pip-install anything), `--version 1.4.1`.

- The **Windows installer** needs [Inno Setup 6](https://jrsoftware.org/isdl.php) (free; `winget install JRSoftware.InnoSetup`). `build.py` finds it, or installs it with winget. Without it you still get the portable zip.
- The **AppImage** needs `appimagetool`; `build.py` downloads it once into `build/tools`.
- PyInstaller cannot cross-compile. Build on each OS, or let the included GitHub Actions workflow do all three on a `v*` tag.

**Just run it from source:**

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py [file-or-folder ...]
```

On Linux you may need the Qt libraries listed in the download section. When running from source, settings, cache and logs live in `./data`.

---

## 👩‍💻 Developer guide

<details>
<summary><b>Repository layout</b></summary>

```
app.py                    entry point (python app.py)
build.py                  one-command build with a menu: icons, shaders, PyInstaller, installer/package
installer/flow.iss        Inno Setup 6 script (called by build.py, or compile by hand)
icons/app_master.ico      THE app icon (all sizes 16-256). Everything else is derived from it
logo.png                  logo used inside the UI and on the phone page
fonts/                    JetBrains Mono (+ OFL.txt)
LICENSE                   personal-use license + third-party notices
README.md                 this file
docs/screenshots/         the pictures used above
data/                     runtime settings/cache when running from source
tests/                    unittest suite + tests/qtstub (tiny Qt stand-in, no display needed)
.github/workflows/build.yml   CI: builds Windows, macOS, Linux packages on a tag
flow/
  main.py                 start-up: Qt app, icon, objects, QML context, crash log
  constants.py            app identity, file types, theme, FX presets, Flow palettes, DEFAULTS (every setting)
  paths.py                resource_path(), data_dir() (portable-first), frozen detection
  platform_setup.py       log file, stderr noise filter, bundled fonts
  appicon.py              single source of truth for icons; Windows AppUserModelID
  prefs.py                QSettings-backed settings exposed to QML as `cfg`
  player.py               PlayerController (QML `player`): queue, playback, resume, volume, speed, FX, recent
  library.py              scanner thread + tree model (QML `library`), cached snapshot, indexChanged signal
  search.py               SearchIndex (Qt-free engine) + SearchControl (QML `search`)
  subs.py                 subtitle engine, Qt-free
  dsp.py / visualizer.py  audio analysis (Qt-free) / feed exposed as `wavefeed`
  remote.py               RemoteHub (Qt-free HTTP server) + RemoteControl (QML `remote`)
  remote_page.py          the whole phone web page as one HTML string
  qr.py                   dependency-free QR encoder
  glyphs.py               SVG path data for icons (QML and the phone page)
  utils.py                pure helpers
  qml/main.qml            the whole UI
  qml/GlowSurface.qml     glow panels, qml/FlowGradient.qml backdrop, qml/VideoFX.qml picture shader
  qml/shaders/glow.frag   (+ compiled glow.frag.qsb, generated by build.py)
```
</details>

<details>
<summary><b>Architecture: Python ⇄ QML</b></summary>

Python owns state and logic, QML owns the interface. `main.py` publishes objects as context properties:

| QML name | Python | Role |
|:--|:--|:--|
| `player` | `PlayerController` | everything about playback and the queue |
| `library` | `LibraryModel` | file scan, tree model, filters |
| `search` | `SearchControl` | results, hints, status; play / queue / reveal |
| `remote` | `RemoteControl` | phone remote: on/off, URL, QR rows, clients |
| `cfg` | `Prefs.map` | persisted settings (QQmlPropertyMap) |
| `UI` | theme map | colours (`UI.c0..c4`, `UI.accent`, ...). They arrive as **strings**: wrap with `readonly property color x: UI.c0` |
| `wavefeed` | `Visualizer` | spectrum and wave for the visualiser |

Rules that bit us before:
- Never touch Qt objects from non-GUI threads (use a Signal as the hop, see `remote._command`).
- `QQmlPropertyMap` values change via `map.insert`.
- QML `Canvas` does not repaint in an already-open popup (the QR code is a Repeater of Rectangles for that reason).
- **Do not use `hashlib` in code that runs on the user's PC.** On some Windows machines Python 3.15's `blake2s` hit an illegal CPU instruction (`0xc000001d`) and killed the app. Search keys are random tokens instead.
- Keep results handed to QML small (strings and small ints, no 64-bit values or deep lists).

**Settings.** Defaults live in `constants.DEFAULTS`. A new setting = add a default, read it with `cfg.name` in QML, change it with `cfg.name = v` or `Prefs.set(key, value)`. Stored in `data/settings.ini` via QSettings.

**Player.** `PlayerController` wraps `QMediaPlayer` and the audio output. Queue entries are dicts with `url` / `title`. Resume points and the recent list live in settings keyed by file. `playFromLibrary(path)` queues the folder and starts at the file. `VideoFX.qml` applies the picture presets.

**Subtitles (`subs.py`).** Sidecar files first (`.srt .ass .ssa .vtt .sub`, several languages), then text tracks inside the file. Image subtitles are unsupported on purpose.

**Library (`library.py`).** A background scan walks the home folder and (Windows) every drive or (Linux, macOS) mounted volumes, skipping system and cache folders. Result: `_snapshot = {root: {label, dirs: {dir: [[name, size, cat, ...]]}}}`. The snapshot is **replaced, never edited**. It is cached on disk for an instant start. `indexChanged` fires on partial and final updates.
</details>

<details>
<summary><b>Search internals (<code>search.py</code>)</b></summary>

**Engine (`SearchIndex`, Qt-free).** `rebuild(snapshot)` builds one tuple per file and folder (folders first) plus one lower-case blob `name-words \x01 folder-words` per line. `norm()` lower-cases and turns punctuation into spaces **one-to-one**, so match positions equal positions in the original title (used for highlighting).

Query pipeline:
1. `Query` parses words, `"phrases"`, `-exclude`, `type:` `ext:` `in:` `size:`. Unknown `key:` = plain words.
2. Candidates: `str.find` over the blob for the longest term, `bisect` from offset to line, remaining terms checked on the line. With fewer than 6 hits and a term of 3+ letters, a fuzzy pass (letters in order) adds typo matches.
3. Filters, then scoring (whole word > word start > inside > folder name > fuzzy; bonuses for phrase, starts-with, coverage; penalties for extras and folders; recent/queue boosts). Top N via `heapq.nlargest`.
4. Each result gets an opaque 16-hex key stored in a bounded map. **The phone only ever sends keys**, never paths: remote commands cannot name arbitrary files.

`complete(prefix)` = bisect over the sorted vocabulary (Tab completion). About 50 ms on 200k files; the fuzzy pass is the slowest (150-200 ms).

**Qt side (`SearchControl`).** Everything runs on the GUI thread, on purpose: a 90 ms debounce `QTimer` runs the query, and the index is rebuilt from `library.snapshot()` 600 ms after `indexChanged` (or lazily before a query). No worker threads, no cross-thread signals. `focusSearch()` rescans the library (at most every 30 s, never during a scan). Empty query gives suggestions. A URL or an existing absolute path becomes the first result. Actions: `play`, `enqueue`, `reveal`, `phone_play(key, queue)`.

**UI.** A fixed bar at the top centre of `main.qml` (`sroot`, objectName `searchLayer`) and a dropdown panel shown while `win.searchOpen`. The box is a hand-drawn focusable `Item` (`field`, objectName `searchField`) that reads `Keys.onPressed`. It avoids `TextInput` / `TextField`, which hook into the Windows text-services layer and were a suspected crash source. It is square-cornered (radius 6) and visible only while `win.browserOpen`. Ctrl+V uses `search.clipboard()`; there is no IME input. All single-key `Shortcut`s are disabled while `win.searchOpen`. Never add buttons to the top toolbar; it overflows its panel past 7 buttons.

**Crash log.** `main.py` writes `data/crash.log` (faulthandler stacks, Qt warnings, search breadcrumbs). It is opened after the stderr filter, because that filter redirects file descriptor 2.
</details>

<details>
<summary><b>Phone remote internals</b></summary>

`RemoteHub` (Qt-free, unit-tested) is a `ThreadingHTTPServer`. `RemoteControl` is the QObject: on/off, token, QR rows, state snapshot every 400 ms, command dispatch to the GUI thread.

**Security model.** The QR code carries `http://<lan-ip>:8765/?t=<token>` (port search 8765..8784). Every route except the stream URL needs the token (`X-Flow-Token` header or `?t=`, compared with `hmac.compare_digest`). Off by default. Commands are a whitelist with type and range validation, bodies are capped at 4 KB, uploads are extension-whitelisted.

| Route | Method | Purpose |
|:--|:--|:--|
| `/` | GET | the phone page |
| `/font.ttf`, `/logo.png` | GET | assets |
| `/api/state` | GET | cached player snapshot |
| `/api/search?q=` | GET | `{results[], hints[], status}` (q capped at 200 chars) |
| `/api/probe` | GET | 512 KB blob for the connection meter |
| `/api/cmd` | POST | `{cmd, value}`: toggle, play, pause, next, prev, mute, seek, volume, speed, subtitle, audio, playIndex, fx..., `playKey`, `queueKey` |
| `/api/upload?name=&mode=` | POST | upload in 1 MB chunks to `.part`, then rename; 24 GB cap, 512 MB free-space reserve, never overwrites |
| `/api/stream/open` `/poll` `/data` `/close` | POST / GET | reverse streaming: the phone serves byte ranges of its local file |
| `/stream/<sid>/<name>` | GET / HEAD | local URL the player opens; Range requests become jobs for the phone |

**"Stream now".** `open` registers a stream and the app opens `http://127.0.0.1:<port>/stream/<sid>/<name>`. The player's Range requests are queued; the phone long-polls `/poll`, slices its `File`, and POSTs bytes to `/data`. No temp file on the computer.

**Phone page.** One HTML string with `__TOKEN__` and `__ICONS__` placeholders. The global `user-select:none` must not apply to inputs (phones refuse typing otherwise). The search page uses `history.pushState`, so the Android back button closes it. Spans from the server are code-point indexed, so the page uses `Array.from(title)`.

`qr.py` is a self-written QR encoder (byte mode, ECC M, versions 1-6), checked against OpenCV and the `qrcode` package.
</details>

<details>
<summary><b>Tests</b></summary>

```bash
python -W ignore -m unittest discover -s tests      # 94 tests, no display needed
```

`tests/qtstub` is a minimal fake PySide6 so the real `player.py`, `visualizer.py`, `remote.py` and `search.py` run in plain CPython. Suites: controller, dsp, subs, remote (QR, hub over real sockets, upload, streaming), search (query language, ranking, typos, filters, keys, phone endpoints). Add a test for every new command or query feature.

Not covered by tests (check by hand): real QML rendering, real audio/video decode, Windows and macOS behaviour, real phones.

Live check on Linux: run `Xvfb :99 -screen 0 1280x800x24 &`, start the app with `QT_QPA_PLATFORM=xcb DISPLAY=:99` and a `HOME` that holds sample media; use Playwright (Chromium, mobile 390x844) against the remote URL for the phone page.
</details>

<details>
<summary><b>Releasing</b></summary>

1. Bump `APP_VERSION` in `flow/constants.py` and the `AppVersion` default in `installer/flow.iss`.
2. Run the tests.
3. Build on each OS with `python build.py` (or push a `v*` tag and let CI do it).
4. Test the Windows installer on a clean VM: Start menu, desktop and taskbar icons, *Open with*, firewall rule, uninstall.
5. Test on a real phone: QR scan, control, search, upload, stream now.
6. Optional: code-sign `Flow.exe` and the Setup file to remove the SmartScreen warning.
7. Attach the files from `dist/` to a GitHub release.

**Icons.** One master: `icons/app_master.ico`. It is embedded in `Flow.exe`, used for the setup wizard, copied to `{app}\icons` for shortcuts, shown on file types, and loaded at runtime for the window and taskbar. The Windows `AppUserModelID` is set in code and on shortcuts. Never change the installer's `AppId` GUID (upgrades depend on it).
</details>

<details>
<summary><b>How to add things</b></summary>

- **Setting:** `constants.DEFAULTS` → QML control (`cfg.key`) → read in Python with `prefs.get`.
- **Phone command:** add to `COMMANDS` in `remote.py`, handle it in `RemoteControl._apply`, call `cmd("name", value)` in `remote_page.py`, add a test. Values that refer to files must be search keys, never paths.
- **Icon glyph:** add to `glyphs.py` (path in a 24x24 box); it works in QML (`Icon { name: ... }`) and on the phone page.
- **Search operator:** parse it in `Query.__init__`, apply it in `SearchIndex._filter`, list it in the chip rows (`main.qml`, `remote_page.py`), test it.
- **Palette:** add to `FLOW_PALETTES`.
- **Media type:** add the extension to `VIDEO_EXTS` / `AUDIO_EXTS`, and to `OpenWithProgids` in `installer/flow.iss`.
</details>

**Known limits.** Image subtitles are unsupported. The QR code holds links up to 106 bytes. The remote is plain HTTP on the LAN (token-protected, not encrypted). "Stream now" needs the phone page open with the screen on. New files show in search after a library rescan; there is no live file-system watching. The author tests on Linux, so Windows and macOS builds are best checked on those systems.

---

## 🤝 Contributing

Bug reports, ideas and pull requests are welcome. Please open an issue first for anything big. By sending a contribution you agree to section 4 of the [license](LICENSE).
When you report a crash, attach `crash.log` and `flow.log` from the data folder.

---

## 📜 License

**Flow~ Personal Use License.** Free for personal, non-commercial use. The source is public so you can read, build and modify it for yourself.

| ✅ You can | ❌ You can't |
|:--|:--|
| Use Flow~ for free on your own devices | Sell it, rent it or charge for it |
| Read, study, build and modify the code for yourself | Use it in anything commercial or paid, or with ads |
| Fork on GitHub and send pull requests | Publish modified copies or re-skins as a product |
| Share the original, unmodified downloads for free | Bundle it with other software or remove the credits |

Want to use it commercially? Ask first. Read the full text in [LICENSE](LICENSE). Third-party components (Qt, FFmpeg, JetBrains Mono and others) keep their own licenses, listed at the end of that file.

<div align="center">

<sub>Copyright © 2026 Md Samiul Hasan Shanto</sub>

</div>
