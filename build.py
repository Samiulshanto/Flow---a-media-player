#!/usr/bin/env python3
"""
Flow~ build script. Run it and answer the questions:

    python build.py

It asks what you want to make for the OS you are on:

    Windows   Installer (Setup.exe)  |  one single Flow.exe  |  portable folder (.zip)  |  all
    Linux     AppImage  |  .deb  |  .tar.gz with installer  |  one single binary  |  all
    macOS     .dmg  |  Flow.app (.zip)  |  all

Everything lands in ./dist. To skip the questions (CI, scripts) pass the answer:

    python build.py --target installer     Windows: installer | onefile | portable | all
    python build.py --target appimage      Linux:   appimage | deb | tar | binary | all
    python build.py --target dmg           macOS:   dmg | app | all
    python build.py --clean                wipe build/ and dist/ first
    python build.py --icons-only           only regenerate the icon set (build/icons)

The logo is applied everywhere from icons/app_master.ico (exe icon, window, taskbar, Start menu,
installer, Dock / .app, Linux menu and launcher).

PyInstaller cannot cross-compile: run this on each OS (or use .github/workflows/build.yml, which does
exactly that). Build packages (PyInstaller, Pillow, PySide6, numpy) are pip-installed automatically.
"""
from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import textwrap
import uuid
import zipfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
DIST = ROOT / "dist"
ICON_DIR = BUILD / "icons"
STAGE = BUILD / "stage"

APP_NAME = "Flow"                       # window / shortcut / .app name
EXE_NAME = "Flow"                       # executable name
DESKTOP_ID = "flow-media-player"        # Linux .desktop id / package name (matches flow/constants.py)
APP_ID = "Flow.MediaPlayer"             # Windows AppUserModelID (matches flow/constants.py)
BUNDLE_ID = "com.flow.mediaplayer"
SUMMARY = "A small, quiet media player"

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")

PNG_SIZES = (16, 24, 32, 48, 64, 96, 128, 256, 512)

# Qt parts Flow~ never uses - leaving them out keeps the installer small.
EXCLUDE_MODULES = [
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick", "PySide6.QtWebChannel",
    "PySide6.QtWebSockets", "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DInput", "PySide6.Qt3DLogic",
    "PySide6.Qt3DAnimation", "PySide6.Qt3DExtras", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtGraphs", "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtSql", "PySide6.QtTest",
    "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtBluetooth", "PySide6.QtNfc", "PySide6.QtSensors",
    "PySide6.QtSerialPort", "PySide6.QtLocation", "PySide6.QtPositioning", "PySide6.QtRemoteObjects",
    "PySide6.QtScxml", "PySide6.QtStateMachine", "PySide6.QtTextToSpeech", "PySide6.QtVirtualKeyboard",
    "tkinter", "unittest", "pytest",
]

HIDDEN_IMPORTS = [
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickControls2", "PySide6.QtMultimedia", "PySide6.QtSvg", "numpy",
]


# ----------------------------------------------------------------------------- helpers

def say(msg: str = "") -> None:
    print(msg, flush=True)


def step(msg: str) -> None:
    say("\n\033[1m==> %s\033[0m" % msg if sys.stdout.isatty() else "\n==> %s" % msg)


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    say("  $ " + " ".join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def read_version() -> str:
    try:
        text = (ROOT / "flow" / "constants.py").read_text(encoding="utf-8")
        m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', text)
        if m:
            return m.group(1)
    except OSError:
        pass
    return "1.0.0"


def arch_tag() -> str:
    m = platform.machine().lower()
    return {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64", "arm64": "arm64"}.get(m, m or "x64")


def deb_arch() -> str:
    return {"x64": "amd64", "arm64": "arm64"}.get(arch_tag(), arch_tag())


def ensure_python_packages(auto_install: bool) -> None:
    """Make sure PyInstaller, Pillow, PySide6 and numpy are importable (install them if allowed)."""
    needed = {"PyInstaller": "pyinstaller>=6.6", "PIL": "pillow", "PySide6": "PySide6>=6.8", "numpy": "numpy>=1.24"}
    missing = []
    for mod, spec in needed.items():
        try:
            __import__(mod)
        except ImportError:
            missing.append(spec)
    if not missing:
        return
    if not auto_install:
        sys.exit("Missing build packages: %s\nInstall with:  %s -m pip install %s" % (", ".join(missing), sys.executable, " ".join(missing)))
    step("Installing build packages: " + ", ".join(missing))
    base = [sys.executable, "-m", "pip", "install", "--upgrade", *missing]
    try:
        run(base)
    except subprocess.CalledProcessError:
        run(base + ["--break-system-packages"])      # Debian/Ubuntu "externally managed" Python


# ----------------------------------------------------------------------------- icons

def load_master_image():
    """Largest square image from icons/app_master.ico (falls back to logo.png)."""
    from PIL import Image
    ico = ROOT / "icons" / "app_master.ico"
    best = None
    if ico.is_file():
        try:
            im = Image.open(ico)
            sizes = sorted(im.info.get("sizes") or [im.size], key=lambda s: s[0])
            im.size = sizes[-1]
            best = im.convert("RGBA").copy()
        except Exception as e:                                   # noqa: BLE001
            say("  (could not read the .ico frames: %s - using logo.png)" % e)
    if best is None:
        best = Image.open(ROOT / "logo.png").convert("RGBA")
    # square it up (never stretch)
    w, h = best.size
    side = max(w, h)
    if w != h:
        canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
        canvas.paste(best, ((side - w) // 2, (side - h) // 2))
        best = canvas
    return best


def make_icons() -> dict[str, Path]:
    """Create flow.ico / flow.icns / PNG set from the one master icon."""
    from PIL import Image
    step("Preparing icons from icons/app_master.ico")
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    master = load_master_image()

    def sized(n: int):
        return master.resize((n, n), Image.LANCZOS)

    out: dict[str, Path] = {}
    for n in PNG_SIZES:
        p = ICON_DIR / ("flow-%d.png" % n)
        sized(n).save(p)
        out["png%d" % n] = p

    ico = ICON_DIR / "flow.ico"
    master_ico = ROOT / "icons" / "app_master.ico"
    want = {(s, s) for s in (16, 24, 32, 48, 64, 128, 256)}
    have = set()
    if master_ico.is_file():
        try:
            have = set(Image.open(master_ico).info.get("sizes") or [])
        except Exception:                                        # noqa: BLE001
            pass
    if want <= have:
        shutil.copy2(master_ico, ico)            # keep the hand-made frames exactly as they are
    else:
        sized(256).save(ico, format="ICO", sizes=sorted(want))
    out["ico"] = ico

    icns = ICON_DIR / "flow.icns"
    try:
        sized(1024).save(icns, format="ICNS")
        out["icns"] = icns
    except Exception as e:                                       # noqa: BLE001
        say("  (could not write .icns: %s)" % e)
    say("  icons ready in %s" % ICON_DIR)
    return out


# ----------------------------------------------------------------------------- shaders

def compile_shaders() -> None:
    """Re-compile qml/shaders/*.frag if the Qt shader tool is around and the source changed."""
    sh = ROOT / "flow" / "qml" / "shaders"
    frags = list(sh.glob("*.frag"))
    if not frags:
        return
    try:
        import PySide6
        qsb = Path(PySide6.__file__).parent / ("qsb.exe" if IS_WIN else "qsb")
    except ImportError:
        return
    if not qsb.is_file():
        qsb_path = shutil.which("qsb")
        if not qsb_path:
            return
        qsb = Path(qsb_path)
    for f in frags:
        out = f.with_suffix(".frag.qsb")
        if out.is_file() and out.stat().st_mtime >= f.stat().st_mtime:
            continue
        step("Compiling shader %s" % f.name)
        run([qsb, "--glsl", "100 es,120,150", "--hlsl", "50", "--msl", "12", "-o", out, f])


# ----------------------------------------------------------------------------- PyInstaller

def run_pyinstaller(icons: dict[str, Path], version: str, onefile: bool = False) -> Path:
    """Build the app. onefile=False: a folder (dist/Flow or dist/Flow.app). onefile=True: one executable
    (dist/onefile/Flow[.exe]). Returns the path."""
    import PyInstaller.__main__ as pyi
    step("Building %s with PyInstaller (this takes a few minutes)" % ("a single-file executable" if onefile else "the app folder"))
    sep = os.pathsep
    out_dir = DIST / "onefile" if onefile else DIST
    args = [
        str(ROOT / "app.py"),
        "--noconfirm", "--clean",
        "--windowed",
        "--onefile" if onefile else "--onedir",
        "--name", EXE_NAME,
        "--distpath", str(out_dir),
        "--workpath", str(BUILD / ("pyi-onefile" if onefile else "pyi")),
        "--specpath", str(BUILD),
        "--paths", str(ROOT),
        "--add-data", "%s%sflow/qml" % (ROOT / "flow" / "qml", sep),
        "--add-data", "%s%sfonts" % (ROOT / "fonts", sep),
        "--add-data", "%s%sicons" % (ROOT / "icons", sep),
        "--add-data", "%s%s." % (ROOT / "logo.png", sep),
        "--collect-submodules", "flow",
    ]
    for m in dict.fromkeys(HIDDEN_IMPORTS):
        args += ["--hidden-import", m]
    for m in EXCLUDE_MODULES:
        args += ["--exclude-module", m]
    if IS_WIN:
        args += ["--icon", str(icons["ico"])]
        ver = _windows_version_file(version)
        args += ["--version-file", str(ver)]
    elif IS_MAC:
        if "icns" in icons:
            args += ["--icon", str(icons["icns"])]
        args += ["--osx-bundle-identifier", BUNDLE_ID]
    else:
        args += ["--icon", str(icons["png256"])]
    pyi.run(args)

    if onefile:
        out = out_dir / (EXE_NAME + (".exe" if IS_WIN else ""))
    else:
        out = DIST / (EXE_NAME + ".app") if IS_MAC else DIST / EXE_NAME
    if not out.exists():
        sys.exit("PyInstaller finished but %s is missing" % out)
    return out


def _windows_version_file(version: str) -> Path:
    """Version resource so Explorer / Task Manager show 'Flow' with the right details."""
    parts = (re.findall(r"\d+", version) + ["0", "0", "0", "0"])[:4]
    tup = ", ".join(parts)
    text = textwrap.dedent("""\
        VSVersionInfo(
          ffi=FixedFileInfo(filevers=(%(t)s), prodvers=(%(t)s), mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
          kids=[
            StringFileInfo([StringTable('040904B0', [
              StringStruct('CompanyName', 'Md Samiul Hasan Shanto'),
              StringStruct('LegalCopyright', 'Copyright (c) 2026 Md Samiul Hasan Shanto. Freeware.'),
              StringStruct('FileDescription', 'Flow~ media player'),
              StringStruct('FileVersion', '%(v)s'),
              StringStruct('InternalName', 'Flow'),
              StringStruct('OriginalFilename', 'Flow.exe'),
              StringStruct('ProductName', 'Flow~'),
              StringStruct('ProductVersion', '%(v)s')])]),
            VarFileInfo([VarStruct('Translation', [1033, 1200])])
          ]
        )
        """) % {"t": tup, "v": version}
    p = BUILD / "version_info.txt"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


# ----------------------------------------------------------------------------- Windows installer

def find_iscc() -> str | None:
    found = shutil.which("iscc") or shutil.which("ISCC")
    if found:
        return found
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if not base:
            continue
        for sub in ("Inno Setup 6", "Programs/Inno Setup 6", "Inno Setup 5"):
            cand = Path(base) / sub / "ISCC.exe"
            if cand.is_file():
                return str(cand)
    return None


def build_windows(app_dir: Path | None, onefile: Path | None, icons: dict[str, Path], version: str, targets: set[str]) -> list[Path]:
    made: list[Path] = []
    step("Windows packages")
    arch = arch_tag()
    if onefile is not None:
        dst = DIST / ("Flow-%s-%s-single-file.exe" % (version, arch))
        shutil.copy2(onefile, dst)
        made.append(dst)
        say("  single file: %s" % dst.name)
    if app_dir is None:
        return made
    for name in ("LICENSE", "README.md"):
        if (ROOT / name).is_file():
            shutil.copy2(ROOT / name, app_dir / name)
    if "portable" in targets:
        zip_path = DIST / ("Flow-%s-windows-portable.zip" % version)
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for f in app_dir.rglob("*"):
                if f.is_file():
                    z.write(f, Path("Flow") / f.relative_to(app_dir))
        made.append(zip_path)
        say("  portable zip: %s" % zip_path.name)
    if "installer" not in targets:
        return made

    iscc = find_iscc()
    if not iscc and shutil.which("winget"):
        say("  Inno Setup not found - trying to install it with winget ...")
        subprocess.run(["winget", "install", "-e", "--id", "JRSoftware.InnoSetup", "--silent",
                        "--accept-package-agreements", "--accept-source-agreements"])
        iscc = find_iscc()
    iss = ROOT / "installer" / "flow.iss"
    if not iscc:
        say("  ! Inno Setup is not installed, so no Setup.exe was made.")
        say("    Install it (https://jrsoftware.org/isdl.php or `winget install JRSoftware.InnoSetup`)")
        say("    and run again, or compile %s yourself." % iss)
        return made
    run([iscc, "/Qp", "/DAppVersion=%s" % version, "/DSourceDir=%s" % app_dir, "/DOutputDir=%s" % DIST,
         "/DArchTag=%s" % arch, iss])
    setup = DIST / ("Flow-Setup-%s-%s.exe" % (version, arch))
    if setup.is_file():
        made.append(setup)
    return made


# ----------------------------------------------------------------------------- macOS

def build_macos(app_dir: Path, version: str, targets: set[str]) -> list[Path]:
    made: list[Path] = []
    step("macOS package")
    if shutil.which("codesign"):
        # ad-hoc signature: without any signature Apple-silicon Macs say the app is "damaged"
        subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(app_dir)])
    if "app" in targets:
        z = DIST / ("Flow-%s-%s-app.zip" % (version, arch_tag()))
        if shutil.which("ditto"):
            run(["ditto", "-c", "-k", "--keepParent", app_dir, z])
        else:
            with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
                for f in app_dir.rglob("*"):
                    if f.is_file():
                        zf.write(f, Path(app_dir.name) / f.relative_to(app_dir))
        made.append(z)
    if "dmg" not in targets:
        return made
    if not shutil.which("hdiutil"):
        say("  ! hdiutil not found - cannot make a .dmg")
        return made
    stage = STAGE / "dmg"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    shutil.copytree(app_dir, stage / app_dir.name, symlinks=True)
    shutil.copy2(ROOT / "LICENSE", stage / "LICENSE")
    (stage / "Applications").symlink_to("/Applications")
    dmg = DIST / ("Flow-%s-%s.dmg" % (version, arch_tag()))
    if dmg.exists():
        dmg.unlink()
    run(["hdiutil", "create", "-volname", "Flow~", "-srcfolder", stage, "-ov", "-format", "UDZO", dmg])
    made.append(dmg)
    return made


# ----------------------------------------------------------------------------- Linux

def desktop_entry(exec_line: str, icon: str) -> str:
    return textwrap.dedent("""\
        [Desktop Entry]
        Type=Application
        Version=1.0
        Name=Flow~
        GenericName=Media Player
        Comment=%(summary)s
        Exec=%(exec)s %%F
        Icon=%(icon)s
        Terminal=false
        Categories=AudioVideo;Audio;Video;Player;
        MimeType=video/mp4;video/x-matroska;video/webm;video/quicktime;video/x-msvideo;video/mpeg;audio/mpeg;audio/flac;audio/ogg;audio/x-wav;audio/mp4;audio/x-m4a;
        StartupWMClass=%(wm)s
        StartupNotify=true
        """) % {"summary": SUMMARY, "exec": exec_line, "icon": icon, "wm": DESKTOP_ID}


def _install_icons(root: Path, icons: dict[str, Path]) -> None:
    for n in PNG_SIZES:
        d = root / "hicolor" / ("%dx%d" % (n, n)) / "apps"
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(icons["png%d" % n], d / (DESKTOP_ID + ".png"))


def ensure_appimagetool() -> str | None:
    """appimagetool from PATH, or download it once into build/tools."""
    found = shutil.which("appimagetool")
    if found:
        return found
    tool = BUILD / "tools" / "appimagetool"
    if tool.is_file():
        return str(tool)
    url = "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-%s.AppImage" % platform.machine()
    say("  downloading appimagetool: %s" % url)
    try:
        tool.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, tool)
        tool.chmod(0o755)
        return str(tool)
    except Exception as e:                                       # noqa: BLE001
        say("  ! could not download appimagetool (%s)" % e)
        tool.unlink(missing_ok=True)
        return None


def build_linux(app_dir: Path | None, onefile: Path | None, icons: dict[str, Path], version: str, targets: set[str]) -> list[Path]:
    made: list[Path] = []
    step("Linux packages")
    arch = arch_tag()
    if onefile is not None:
        dst = DIST / ("Flow-%s-linux-%s-single-binary" % (version, arch))
        shutil.copy2(onefile, dst)
        dst.chmod(0o755)
        made.append(dst)
    if app_dir is None:
        return made

    # --- generic tarball with a no-root installer -------------------------------------------------
    if "tar" in targets:
        tdir = STAGE / "tar" / ("Flow-%s-linux-%s" % (version, arch))
        shutil.rmtree(tdir.parent, ignore_errors=True)
        tdir.mkdir(parents=True)
        shutil.copytree(app_dir, tdir / "Flow", symlinks=True)
        for name in ("LICENSE",):
            if (ROOT / name).is_file():
                shutil.copy2(ROOT / name, tdir / name)
        _install_icons(tdir / "share" / "icons", icons)
        (tdir / "share" / "applications").mkdir(parents=True)
        (tdir / "share" / "applications" / (DESKTOP_ID + ".desktop")).write_text(
            desktop_entry("@PREFIX@/Flow/Flow", DESKTOP_ID), encoding="utf-8")
        install = textwrap.dedent("""\
            #!/bin/sh
            # Installs Flow~ for the current user (no root needed). Use  sudo ./install.sh --system  for all users.
            set -e
            HERE="$(cd "$(dirname "$0")" && pwd)"
            if [ "$1" = "--system" ]; then
                APPS=/opt; SHARE=/usr/local/share; BIN=/usr/local/bin
            else
                APPS="${XDG_DATA_HOME:-$HOME/.local/share}"; SHARE="${XDG_DATA_HOME:-$HOME/.local/share}"; BIN="$HOME/.local/bin"
            fi
            DEST="$APPS/flow-media-player"
            rm -rf "$DEST"; mkdir -p "$DEST" "$SHARE/applications" "$SHARE/icons" "$BIN"
            cp -a "$HERE/Flow/." "$DEST/"
            cp -a "$HERE/share/icons/." "$SHARE/icons/"
            sed "s|@PREFIX@/Flow/Flow|$DEST/Flow|" "$HERE/share/applications/%(id)s.desktop" > "$SHARE/applications/%(id)s.desktop"
            ln -sf "$DEST/Flow" "$BIN/flow-media-player"
            command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f "$SHARE/icons/hicolor" 2>/dev/null || true
            command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q "$SHARE/applications" 2>/dev/null || true
            echo "Flow~ installed. Find it in your app menu, or run: flow-media-player"
            """) % {"id": DESKTOP_ID}
        uninstall = textwrap.dedent("""\
            #!/bin/sh
            for SHARE in "${XDG_DATA_HOME:-$HOME/.local/share}" /usr/local/share; do
                rm -f "$SHARE/applications/%(id)s.desktop"; rm -f "$SHARE"/icons/hicolor/*/apps/%(id)s.png
            done
            rm -rf "${XDG_DATA_HOME:-$HOME/.local/share}/flow-media-player" /opt/flow-media-player 2>/dev/null || true
            rm -f "$HOME/.local/bin/flow-media-player" /usr/local/bin/flow-media-player 2>/dev/null || true
            echo "Flow~ removed."
            """) % {"id": DESKTOP_ID}
        for name, body in (("install.sh", install), ("uninstall.sh", uninstall)):
            f = tdir / name
            f.write_text(body, encoding="utf-8")
            f.chmod(f.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        tgz = DIST / ("Flow-%s-linux-%s.tar.gz" % (version, arch))
        with tarfile.open(tgz, "w:gz") as t:
            t.add(tdir, arcname=tdir.name)
        made.append(tgz)

    if "deb" in targets and shutil.which("dpkg-deb"):
        pkg = STAGE / "deb"
        shutil.rmtree(pkg, ignore_errors=True)
        opt = pkg / "opt" / DESKTOP_ID
        opt.parent.mkdir(parents=True)
        shutil.copytree(app_dir, opt, symlinks=True)
        (pkg / "usr" / "bin").mkdir(parents=True)
        (pkg / "usr" / "bin" / DESKTOP_ID).symlink_to("/opt/%s/Flow" % DESKTOP_ID)
        _install_icons(pkg / "usr" / "share" / "icons", icons)
        apps = pkg / "usr" / "share" / "applications"
        apps.mkdir(parents=True)
        (apps / (DESKTOP_ID + ".desktop")).write_text(desktop_entry("/opt/%s/Flow" % DESKTOP_ID, DESKTOP_ID), encoding="utf-8")
        size_kb = sum(f.stat().st_size for f in pkg.rglob("*") if f.is_file()) // 1024
        ctl = pkg / "DEBIAN"
        ctl.mkdir()
        (ctl / "control").write_text(textwrap.dedent("""\
            Package: %(id)s
            Version: %(ver)s
            Section: video
            Priority: optional
            Architecture: %(arch)s
            Installed-Size: %(size)d
            Maintainer: Flow <noreply@example.com>
            Depends: libc6, libgl1, libegl1, libxkbcommon-x11-0, libxcb-cursor0
            Description: %(sum)s
             Flow~ plays video and music with a minimal black-and-white interface
             or the animated glow "Flow" interface.
            """) % {"id": DESKTOP_ID, "ver": version, "arch": deb_arch(), "size": size_kb, "sum": SUMMARY}, encoding="utf-8")
        post = textwrap.dedent("""\
            #!/bin/sh
            set -e
            command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor || true
            command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database -q /usr/share/applications || true
            exit 0
            """)
        for n in ("postinst", "postrm"):
            f = ctl / n
            f.write_text(post, encoding="utf-8")
            f.chmod(0o755)
        deb = DIST / ("%s_%s_%s.deb" % (DESKTOP_ID, version, deb_arch()))
        run(["dpkg-deb", "--build", "--root-owner-group", pkg, deb])
        made.append(deb)

    if "appimage" in targets:
        tool = ensure_appimagetool()
        if tool:
            appdir = STAGE / "Flow.AppDir"
            shutil.rmtree(appdir, ignore_errors=True)
            shutil.copytree(app_dir, appdir / "usr" / "bin", symlinks=True)
            shutil.copy2(icons["png256"], appdir / (DESKTOP_ID + ".png"))
            shutil.copy2(icons["png256"], appdir / ".DirIcon")
            (appdir / (DESKTOP_ID + ".desktop")).write_text(desktop_entry("Flow", DESKTOP_ID), encoding="utf-8")
            apprun = appdir / "AppRun"
            apprun.write_text('#!/bin/sh\nHERE="$(dirname "$(readlink -f "$0")")"\nexec "$HERE/usr/bin/Flow" "$@"\n', encoding="utf-8")
            apprun.chmod(0o755)
            img = DIST / ("Flow-%s-%s.AppImage" % (version, platform.machine()))
            env = dict(os.environ, ARCH=platform.machine(), APPIMAGE_EXTRACT_AND_RUN="1")   # no FUSE needed
            run([tool, appdir, img], env=env)
            made.append(img)
        else:
            say("  ! no AppImage: appimagetool is missing and could not be downloaded.")
    return made


# ----------------------------------------------------------------------------- main

# (key, label, what it builds) per operating system
MENUS = {
    "win": [("installer", "Installer (Flow-Setup.exe)", {"installer"}),
            ("onefile", "One single Flow.exe (no install, slower first start)", {"onefile"}),
            ("portable", "Portable folder (.zip)", {"portable"}),
            ("all", "Everything above", {"installer", "onefile", "portable"})],
    "linux": [("appimage", "AppImage (one file, runs on most distros)", {"appimage"}),
              ("deb", ".deb package (Debian / Ubuntu)", {"deb"}),
              ("tar", ".tar.gz with install.sh", {"tar"}),
              ("binary", "One single binary (no packaging)", {"binary"}),
              ("all", "Everything above", {"appimage", "deb", "tar", "binary"})],
    "mac": [("dmg", ".dmg (drag to Applications)", {"dmg"}),
            ("app", "Flow.app in a .zip", {"app"}),
            ("all", "Both", {"dmg", "app"})],
}


def choose_targets(wanted: str | None) -> set[str]:
    key = "win" if IS_WIN else "mac" if IS_MAC else "linux"
    menu = MENUS[key]
    if wanted:
        for k, _label, tg in menu:
            if k == wanted.lower():
                return set(tg)
        sys.exit("Unknown --target %r for this OS. Choose one of: %s" % (wanted, ", ".join(k for k, _, _ in menu)))
    if not sys.stdin.isatty():
        return set(menu[0][2])                     # no keyboard attached (CI): the first option
    say("What do you want to build?  (%s)" % {"win": "Windows", "mac": "macOS", "linux": "Linux"}[key])
    for n, (_k, label, _t) in enumerate(menu, 1):
        say("  %d) %s" % (n, label))
    while True:
        ans = input("Number [1]: ").strip() or "1"
        if ans.isdigit() and 1 <= int(ans) <= len(menu):
            return set(menu[int(ans) - 1][2])
        say("  please type a number from 1 to %d" % len(menu))


def main() -> int:
    ap = argparse.ArgumentParser(description="Build Flow~ for this operating system (asks what to make).")
    ap.add_argument("--target", default=None, help="skip the question: installer|onefile|portable|appimage|deb|tar|binary|dmg|app|all")
    ap.add_argument("--clean", action="store_true", help="delete build/ and dist/ first")
    ap.add_argument("--icons-only", action="store_true", help="only regenerate build/icons")
    ap.add_argument("--no-install", action="store_true", help="do not pip-install missing build packages")
    ap.add_argument("--version", default=None, help="override the version (default: APP_VERSION in flow/constants.py)")
    args = ap.parse_args()

    version = args.version or read_version()
    say("Flow~ %s - building on %s (%s)" % (version, platform.system(), arch_tag()))
    targets = set() if args.icons_only else choose_targets(args.target)
    ensure_python_packages(not args.no_install)

    if args.clean:
        shutil.rmtree(BUILD, ignore_errors=True)
        shutil.rmtree(DIST, ignore_errors=True)
    BUILD.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)

    icons = make_icons()
    if args.icons_only:
        return 0
    compile_shaders()

    single = {"onefile", "binary"} & targets
    folder = targets - {"onefile", "binary"}
    app = run_pyinstaller(icons, version, onefile=False) if folder else None
    one = run_pyinstaller(icons, version, onefile=True) if single else None
    if IS_WIN:
        made = build_windows(app, one, icons, version, targets)
    elif IS_MAC:
        made = build_macos(app, version, targets)
    else:
        made = build_linux(app, one, icons, version, targets)

    step("Done")
    for m in made:
        say("  %s  (%.1f MB)" % (m, m.stat().st_size / 1e6))
    if not made:
        say("  nothing was produced - see the messages above")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nCancelled.")
    except subprocess.CalledProcessError as e:
        sys.exit("\nBuild step failed (exit %s): %s" % (e.returncode, " ".join(map(str, e.cmd))))
