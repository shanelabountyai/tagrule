"""CSV reading and writing shared by build and audit. UTF-8, RFC 4180 quoting on input (D-042, D-043)."""

from __future__ import annotations

import csv
import io
import os
import stat
import tempfile
from collections.abc import Iterable, Sequence
from pathlib import Path


class InputError(ValueError):
    """An input file breaks its contract (PRD 3.2, 3.4). The CLI exits 2 with this message."""


def read_csv(path: Path, header: Sequence[str]) -> list[tuple[int, list[str]]]:
    """Return (line number, fields) for every data row; the header must equal `header` exactly."""
    try:
        text = path.read_bytes().decode("utf-8")
        text = text.removeprefix("\ufeff")  # D-050: a UTF-8 byte-order mark is accepted and dropped
    except OSError as exc:
        raise InputError(f"{path}: cannot read ({exc.strerror})") from None
    except UnicodeDecodeError:
        raise InputError(f"{path}: not valid UTF-8") from None
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    rows: list[tuple[int, list[str]]] = []
    try:
        first = next(reader, None)
        if first != list(header):
            raise InputError(f"{path}: header must be exactly {','.join(header)}")
        for fields in reader:
            if fields == []:
                continue
            if len(fields) != len(header):
                raise InputError(
                    f"{path}: line {reader.line_num}: expected {len(header)} fields, got {len(fields)}"
                )
            rows.append((reader.line_num, fields))
    except csv.Error as exc:
        raise InputError(f"{path}: line {reader.line_num}: {exc}") from None
    return rows


# A spreadsheet reads a cell starting with one of these as a formula (D-070).
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(cell: str) -> str:
    """Prefix `'` to a cell a spreadsheet would run as a formula (D-070); every other cell is unchanged."""
    return "'" + cell if cell.startswith(FORMULA_PREFIXES) else cell


def csv_bytes(header: Sequence[str], rows: Iterable[Sequence[str]]) -> bytes:
    """UTF-8, no BOM, '\\n' line endings, minimal quoting, formula cells neutralised (D-042, D-070)."""
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow([safe_cell(c) for c in header])
    writer.writerows([safe_cell(c) for c in row] for row in rows)
    return buf.getvalue().encode("utf-8")


def write_bytes_atomic(path: Path, data: bytes) -> None:
    """Write to a temporary file beside `path`, then rename it over `path` (D-074).

    A failed write leaves `path` as it was and no temporary file behind. A `path` that exists and is
    not a regular file (a directory, a device such as /dev/null) is refused, never replaced.
    """
    try:
        mode = path.stat().st_mode
    except FileNotFoundError:
        mode = None
    if mode is not None and not stat.S_ISREG(mode):
        raise IsADirectoryError(21, "not a regular file", str(path))
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(tmp, 0o666 & ~umask)  # mkstemp makes 0600; give the file the usual mode
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def write_csv(path: Path, header: Sequence[str], rows: Iterable[Sequence[str]]) -> None:
    write_bytes_atomic(path, csv_bytes(header, rows))


def same_file(a: Path, b: Path) -> bool:
    """True if `a` and `b` name the same file: same resolved path, or same device and inode (D-072)."""
    try:
        if a.resolve() == b.resolve():
            return True
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False
