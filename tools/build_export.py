"""Seeded synthetic export generator, PRD section 8 (D-019, D-040, D-041).

The only randomness in the repository: one random.Random(seed), no clock, no network. Writes
export.csv (row_id,date,landing_page_url,sessions) and answer_key.csv (row_id,defect,slot).
Defect counts are chosen inputs for coverage, not findings about real accounts (D-019).
It never calls check_url, but it does use the same engine: build_link (for the clean links) and
match (D4 typos are redrawn until match returns the original). So the answer key is independent of
check_url's output only, and D4's proposal recall holds by construction (D-051).

    uv run python tools/build_export.py --seed 20261212 [--out DIR] [--check]
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

from tagrule.build import Brief, assemble_url, build_link, load_briefs
from tagrule.csvio import InputError, csv_bytes, write_bytes_atomic
from tagrule.match import CONFIDENCE_EDIT, Proposal, match
from tagrule.rules import Rules, RulesError, load_rules

ROOT = Path(__file__).resolve().parent.parent
ROWS = 360
# PRD section 8 table, in order. Counts are inputs chosen for coverage (D-019).
DEFECT_COUNTS = [
    ("D1", 36),
    ("D2", 18),
    ("D3", 24),
    ("D4", 24),
    ("D5", 18),
    ("D6", 12),
    ("D7", 18),
    ("D8", 12),
    ("D9", 6),
    ("D10", 12),
    ("D11", 6),
    ("D12", 24),
]
CLEAN = "clean"
SEPARATORS = "_-./"
LETTERS = "abcdefghijklmnopqrstuvwxyz"
UNKNOWN_SOURCES = ["tiktok", "quora", "podcast"]  # PRD 8 D6
KEY_TYPOS = {"utm_campain": "utm_campaign", "utm_meduim": "utm_medium", "utm_soruce": "utm_source"}  # D8
CAMPAIGN_VOCAB_TOKENS = {1: "region", 2: "product", 3: "objective"}
EXPORT_HEADER = ["row_id", "date", "landing_page_url", "sessions"]
ANSWER_HEADER = ["row_id", "defect", "slot"]

Params = list[list[str]]  # ordered [key, url text of the value]


def _canonical_sep(slot: str) -> str:
    return "_" if slot == "utm_campaign" else "-"


def _get(params: Params, key: str) -> str:
    return next(v for k, v in params if k == key)


def _set(params: Params, key: str, value: str) -> None:
    for p in params:
        if p[0] == key:
            p[1] = value
            return
    raise KeyError(key)


def _one_edit(rng: random.Random, s: str) -> str:
    op = rng.choice(["insert", "delete", "substitute", "swap"])
    if op == "insert":
        i = rng.randint(0, len(s))
        return s[:i] + rng.choice(LETTERS) + s[i:]
    if op == "delete":
        i = rng.randrange(len(s))
        return s[:i] + s[i + 1 :]
    if op == "substitute":
        i = rng.randrange(len(s))
        return s[:i] + rng.choice(LETTERS) + s[i + 1 :]
    if len(s) < 2:
        return s
    i = rng.randrange(len(s) - 1)
    return s[:i] + s[i + 1] + s[i] + s[i + 2 :]


def _typo(rng: random.Random, target: str, vocab: list[str], aliases: dict[str, str]) -> str:
    """PRD 8 D4: one OSA edit, redrawn until match() returns the original at EDIT 80."""
    want = Proposal(target, "EDIT", CONFIDENCE_EDIT[1])
    for _ in range(10000):
        typo = _one_edit(rng, target)
        if typo != target and match(typo, vocab, aliases) == want:
            return typo
    raise RuntimeError(f"no EDIT-80 typo found for {target!r}")


def _inject(defect: str, params: Params, rng: random.Random, rules: Rules) -> str:
    """Mutate params in place for one defect; return the answer-key slot (D-041)."""
    required = list(rules.params.required)
    if defect == "D1":
        mode = rng.choice(["title", "upper"])
        slot = rng.choice(required)
        v = _get(params, slot)
        _set(params, slot, v.title() if mode == "title" else v.upper())
        return slot
    if defect == "D2":
        mode = rng.choice(["prepend", "append", "plus"])
        if mode == "plus":
            eligible = [s for s in required if _canonical_sep(s) in _get(params, s)]
        else:
            eligible = required
        slot = rng.choice(eligible)
        v = _get(params, slot)
        if mode == "prepend":
            _set(params, slot, "%20" + v)
        elif mode == "append":
            _set(params, slot, v + "%20")
        else:
            positions = [i for i, c in enumerate(v) if c == _canonical_sep(slot)]
            i = rng.choice(positions)
            _set(params, slot, v[:i] + "+" + v[i + 1 :])
        return slot
    if defect == "D3":
        slot = rng.choice([s for s in required if _canonical_sep(s) in _get(params, s)])
        canon = _canonical_sep(slot)
        other = rng.choice([c for c in SEPARATORS if c != canon])
        _set(params, slot, _get(params, slot).replace(canon, other))
        return slot
    if defect == "D4":
        slot = rng.choice(required)
        v = _get(params, slot)
        if slot == "utm_campaign":
            tokens = v.split("_")
            index = rng.choice(sorted(CAMPAIGN_VOCAB_TOKENS))
            vocab = rules.campaign_vocab(CAMPAIGN_VOCAB_TOKENS[index])
            tokens[index] = _typo(rng, tokens[index], vocab, {})
            _set(params, slot, "_".join(tokens))
        else:
            voc = rules.sources if slot == "utm_source" else rules.mediums
            _set(params, slot, _typo(rng, v, voc.vocab, voc.aliases))
        return slot
    if defect == "D5":
        inverse: dict[str, list[str]] = {}
        for slot_name, voc in (("utm_source", rules.sources), ("utm_medium", rules.mediums)):
            inverse[slot_name] = sorted(a for a, t in voc.aliases.items() if t == _get(params, slot_name))
        slot = rng.choice([s for s in ("utm_source", "utm_medium") if inverse[s]])
        _set(params, slot, rng.choice(inverse[slot]))
        return slot
    if defect == "D6":
        _set(params, "utm_source", rng.choice(UNKNOWN_SOURCES))
        return "utm_source"
    if defect == "D7":
        slot = rng.choice(required)
        params[:] = [p for p in params if p[0] != slot]
        return slot
    if defect == "D8":
        typo_key = rng.choice(sorted(KEY_TYPOS))
        slot = KEY_TYPOS[typo_key]
        for p in params:
            if p[0] == slot:
                p[0] = typo_key
        return slot
    if defect == "D9":
        current = _get(params, "utm_source")
        params.append(["utm_source", rng.choice([s for s in rules.sources.vocab if s != current])])
        return "utm_source"
    if defect == "D10":
        allowed = rules.pairs.get(_get(params, "utm_source"), [])
        _set(params, "utm_medium", rng.choice([m for m in rules.mediums.vocab if m not in allowed]))
        return "pair"
    if defect == "D11":
        mode = rng.choice(["month", "year"])
        tokens = _get(params, "utm_campaign").split("_")
        date = tokens[0]
        tokens[0] = date[:4] + "13" if mode == "month" else f"{rules.campaign.date.min_year - 1}" + date[4:]
        _set(params, "utm_campaign", "_".join(tokens))
        return "utm_campaign"
    raise ValueError(defect)


def _clean_params(brief: Brief, rules: Rules) -> Params:
    result = build_link(brief, rules)
    if result.status != "OK":
        raise ValueError(f"brief {brief.brief_id} is not compliant: {';'.join(result.codes)}")
    values = brief.values()
    return [[k, v] for k, v in values.items() if k in rules.params.required or v != ""]


def generate(seed: int, briefs: list[Brief], rules: Rules) -> tuple[bytes, bytes]:
    if len(briefs) != 24:
        raise ValueError(f"PRD 8 needs 24 briefs, got {len(briefs)}")
    rng = random.Random(seed)
    labels = [d for d, n in DEFECT_COUNTS for _ in range(n)]
    labels += [CLEAN] * (ROWS - len(labels))
    rng.shuffle(labels)
    export_rows: list[list[str]] = []
    answer_rows: list[list[str]] = []
    for i in range(ROWS):
        brief = briefs[i % len(briefs)]
        sessions = rng.randint(1, 400)
        defect = labels[i]
        row_id = f"r{i + 1:04d}"
        if defect == "D12":
            url, slot = brief.base_url, ""
        else:
            params = _clean_params(brief, rules)
            slot = "" if defect == CLEAN else _inject(defect, params, rng, rules)
            url = assemble_url(brief.base_url, [(k, v) for k, v in params])
        export_rows.append([row_id, f"2026-11-{i % 30 + 1:02d}", url, str(sessions)])
        answer_rows.append([row_id, defect, slot])
    return csv_bytes(EXPORT_HEADER, export_rows), csv_bytes(ANSWER_HEADER, answer_rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "fixtures")
    ap.add_argument("--briefs", type=Path, default=ROOT / "fixtures" / "briefs.csv")
    ap.add_argument("--rules", type=Path, default=ROOT / "rules" / "taxonomy.yaml")
    ap.add_argument("--check", action="store_true", help="Compare with the files in --out; write nothing.")
    args = ap.parse_args(argv)
    try:
        export, answer = generate(args.seed, load_briefs(args.briefs), load_rules(args.rules))
    except (InputError, RulesError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    targets = [(args.out / "export.csv", export), (args.out / "answer_key.csv", answer)]
    # D-074: an output-path problem is one error line and exit 2, never a traceback; every target is
    # checked before anything is written, so a bad target leaves no half-written pair behind.
    try:
        if args.check:
            differ = [str(p) for p, data in targets if not p.exists() or p.read_bytes() != data]
        else:
            args.out.mkdir(parents=True, exist_ok=True)
            bad = [p for p, _ in targets if p.exists() and not p.is_file()]
            if bad:
                raise IsADirectoryError(21, "not a regular file", str(bad[0]))
            for p, data in targets:
                write_bytes_atomic(p, data)
    except OSError as exc:
        print(f"error: {exc.filename or args.out}: cannot write or read ({exc.strerror})", file=sys.stderr)
        return 2
    if args.check:
        for p in differ:
            print(f"DIFFERS {p}")
        print(f"{len(targets) - len(differ)} of {len(targets)} files byte-identical (seed {args.seed})")
        return 1 if differ else 0
    for p, _ in targets:
        print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
