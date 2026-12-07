"""The published development set must load through the same path as real CLI runs."""
from collections import Counter
import json
from pathlib import Path

import pytest

from webtest_agent.cli import load_scenarios


@pytest.mark.parametrize("folder,prefix,port", [
    ("4gaboards", "boards", 3001), ("admidio", "admidio", 3002), ("discourse", "discourse", 3003),
])
def test_development_set(folder, prefix, port):
    root = Path(__file__).resolve().parents[1] / "datasets" / folder
    scenarios = load_scenarios(root / "cases.jsonl")
    metadata = [json.loads(line) for line in (root / "metadata.jsonl").read_text(encoding="utf-8").splitlines()]
    ids = [f"{prefix}-{i:03d}" for i in range(1, 51)]
    assert [s.id for s in scenarios] == [m["id"] for m in metadata] == ids
    assert len({s.description for s in scenarios}) == 50
    assert all(s.base_url == f"http://127.0.0.1:{port}" and s.max_steps == 35 for s in scenarios)
    assert Counter(m["difficulty"] for m in metadata) == {"basic": 15, "intermediate": 20, "advanced": 15}
    for row in metadata:
        assert set(row) == {"id", "difficulty", "feature", "preconditions", "checks", "estimated_actions", "capabilities"}
        assert 1 <= row["estimated_actions"] <= 35 and row["feature"].strip()
        assert set(row["capabilities"]) <= {"authenticated", "upload", "download", "drag"}
        for key in ("preconditions", "checks"):
            assert row[key] and all(isinstance(text, str) and text.strip() for text in row[key])
    assert (root / "fixture.md").is_file()
    with pytest.raises(ValueError, match="oracle"):
        load_scenarios(root / "metadata.jsonl")
