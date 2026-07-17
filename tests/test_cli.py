import json
import subprocess
import sys
from pathlib import Path


def run_cli(project: Path, *args: str):
    return subprocess.run(
        [sys.executable, "-m", "reddit_demand.cli", *args],
        cwd=project,
        env={"PYTHONPATH": str(project / "src")},
        text=True,
        capture_output=True,
        check=False,
    )


def test_doctor_json_reports_missing_auth(tmp_path: Path):
    result = run_cli(Path.cwd(), "--json", "--env-file", str(tmp_path / ".env"), "doctor")

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["ok"] is False
    assert "REDDIT_CLIENT_ID" in payload["missing"]
    assert payload["mode"] == "missing-auth"


def test_report_json_reads_existing_rows(tmp_path: Path):
    db_path = tmp_path / "demand.sqlite"
    seed = run_cli(
        Path.cwd(),
        "--json",
        "--db",
        str(db_path),
        "seed-fixture",
        "--title",
        "Need invoice approval alternative",
        "--body",
        "Spreadsheet workflow is too expensive to replace.",
    )
    assert seed.returncode == 0, seed.stderr

    result = run_cli(Path.cwd(), "--json", "--db", str(db_path), "report", "--limit", "5")

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["count"] == 1
    assert payload["items"][0]["demand_score"] > 0
