"""CSV reading and writing shared by build and audit. UTF-8, RFC 4180 quoting on input (D-042, D-043)."""

from __future__ import annotations

import csv
import io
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


def csv_bytes(header: Sequence[str], rows: Iterable[Sequence[str]]) -> bytes:
    """UTF-8, no BOM, '\\n' line endings, minimal quoting: byte-identical for the same rows."""
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def write_csv(path: Path, header: Sequence[str], rows: Iterable[Sequence[str]]) -> None:
    path.write_bytes(csv_bytes(header, rows))
