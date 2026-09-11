"""Public Phase 2 checks. Same shapes as the hidden holdout; different data there.
Run: ./interview test   (or: python -m pytest problem/tests/test_public_core.py)"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # harness root when unpacked at problem/
sys.path[:0] = [ROOT, HERE]

from checks_core import PUBLIC_CORE, run_core_checks  # noqa: E402
from harness.runner import load_builder, run_fixture  # noqa: E402

FIXTURE = os.path.join(HERE, "..", "fixtures", "core_public.jsonl")
EXPECTED = json.load(open(os.path.join(HERE, "..", "fixtures", "public_expected", "core.json")))
BUILDER = os.environ.get("PARKOS_BUILDER", "candidate.main:build")


@pytest.fixture(scope="module")
def checks():
    result = run_fixture(FIXTURE, load_builder(BUILDER))
    assert not result["errors"], f"handler raised: {result['errors']}"
    return {c["id"]: c for c in run_core_checks(result, EXPECTED)}


@pytest.mark.parametrize("check_id", PUBLIC_CORE)
def test_core(checks, check_id):
    c = checks[check_id]
    assert c["pass"], f"{check_id}: {c['detail']}"
