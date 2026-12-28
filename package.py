"""Puts SRAKA together: the window, Python and CADCraft.

    python package.py windows <SRAKA.exe> <folder for the result>      SRAKA.zip, a folder that needs no installation
    python package.py linux <folder for the result>                    sraka_<version>_amd64.deb, for Ubuntu (needs dpkg-deb)

Both need Python 3.13; the first runs on Windows and on Linux.

Everything from elsewhere has an exact version and is checked against its SHA-256.
"""
import compileall
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PYTHON = ("https://github.com/astral-sh/python-build-standalone/releases/download/20260718/cpython-3.13.14%2B20260718-x86_64-pc-windows-msvc-install_only_stripped.tar.gz",
          "91ea0cd883295458fa766eae36241df3ecc21f7029814189707d54b450e55c69")
CADCRAFT = ("https://github.com/storytold/cadcraft/releases/download/v0.22.1/cadcraft-0.22.1-windows-x64-portable.zip",
            "feb51315b88eb119a99de760734ce3dc9a10c611a5fbf7670eaeefaf6fa28bdf")
PYTHON_LINUX = ("https://github.com/astral-sh/python-build-standalone/releases/download/20260718/cpython-3.13.14%2B20260718-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz",
                "571a710c62520b26dbadbd16e8850e24565c01dea94440223bc16caa21614021")
CADCRAFT_LINUX = ("https://github.com/storytold/cadcraft/releases/download/v0.22.1/cadcraft-0.22.1-linux-x86_64.tar.gz",
                  "591a1f8041c3142cabd25849e2771823ba9490b6f6a485b18eb8595e5c36cd2b")
VERSION = re.search("<Version>(.+?)</Version>", (HERE / "window" / "Sraka.csproj").read_text("utf-8"))[1]
NOT_NEEDED = ("tcl", "include", "libs", "Scripts", "Lib/test", "Lib/idlelib", "Lib/tkinter", "Lib/turtledemo", "Lib/ensurepip", "Lib/venv", "Lib/site-packages",
              "DLLs/_tkinter.pyd", "DLLs/tcl86t.dll", "DLLs/tk86t.dll")


def fetch(what, cache):
    url, sha = what
    f = cache / url.rsplit("/", 1)[1].replace("%2B", "+")
    if not f.exists():
        cache.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url) as r, open(f, "wb") as o:
            shutil.copyfileobj(r, o)
    if hashlib.sha256(f.read_bytes()).hexdigest() != sha:
        f.unlink()
        raise SystemExit(f"{f.name} is not the file that it should be")
    return f


def install(requirements, site, *platforms):
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--root-user-action=ignore", "--target", str(site), *(x for p in platforms for x in ("--platform", p)),
                    "--python-version", "3.13", "--only-binary=:all:", "--no-compile", "--require-hashes", "--no-deps", *(x for f in requirements for x in ("-r", str(HERE / f)))], check=True)
    for n in ("bin", "Scripts", "share"):
        shutil.rmtree(site / n, ignore_errors=True)


def compiled(lib, top):
    """Compiled in advance, and valid whatever time a ZIP program gives the files: otherwise every drawing would wait a few seconds longer."""
    compileall.compile_dir(lib, quiet=2, workers=0, invalidation_mode=compileall.py_compile.PycInvalidationMode.UNCHECKED_HASH, stripdir=str(top))


def windows(exe, out):
    top = out / "SRAKA"
    shutil.rmtree(top, ignore_errors=True)
    program = top / "program"
    program.mkdir(parents=True)

    with tarfile.open(fetch(PYTHON, HERE / "cache")) as t:
        t.extractall(program, filter="data")
    for n in NOT_NEEDED:
        p = program / "python" / n
        shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
    install(["engine/requirements.txt"], program / "python" / "Lib" / "site-packages", "win_amd64")

    (program / "cadcraft").mkdir()
    with zipfile.ZipFile(fetch(CADCRAFT, HERE / "cache")) as z:
        for n in z.namelist():
            name = n.rsplit("/", 1)[1]
            if name == "cadcraft-cli.exe" or name.startswith(("LICENSE", "NOTICE", "ATTRIBUTION", "OFL")):
                (program / "cadcraft" / name).write_bytes(z.read(n))

    shutil.copyfile(HERE / "engine" / "convert.py", program / "convert.py")
    shutil.copyfile(HERE / "window" / "fonts" / "OFL.txt", program / "Barlow font license.txt")
    shutil.copyfile(exe, top / "SRAKA.exe")
    (top / "LICENSE.txt").write_text((HERE / "LICENSE").read_text("utf-8"), "utf-8", newline="\r\n")
    (top / "README.txt").write_text((HERE / "README.txt").read_text("utf-8"), "utf-8-sig", newline="\r\n")
    compiled(program / "python" / "Lib", program)

    zipped = out / "SRAKA.zip"
    with zipfile.ZipFile(zipped, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(top.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(out))
    signed(zipped)


# What the window for Linux uses of Qt, which is much bigger
QT_FILES = ("__init__.py", "_config.py", "_git_pyside_version.py", "QtCore.abi3.so", "QtGui.abi3.so", "QtWidgets.abi3.so", "QtDBus.abi3.so", "libpyside6.*")
QT_LIBS = "Core Gui Widgets DBus Svg OpenGL XcbQpa WaylandClient WaylandEglClientHwIntegration WlShellIntegration".split()
QT_PLUGINS = ("platforms/libqxcb*", "platforms/libqwayland*", "platforms/libqoffscreen*", "platformthemes/*", "platforminputcontexts/libcompose*", "platforminputcontexts/libibus*", "xcbglintegrations/*",
              "wayland-shell-integration/*", "wayland-decoration-client/*", "wayland-graphics-integration-client/*")
# What it needs of the system; all of it is on every Ubuntu with a desktop, only libxcb-cursor0 often is not
NEEDS = ("libc6 (>= 2.35), libegl1, libgl1, libopengl0, libglib2.0-0t64 | libglib2.0-0, libfontconfig1, libfreetype6, libdbus-1-3, libx11-6, libx11-xcb1, libxkbcommon0, libxkbcommon-x11-0, "
         "libxcb1, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render0, libxcb-render-util0, libxcb-shape0, libxcb-shm0, libxcb-sync1, libxcb-xfixes0, "
         "libxcb-xkb1, libwayland-client0, libwayland-cursor0, libwayland-egl1")


def linux(out):
    top = out / "deb"
    shutil.rmtree(top, ignore_errors=True)
    opt = top / "opt" / "sraka"
    opt.mkdir(parents=True)

    with tarfile.open(fetch(PYTHON_LINUX, HERE / "cache")) as t:
        t.extractall(opt, filter="data")
    lib = opt / "python" / "lib"
    for p in [opt / "python" / "include", opt / "python" / "share", *(lib / "python3.13" / n for n in "test idlelib tkinter turtledemo ensurepip venv site-packages config-3.13-x86_64-linux-gnu".split()),
              *lib.glob("tcl*"), *lib.glob("tk*"), *lib.glob("itcl*"), *lib.glob("thread*"), *lib.glob("libtcl*"), *lib.glob("libtk*"), lib / "pkgconfig", *lib.glob("python3.13/lib-dynload/_tkinter*"),
              *(p for p in (opt / "python" / "bin").iterdir() if p.name not in ("python3.13", "python3"))]:
        shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink(missing_ok=True)
    site = lib / "python3.13" / "site-packages"
    install(["engine/requirements.txt", "linux/requirements.txt"], site, *(f"manylinux_2_{n}_x86_64" for n in (34, 28, 27, 17)), "manylinux2014_x86_64")

    qt = site / "PySide6"
    keep = {p for n in QT_FILES for p in qt.glob(n)} | {p for n in QT_LIBS for p in qt.glob(f"Qt/lib/libQt6{n}.so*")} | set(qt.glob("Qt/lib/libicu*")) | {p for n in QT_PLUGINS for p in qt.glob("Qt/plugins/" + n)}
    for p in sorted(qt.rglob("*"), reverse=True):
        if p.is_dir() and not p.is_symlink():
            if not any(p.iterdir()):
                p.rmdir()
        elif p not in keep and "LICENSE" not in p.name:
            p.unlink()

    (opt / "cadcraft").mkdir()
    with tarfile.open(fetch(CADCRAFT_LINUX, HERE / "cache")) as t:
        for m in t.getmembers():
            name = m.name.rsplit("/", 1)[-1]
            if m.isfile() and (m.name.endswith("/bin/cadcraft-cli") or "/share/doc/" in m.name and name.startswith(("LICENSE", "NOTICE", "ATTRIBUTION", "OFL"))):
                (opt / "cadcraft" / name).write_bytes(t.extractfile(m).read())
    (opt / "cadcraft" / "cadcraft-cli").chmod(0o755)

    for a, b in (("engine/convert.py", "convert.py"), ("linux/window.py", "window.py"), ("linux/sraka.png", "sraka.png"), ("linux/check.png", "check.png")):
        shutil.copyfile(HERE / a, opt / b)
    shutil.copytree(HERE / "window" / "fonts", opt / "fonts")
    compiled(lib / "python3.13", opt / "python")

    share = top / "usr" / "share"
    for a, b in (("linux/sraka", top / "usr/bin/sraka"), ("linux/sraka.desktop", share / "applications/sraka.desktop"), ("window/sraka.svg", share / "icons/hicolor/scalable/apps/sraka.svg"),
                 ("linux/sraka.png", share / "icons/hicolor/256x256/apps/sraka.png"), ("linux/copyright", share / "doc/sraka/copyright"), ("LICENSE", share / "doc/sraka/LICENSE")):
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(HERE / a, b)
    (share / "doc/sraka/changelog.gz").write_bytes(gzip.compress((HERE / "CHANGES.md").read_bytes(), 9, mtime=0))
    (top / "usr/bin/sraka").chmod(0o755)
    for p in top.rglob("*"):
        if not p.is_symlink():
            p.chmod(0o755 if p.is_dir() or os.access(p, os.X_OK) and p.stat().st_mode & 0o100 else 0o644)
    size = sum(p.stat().st_size for p in top.rglob("*") if p.is_file() and not p.is_symlink()) // 1024
    (top / "DEBIAN").mkdir()
    (top / "DEBIAN" / "control").write_text(f"""Package: sraka
Version: {VERSION}
Architecture: amd64
Maintainer: SRAKA <noreply@github.com>
Installed-Size: {size}
Depends: {NEEDS}
Section: graphics
Priority: optional
Homepage: https://github.com/M0ti0n/SRAKA
Description: DWG to plain DXF
 Turns DWG drawings, also those of Autodesk Inventor, into plain DXF with only
 lines, arcs, circles, texts and hatches. With a window, and as a command for
 servers. Python, Qt and CADCraft are inside.
""")
    deb = out / f"sraka_{VERSION}_amd64.deb"
    subprocess.run(["dpkg-deb", "--root-owner-group", "-Zxz", "--build", str(top), str(deb)], check=True, stdout=subprocess.DEVNULL)
    signed(deb)


def signed(f):
    sha = hashlib.sha256(f.read_bytes()).hexdigest()
    f.with_name(f.name + ".sha256").write_text(f"{sha}  {f.name}\n")
    print(f"{f}: {f.stat().st_size / 1e6:.1f} MB, SHA-256 {sha}")


if __name__ == "__main__":
    if sys.version_info[:2] != (3, 13):
        raise SystemExit("This needs Python 3.13, the same as goes into the package")
    if sys.argv[1] == "windows":
        windows(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        linux(Path(sys.argv[2]))
