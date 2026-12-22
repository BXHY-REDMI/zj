import pytest
from cinema_cut.director import validate_director_plan
from cinema_cut.errors import ValidationError

MEDIA = [{"path": "/media/a.mp4", "duration": 10.0}]


def test_director_plan_accepts_valid_clip():
    result = validate_director_plan({"title": "Test", "clips": [{"source": "/media/a.mp4", "in": 1, "out": 4, "reason": "establishing"}]}, MEDIA)
    assert result["planned_duration"] == 3.0


def test_director_plan_rejects_unknown_source():
    with pytest.raises(ValidationError, match="unknown source"):
        validate_director_plan({"clips": [{"source": "/media/other.mp4", "in": 0, "out": 2}]}, MEDIA)


def test_director_plan_rejects_timecode_overrun():
    with pytest.raises(ValidationError, match="out-of-range"):
        validate_director_plan({"clips": [{"source": "/media/a.mp4", "in": 1, "out": 20}]}, MEDIA)
