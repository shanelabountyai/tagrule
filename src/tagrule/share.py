"""Share of sessions affected, PRD section 6. Integers only; floored (D-013)."""

from __future__ import annotations


def share_bps(affected: int, total: int) -> int | None:
    if affected < 0 or total < 0 or affected > total:
        raise ValueError("need 0 <= affected <= total")
    if total == 0:
        return None
    return affected * 10000 // total


def format_percent(bps: int | None) -> str:
    if bps is None:
        return "n/a"
    return f"{bps // 100}.{bps % 100:02d}%"


def format_share(affected: int, total: int) -> str:
    return f"{affected} of {total} sessions ({format_percent(share_bps(affected, total))})"


def tagged_share(rows: list[tuple[bool, bool, int]]) -> tuple[int, int, int]:
    """rows are (tagged, affected, sessions).

    Returns (affected sessions, tagged sessions, untagged sessions).
    """
    affected = sum(s for tagged, hit, s in rows if tagged and hit)
    tagged_total = sum(s for tagged, _, s in rows if tagged)
    untagged = sum(s for tagged, _, s in rows if not tagged)
    return affected, tagged_total, untagged
