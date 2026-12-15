"""Golden worked examples (PRD section 12) as data: verify the manifest, then run every case (D-039, D-046).

The comparisons mirror tests/test_golden.py, tests/test_build.py and tests/test_audit.py, so
`tagrule eval` and pytest read the same expected values from the same files.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from tagrule.audit import variant_clusters
from tagrule.build import Brief, build_link
from tagrule.campaign import check_campaign
from tagrule.checks import Untagged, check_url
from tagrule.match import match
from tagrule.normalise import normalise
from tagrule.rules import Rules
from tagrule.share import format_share, share_bps, tagged_share

MANIFEST = "MANIFEST.json"

Case = dict[str, Any]


class ManifestError(ValueError):
    """The golden files do not match their committed hashes, or a file is missing (exit 2)."""


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    ok: bool
    detail: str  # empty when ok; otherwise "got ... expected ..."


def verify_manifest(golden_dir: Path) -> list[str]:
    """Check every file named in MANIFEST.json against its SHA-256; return the file names in order."""
    path = golden_dir / MANIFEST
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
        files: dict[str, str] = manifest["files"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ManifestError(f"{path}: cannot read the manifest ({exc})") from None
    # D-073: the manifest must be {"files": {name: sha256}}, non-empty, and list every golden YAML file.
    if (
        not set(manifest) <= {"algorithm", "files"}
        or manifest.get("algorithm", "sha256") != "sha256"
        or not isinstance(files, dict)
        or not files
        or not all(isinstance(k, str) and isinstance(v, str) for k, v in files.items())
    ):
        raise ManifestError(
            f'{path}: must be {{"algorithm": "sha256", "files": {{name: sha256, ...}}}}, not empty'
        )
    unlisted = sorted(p.name for p in golden_dir.glob("*.yaml") if p.name not in files)
    if unlisted:
        raise ManifestError(f"{golden_dir}: {', '.join(unlisted)} not listed in {MANIFEST}")
    for name in sorted(files):
        try:
            digest = hashlib.sha256((golden_dir / name).read_bytes()).hexdigest()
        except OSError as exc:
            raise ManifestError(f"{golden_dir / name}: cannot read ({exc.strerror})") from None
        if digest != files[name]:
            raise ManifestError(f"{golden_dir / name}: SHA-256 {digest} does not match {MANIFEST}")
    return sorted(files)


def _vocab(rules: Rules, name: str) -> tuple[list[str], dict[str, str]]:
    if name == "sources":
        return rules.sources.vocab, rules.sources.aliases
    if name == "mediums":
        return rules.mediums.vocab, rules.mediums.aliases
    return rules.campaign_vocab(name), {}


def _normalise(case: Case, rules: Rules) -> tuple[object, object]:
    return normalise(case["input"], case["kind"]), case["expected"]


def _match(case: Case, rules: Rules) -> tuple[object, object]:
    vocab, aliases = _vocab(rules, case["vocab"])
    p = match(case["input"], vocab, aliases)
    return (p.value, p.method, p.confidence), (case["value"], case["method"], case["confidence"])


def _campaign(case: Case, rules: Rules) -> tuple[object, object]:
    r = check_campaign(case["input"], rules)
    got = (r.reasons, r.proposal.value, r.proposal.method, r.proposal.confidence)
    return got, (case["reasons"], case["value"], case["method"], case["confidence"])


def _check_url(case: Case, rules: Rules) -> tuple[object, object]:
    result = check_url(case["url"], rules)
    if case.get("untagged"):
        return isinstance(result, Untagged), True
    if isinstance(result, Untagged):
        return "UNTAGGED", case["findings"]
    got = [
        {
            "slot": f.slot,
            "raw": f.raw,
            "codes": f.codes,
            "value": f.proposal.value,
            "method": f.proposal.method,
            "confidence": f.proposal.confidence,
            "detail": f.detail,
        }
        for f in result
    ]
    return got, case["findings"]


def _share(case: Case, rules: Rules) -> tuple[object, object]:
    got: list[object] = [
        share_bps(case["affected"], case["total"]),
        format_share(case["affected"], case["total"]),
    ]
    want: list[object] = [case["bps"], case["text"]]
    if "rows" in case:
        rows = [(bool(t), bool(a), int(s)) for t, a, s in case["rows"]]
        got.append(tagged_share(rows))
        want.append((case["affected"], case["total"], case["untagged"]))
    return got, want


def _clusters(case: Case, rules: Rules) -> tuple[object, object]:
    got = [
        {"slot": c.slot, "value": c.value, "members": c.members, "non_canonical": c.non_canonical}
        for c in variant_clusters({case["slot"]: set(case["raws"])}, rules)
    ]
    return got, case["clusters"]


def _build(case: Case, rules: Rules) -> tuple[object, object]:
    brief = Brief(brief_id=case["id"], **case["brief"])
    got, want = [], []
    for run in case["runs"]:
        r = build_link(brief, rules, fix=run["fix"])
        got.append((run["fix"], r.status, r.url, r.codes))
        want.append((run["fix"], run["status"], run["url"], run["codes"]))
    return got, want


RUNNERS: dict[str, Callable[[Case, Rules], tuple[object, object]]] = {
    "normalise": _normalise,
    "match": _match,
    "campaign": _campaign,
    "check_url": _check_url,
    "share": _share,
    "clusters": _clusters,
    "build": _build,
}


def run_golden(golden_dir: Path, rules: Rules) -> list[CaseResult]:
    """Run every case in every manifest file, sorted by case id. Call verify_manifest first."""
    results: list[CaseResult] = []
    for name in verify_manifest(golden_dir):
        path = golden_dir / name
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, yaml.YAMLError) as exc:
            raise ManifestError(f"{path}: cannot read ({exc})") from None
        if not isinstance(data, dict):
            raise ManifestError(f"{path}: must be a mapping of section -> list of cases")
        for section, cases in data.items():
            if section not in RUNNERS:
                raise ManifestError(f"{path}: unknown section {section!r}")
            if not isinstance(cases, list):
                raise ManifestError(f"{path}: section {section!r} must be a list of cases")
            for n, case in enumerate(cases, 1):
                # D-073: a malformed case is an input problem (exit 2), never a traceback.
                try:
                    case_id = str(case["id"])
                    got, want = RUNNERS[section](case, rules)
                except (KeyError, TypeError, AttributeError, ValueError) as exc:
                    raise ManifestError(
                        f"{path}: section {section!r} case {n}: malformed ({type(exc).__name__}: {exc})"
                    ) from None
                ok = got == want
                results.append(CaseResult(case_id, ok, "" if ok else f"got {got!r} expected {want!r}"))
    return sorted(results, key=lambda r: r.case_id)
