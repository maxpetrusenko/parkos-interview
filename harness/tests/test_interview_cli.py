"""Unit tests for pure helpers in the ./interview CLI (loaded from the script file)."""
import importlib.util
import os

HERE = os.path.dirname(__file__)
SCRIPT = os.path.abspath(os.path.join(HERE, "..", "..", "interview"))
spec = importlib.util.spec_from_loader("interview_cli", importlib.machinery.SourceFileLoader("interview_cli", SCRIPT))
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def test_remaining_uses_interview_minutes_not_wall_clock():
    # scale 0.02: 30 interview-min left == 36 real seconds. Web shows 30:00; CLI must agree.
    st = {"started": True, "phase_remaining_min": 30.0, "clock_scale": 0.02,
          "phase_ends_at": "2026-01-01T00:00:36Z", "server_time": "2026-01-01T00:00:00Z"}
    assert cli.remaining(st) == "30:00"
    assert cli.remaining({"started": True, "phase_remaining_min": 0.5}) == "00:30"
    assert cli.remaining({"started": True, "phase_remaining_min": 0}) == "00:00"


def test_remaining_before_start_and_legacy_fallback_scaled():
    assert cli.remaining({"started": False, "phase_remaining_min": 30}) == "--:--"
    legacy = {"started": True, "clock_scale": 0.5, "phase_ends_at": "2026-01-01T00:05:00Z", "server_time": "2026-01-01T00:00:00Z"}
    assert cli.remaining(legacy) == "10:00"
    assert cli.remaining({"started": True}) == "--:--"
