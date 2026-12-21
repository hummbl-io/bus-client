"""Stdlib-only client for an append-only TSV coordination log.

The log is a tab-separated file with columns:
    timestamp<TAB>sender<TAB>recipient<TAB>type<TAB>message

`message` is the only field that may contain tabs/newlines; they are escaped on
write and unescaped on read. All operations are local-file and dependency-free.
"""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
import re

Row = tuple[str, str, str, str, str]


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r")


def _unescape(s: str) -> str:
    # Consume each escape once so a literal backslash followed by n stays literal.
    escapes = {"\\": "\\", "t": "\t", "n": "\n", "r": "\r"}
    return re.sub(r"\\([\\tnr])", lambda match: escapes[match[1]], s)


def _unquote(field: str) -> str:
    # With separators excluded, csv.writer only quotes fields containing a
    # double quote. Keep plain TSV text and arbitrarily long messages intact.
    if field.startswith('"') and field.endswith('"') and '""' in field[1:-1]:
        return field[1:-1].replace('""', '"')
    return field


def append_row(path: str | Path, sender: str, recipient: str, type_: str, message: str, timestamp: str | None = None) -> str:
    ts = timestamp or now()
    for name, value in (("timestamp", ts), ("sender", sender), ("recipient", recipient), ("type_", type_)):
        if any(delimiter in value for delimiter in "\t\r\n"):
            raise ValueError(f"{name} must not contain tabs or line breaks")

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, delimiter="\t", lineterminator="\n")
        writer.writerow([ts, sender, recipient, type_, _escape(message)])
    return ts


def read_rows(path: str | Path) -> list[Row]:
    rows: list[Row] = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.rstrip("\n")
                if not line:
                    continue
                parts = line.split("\t", 4)
                if len(parts) < 5:
                    continue
                ts, sender, recipient, type_, message = map(_unquote, parts)
                rows.append((ts, sender, recipient, type_, _unescape(message)))
    except OSError:
        return []
    return rows


def tail(path: str | Path, n: int) -> list[Row]:
    return read_rows(path)[-n:]


def search(path: str | Path, pattern: str, case_insensitive: bool = True) -> list[Row]:
    needle = pattern.lower() if case_insensitive else pattern
    out: list[Row] = []
    for row in read_rows(path):
        hay = "\t".join(row)
        hay = hay.lower() if case_insensitive else hay
        if needle in hay:
            out.append(row)
    return out


def status(path: str | Path) -> dict[str, object]:
    rows = read_rows(path)
    return {"lines": len(rows), "last_timestamp": rows[-1][0] if rows else None}
