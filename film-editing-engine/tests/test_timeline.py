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
