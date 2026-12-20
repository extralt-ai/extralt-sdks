"""Builds the distributions and checks them the way users install them.

- the metadata and README render on PyPI (twine check);
- the sdist is a pax archive, as PyPI will require of new uploads;
- the wheel holds only the package, including its py.typed marker;
- scripts/smoke.py passes from the installed wheel without the dev dependencies, at the declared
  dependency floors on the oldest supported Python and at the latest releases on the newest.

Run `uv run scripts/check_package.py`.
"""

from __future__ import annotations

import gzip
import re
import subprocess
import tempfile
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLDEST_PYTHON = "3.11"
NEWEST_PYTHON = "3.15"


def floors() -> list[str]:
    """`httpx>=0.27,<1` becomes `httpx==0.27`."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    return [re.sub(r">=([^,]+).*", r"==\1", requirement) for requirement in project["dependencies"]]


def tar_magics(archive: str) -> set[bytes]:
    """The magic of each header in a .tar.gz: `ustar\\x0000` from POSIX (ustar and pax) writers,
    `ustar  \\x00` from GNU ones."""
    data = gzip.decompress(Path(archive).read_bytes())
    magics: set[bytes] = set()
    offset = 0
    while (header := data[offset : offset + 512]).strip(b"\0"):  # zero blocks end the archive
        magics.add(header[257:265])
        size = int(header[124:136].strip(b"\0 ") or b"0", 8)
        offset += 512 + -(-size // 512) * 512  # the header, then its data in whole blocks
    return magics


def run(*command: str) -> None:
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> None:
    with tempfile.TemporaryDirectory() as out:
        run("uv", "build", "--quiet", "--out-dir", out)
        dists = sorted(str(path) for path in Path(out).glob("extralt-*"))
        run("uvx", "twine@7.0.0", "check", "--strict", *dists)

        sdist = next(dist for dist in dists if dist.endswith(".tar.gz"))
        magics = tar_magics(sdist)
        assert magics == {b"ustar\x0000"}, f"the sdist must use pax headers, not {magics}"

        wheel = next(dist for dist in dists if dist.endswith(".whl"))
        names = zipfile.ZipFile(wheel).namelist()
        assert "extralt/py.typed" in names, "the wheel must ship py.typed"
        stray = [name for name in names if not name.startswith(("extralt/", "extralt-"))]
        assert not stray, f"unexpected files in the wheel: {stray}"

        for python, pins in ((OLDEST_PYTHON, floors()), (NEWEST_PYTHON, [])):
            extras = [argument for pin in pins for argument in ("--with", pin)]
            run(
                "uv", "run", "--isolated", "--no-project", "--python", python,
                "--with", wheel, *extras,
                "python", "-I", str(ROOT / "scripts" / "smoke.py"),
            )  # fmt: skip


if __name__ == "__main__":
    main()
