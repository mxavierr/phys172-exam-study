"""Build the static PHYS 172 Final and its self-hosted browser Python runtime."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

APP = Path(__file__).resolve().parent
RUNTIME_FILES = (
    "pyodide.mjs", "pyodide.asm.js", "pyodide.asm.wasm", "pyodide-lock.json", "python_stdlib.zip",
)
PACKAGES = ("sqlite3", "sympy")


def stage_runtime(output):
    installed = APP / "node_modules" / "pyodide"
    if not installed.is_dir():
        raise SystemExit("Run npm ci --prefix apps/phys172-final before building.")
    lock = json.loads((installed / "pyodide-lock.json").read_text())
    version = json.loads((installed / "package.json").read_text())["version"]
    runtime = output / "runtime"
    runtime.mkdir(exist_ok=True)
    for name in RUNTIME_FILES:
        shutil.copyfile(installed / name, runtime / name)

    packages = {}

    def include(name):
        if name not in packages:
            entry = packages[name] = lock["packages"][name]
            for dependency in entry["depends"]:
                include(dependency)

    for name in PACKAGES:
        include(name)
    cache = APP / "node_modules" / ".cache" / "pyodide" / version
    cache.mkdir(parents=True, exist_ok=True)

    def stage(entry):
        name = entry["file_name"]
        expected = entry["sha256"]
        cached = cache / name
        data = cached.read_bytes() if cached.exists() else b""
        if sha256(data).hexdigest() != expected:
            with urlopen(f"https://cdn.jsdelivr.net/pyodide/v{version}/full/{name}", timeout=60) as response:
                data = response.read()
            if sha256(data).hexdigest() != expected:
                raise ValueError(f"Hash mismatch for {name}")
            cached.write_bytes(data)
        (runtime / name).write_bytes(data)

    with ThreadPoolExecutor() as pool:
        list(pool.map(stage, packages.values()))

    archive = BytesIO()
    sources = APP / "python"
    with ZipFile(archive, "w") as bundle:
        for path in sorted(sources.rglob("*")):
            if path.suffix in (".py", ".toml"):
                entry = ZipInfo(path.relative_to(sources).as_posix())
                bundle.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
    data = archive.getvalue()
    name = f"engine-{sha256(data).hexdigest()[:16]}.zip"
    (runtime / name).write_bytes(data)
    (output / "engine.json").write_text(json.dumps({"archive": name}) + "\n")


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    subprocess.run(
        ["npm", "run", "build", "--", "--outDir", str(out), "--emptyOutDir", "--logLevel", "warn"],
        cwd=APP, check=True,
    )
    stage_runtime(out)
    shutil.copyfile(APP / "NOTICE.txt", out / "NOTICE.txt")
    licenses = out / "licenses"
    licenses.mkdir()
    for name in ("react", "react-dom", "katex", "@fontsource/host-grotesk",
                 "@fontsource/ibm-plex-mono", "@fontsource/stix-two-text"):
        folder = APP / "node_modules" / name
        for notice in sorted(folder.glob("LICENSE*")):
            shutil.copyfile(notice, licenses / f"{folder.name}-{notice.name}")
    # The Final uses local scripts, fonts and a dedicated Web Worker.
    csp = (
        "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; "
        "style-src 'self' 'unsafe-inline'; font-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'"
    )
    index = out / "index.html"
    index.write_text(index.read_text().replace(
        "<!-- BOILERCRAM_HEAD -->", f'<meta http-equiv="Content-Security-Policy" content="{csp}">',
    ))
    print("built PHYS 172 Final Exam (React, Python worker and local runtime)")
