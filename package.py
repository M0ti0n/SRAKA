"""Puts SRAKA together: the window, Python and CADCraft in one folder that needs no installation, and a ZIP of it.

    python package.py <SRAKA.exe> <folder for the result>      (Python 3.13, on Windows or Linux)

Everything from elsewhere has an exact version and is checked against its SHA-256.
"""
import compileall
import hashlib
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


def main(exe, out):
    if sys.version_info[:2] != (3, 13):
        raise SystemExit("This needs Python 3.13, the same as goes into the package")
    cache, top = HERE / "cache", out / "SRAKA"
    shutil.rmtree(top, ignore_errors=True)
    program = top / "program"
    program.mkdir(parents=True)

    with tarfile.open(fetch(PYTHON, cache)) as t:
        t.extractall(program, filter="data")
    for n in NOT_NEEDED:
        p = program / "python" / n
        shutil.rmtree(p) if p.is_dir() else p.unlink(missing_ok=True)
    site = program / "python" / "Lib" / "site-packages"
    subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--target", str(site), "--platform", "win_amd64", "--python-version", "3.13",
                    "--only-binary=:all:", "--no-compile", "--require-hashes", "--no-deps", "-r", str(HERE / "engine" / "requirements.txt")], check=True)
    for p in (site / "bin", site / "Scripts", site / "share"):
        shutil.rmtree(p, ignore_errors=True)

    (program / "cadcraft").mkdir()
    with zipfile.ZipFile(fetch(CADCRAFT, cache)) as z:
        for n in z.namelist():
            name = n.rsplit("/", 1)[1]
            if name == "cadcraft-cli.exe" or name.startswith(("LICENSE", "NOTICE", "ATTRIBUTION", "OFL")):
                (program / "cadcraft" / name).write_bytes(z.read(n))

    shutil.copyfile(HERE / "engine" / "convert.py", program / "convert.py")
    shutil.copyfile(HERE / "window" / "fonts" / "OFL.txt", program / "Barlow font license.txt")
    shutil.copyfile(exe, top / "SRAKA.exe")
    (top / "PREBERI ME.txt").write_text((HERE / "PREBERI ME.txt").read_text("utf-8"), "utf-8-sig", newline="\r\n")
    # Compiled in advance, and valid whatever time a ZIP program gives the files: otherwise every drawing would wait a few seconds longer.
    if not compileall.compile_dir(program / "python" / "Lib", quiet=2, workers=0, invalidation_mode=compileall.py_compile.PycInvalidationMode.UNCHECKED_HASH,
                                  stripdir=str(program)):
        print("some files of Python were not compiled (its own examples of bad code)")

    zipped = out / "SRAKA.zip"
    with zipfile.ZipFile(zipped, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(top.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(out))
    sha = hashlib.sha256(zipped.read_bytes()).hexdigest()
    (out / "SRAKA.zip.sha256").write_text(f"{sha}  SRAKA.zip\n")
    print(f"{zipped}: {zipped.stat().st_size / 1e6:.1f} MB, SHA-256 {sha}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
