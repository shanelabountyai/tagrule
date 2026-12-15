"""docs/DEMO.md cannot drift: each stop runs in a repo copy and every quoted line must appear.

Also pins that tools/demo.sh runs the same stops (D-064).
"""

import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from typer.testing import CliRunner

from conftest import ROOT
from tagrule.cli import app

DEMO = ROOT / "docs" / "DEMO.md"


@dataclass(frozen=True)
class Stop:
    number: int
    commands: list[str]
    quoted: list[str]


def parse_stops() -> list[Stop]:
    text = DEMO.read_text(encoding="utf-8")
    stops = []
    for block in re.split(r"\n### ", text)[1:]:
        number = int(block.split(".", 1)[0])
        sh = re.search(r"```sh\n(.*?)```", block, flags=re.S)
        assert sh is not None, f"stop {number} has no sh block"
        commands = [line for line in sh.group(1).splitlines() if line.strip()]
        after = block.split("Output includes:", 1)[1].split("Verified by:", 1)[0]
        quoted = re.findall(r"^- `(.*)`$", after, flags=re.M)
        assert "Verified by:" in block, f"stop {number} has no 'Verified by'"
        stops.append(Stop(number, commands, quoted))
    return stops


STOPS = parse_stops()


@pytest.fixture
def repo_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in ("rules", "fixtures", "tools"):
        shutil.copytree(ROOT / name, tmp_path / name)
    shutil.copytree(ROOT / "docs" / "demo", tmp_path / "docs" / "demo")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def run(command: str, cwd: Path) -> str:
    args = shlex.split(command)
    if args[:3] == ["uv", "run", "tagrule"]:
        result = CliRunner().invoke(app, args[3:])
        # Only the stops that show findings or refusals exit 1 (PRD 10); everything else must exit 0.
        expected = 1 if args[3] == "check-url" or "fixtures/demo_briefs.csv" in args else 0
        assert result.exit_code == expected, f"{command}: exit {result.exit_code}\n{result.output}"
        return str(result.output)
    if args[:3] == ["uv", "run", "python"]:
        done = subprocess.run(
            [sys.executable, *args[3:]], cwd=cwd, capture_output=True, text=True, check=False, timeout=120
        )
        assert done.returncode == 0, f"{command}: exit {done.returncode}\n{done.stderr}"
        return done.stdout
    if args[:2] == ["mkdir", "-p"]:
        (cwd / args[2]).mkdir(parents=True, exist_ok=True)
        return ""
    if args[0] == "cmp":
        assert (cwd / args[1]).read_bytes() == (cwd / args[2]).read_bytes(), command
        return ""
    raise AssertionError(f"DEMO.md command the test cannot run: {command}")


def test_demo_has_eight_numbered_stops() -> None:
    assert [s.number for s in STOPS] == list(range(1, 9))


@pytest.mark.parametrize("stop", STOPS, ids=[str(s.number) for s in STOPS])
def test_stop(stop: Stop, repo_copy: Path) -> None:
    # Earlier stops write files later stops read (out/demo/report.html for stop 7), so run them first.
    for earlier in STOPS[: stop.number - 1]:
        for command in earlier.commands:
            run(command, repo_copy)
    output = "".join(run(command, repo_copy) for command in stop.commands)
    for line in stop.quoted:
        assert line in output, f"stop {stop.number}: {line!r} not in output"


def test_demo_script_runs_the_same_commands() -> None:
    # Each DEMO.md command appears in tools/demo.sh, with out/demo written as "$OUT" and the
    # "uv run" prefix replaced by the script's offline runner.
    script = (ROOT / "tools" / "demo.sh").read_text(encoding="utf-8")
    assert 'tagrule() { uv run --locked --offline tagrule "$@"; }' in script
    assert "uv run --locked --offline python tools/" in script
    for stop in STOPS:
        for command in stop.commands:
            if command.startswith("mkdir"):
                continue  # the script makes $OUT once, at the top
            fragment = re.sub(r"out/demo(/[\w.]+)?", lambda m: f'"$OUT{m.group(1) or ""}"', command)
            fragment = fragment.removeprefix("uv run ")
            assert fragment in script, f"stop {stop.number}: {fragment!r} not in tools/demo.sh"


def test_readme_numbers_are_demo_outputs() -> None:
    # Every output line the README quotes is a line DEMO.md quotes, so test_stop checks it against a command.
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    quoted = {line for stop in STOPS for line in stop.quoted}
    for line in ("affected: 38969 of 69879 sessions (55.76%)", "63 cases / 63 match / 0 differ"):
        assert f"`{line}`" in readme
        assert line in quoted
