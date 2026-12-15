from pathlib import Path

import pytest

from tagrule.rules import Rules, load_rules

ROOT = Path(__file__).resolve().parent.parent
RULES_PATH = ROOT / "rules" / "taxonomy.yaml"
GOLDEN_PATH = ROOT / "fixtures" / "golden" / "examples.yaml"
PHASE2_GOLDEN_PATH = ROOT / "fixtures" / "golden" / "phase2.yaml"
FIXTURES = ROOT / "fixtures"


@pytest.fixture(scope="session")
def rules() -> Rules:
    return load_rules(RULES_PATH)
