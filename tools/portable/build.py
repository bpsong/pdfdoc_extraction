"""Build a Windows x64 DocFlow executable from the repository virtual environment."""

from __future__ import annotations

import hashlib
from importlib import metadata
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[2]


def runtime_packages() -> dict[str, metadata.Distribution]:
    """Select the pinned runtime closure, including platform extras, without dev tools."""
    pending = [Requirement(line) for line in (ROOT / "requirements.txt").read_text().splitlines()
               if line.strip() and not line.startswith("#")]
    seen: set[tuple[str, frozenset[str]]] = set()
    result: dict[str, metadata.Distribution] = {}
    while pending:
        req = pending.pop()
        name = canonicalize_name(req.name)
        dist = metadata.distribution(name)
        if not req.specifier.contains(dist.version, prereleases=True):
            raise RuntimeError(f"Installed {name} {dist.version} does not satisfy {req}")
        tag = name, frozenset(req.extras)
        if tag in seen:
            continue
        seen.add(tag)
        result[name] = dist
        for item in dist.requires or ():
            dep = Requirement(item)
            if not dep.marker or any(dep.marker.evaluate({"extra": e}) for e in req.extras | {""}):
                pending.append(dep)
    return result


def add_runtime(archive: ZipFile) -> None:
    """Include CPython, standard libraries, native DLLs and installed runtime files."""
    base = Path(sys.base_prefix)
    for item in [base / "python.exe", base / "LICENSE.txt", *base.glob("python3*.dll"),
                 *base.glob("vcruntime*.dll")]:
        archive.write(item, item.name)
    for item in (base / "DLLs").iterdir():
        if item.suffix in {".dll", ".pyd"} and not item.name.startswith(("_test", "_tk", "tk86", "tcl86")):
            archive.write(item, "DLLs/" + item.name)
    for item in (base / "Lib").rglob("*.py"):
        parts = item.relative_to(base / "Lib").parts
        if parts[0] not in {"site-packages", "test", "idlelib", "tkinter", "ensurepip"}:
            archive.write(item, item.relative_to(base))
    archive.writestr("python313._pth", "app\n.\nDLLs\nLib\nLib/site-packages\nimport site\n")
    site = (Path(sys.prefix) / "Lib/site-packages").resolve()
    included: set[Path] = set()
    for dist in runtime_packages().values():
        for file in dist.files or ():
            if ".." in file.parts or "__pycache__" in file.parts or file.suffix == ".pyc":
                continue
            path = Path(str(dist.locate_file(file))).resolve()
            if path in included or not path.is_relative_to(site) or not path.is_file():
                continue
            included.add(path)
            archive.write(path, Path("Lib/site-packages") / path.relative_to(site))


def build() -> Path:
    """Embed only tracked application files and the explicitly named bootstrap."""
    if sys.version_info[:2] != (3, 13) or sys.platform != "win32" or sys.maxsize < 2**32:
        raise RuntimeError("Use the Windows x64 Python 3.13 project virtual environment.")
    work = ROOT / "build/portable"
    work.mkdir(parents=True, exist_ok=True)
    payload = work / "runtime.zip"
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "main.py", "modules", "standard_step",
         "web", "tools/config_check", "tools/processing_worker.py"], cwd=ROOT,
    ).decode().strip("\0").split("\0")
    with ZipFile(payload, "w", ZIP_DEFLATED, compresslevel=2) as archive:
        add_runtime(archive)
        for name in tracked:
            if name.startswith(("web/static/", "web/templates/")) or name.endswith((".py", ".sql")):
                archive.write(ROOT / name, "app/" + name)
        for filename in ("launch.py", "cloud_key.py"):
            archive.write(ROOT / "tools/portable" / filename, "app/tools/portable/" + filename)
    with payload.open("rb") as stream:
        version = hashlib.file_digest(stream, "sha256").hexdigest()[:16]
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    target = ROOT / "dist/DocFlow.exe"
    target.parent.mkdir(exist_ok=True)
    subprocess.run([
        str(compiler), "/nologo", "/target:exe", "/platform:x64", "/optimize+",
        "/reference:System.IO.Compression.dll", "/reference:System.IO.Compression.FileSystem.dll",
        f"/resource:{payload},runtime-{version}", f"/out:{target}",
        str(ROOT / "tools/portable/Launcher.cs"),
    ], check=True)
    return target


if __name__ == "__main__":
    print(build())
