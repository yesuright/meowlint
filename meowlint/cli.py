"""Command line interface."""
from __future__ import annotations

import argparse
import codecs
import os
from pathlib import Path
import stat
import sys
import tempfile

from . import __version__, transform


def _read(path: Path) -> tuple[str, bool]:
    if path.is_symlink():
        raise OSError("symbolic links are not supported")
    if not path.is_file():
        raise OSError("not a regular file")
    data = path.read_bytes()
    bom = data.startswith(codecs.BOM_UTF8)
    return data.decode("utf-8-sig"), bom


def _replace(path: Path, text: str, bom: bool) -> None:
    data = (codecs.BOM_UTF8 if bom else b"") + text.encode("utf-8")
    mode = stat.S_IMODE(path.stat().st_mode)
    fd, temp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(temp, mode)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="meowlint",
        description="Add 喵 before commas and 喵～ at sentence ends without touching code or links.",
    )
    parser.add_argument("files", nargs="*", type=Path, default=[Path("README.md")],
                        help="UTF-8 Markdown file(s), default README.md")
    parser.add_argument("--fix", action="store_true", help="insert missing suffixes in place")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)
    result = 0
    for path in dict.fromkeys(args.files):
        try:
            original, bom = _read(path)
            fixed, findings = transform(original)
            if findings and args.fix:
                _replace(path, fixed, bom)
                print(f"{path}: fixed {len(findings)} suffix edit(s) 喵～")
            elif findings:
                result = max(result, 1)
                for finding in findings:
                    print(f"{path}:{finding.line}:{finding.column}: MEOW001 missing or noncanonical meow suffix")
            else:
                print(f"{path}: purrfect 喵～")
        except (OSError, UnicodeError) as e:
            print(f"{path}: {e}", file=sys.stderr)
            result = 2
    return result


if __name__ == "__main__":
    raise SystemExit(main())
