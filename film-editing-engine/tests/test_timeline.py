import json
import pytest
from cinema_cut.timeline import load_timeline
from cinema_cut.errors import ValidationError


def test_rejects_empty_timeline(tmp_path):
    p = tmp_path / "edl.json"; p.write_text(json.dumps({"clips": []}))
    with pytest.raises(ValidationError):
        load_timeline(p)


def test_accepts_valid_timeline(tmp_path):
    p = tmp_path / "edl.json"; p.write_text(json.dumps({"clips": [{"source": "a.mp4", "in": 0, "out": 2}]}))
    assert len(load_timeline(p)["clips"]) == 1


def test_rejects_non_finite_timecodes(tmp_path):
    p = tmp_path / "edl.json"; p.write_text(json.dumps({"clips": [{"source": "a.mp4", "in": float("nan"), "out": 2}]}))
    with pytest.raises(ValidationError, match="invalid in/out"):
        load_timeline(p)
