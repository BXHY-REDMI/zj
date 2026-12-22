import json
import pytest
from cinema_cut.render import render_timeline
from cinema_cut.errors import ValidationError


def test_refuses_existing_output_without_overwrite(tmp_path):
    source = tmp_path / "source.mp4"; source.write_bytes(b"source")
    timeline = tmp_path / "edl.json"
    timeline.write_text(json.dumps({"clips": [{"source": str(source), "in": 0, "out": 1}]}))
    output = tmp_path / "final.mp4"; output.write_bytes(b"keep me")
    with pytest.raises(ValidationError, match="already exists"):
        render_timeline(timeline, output)
    assert output.read_bytes() == b"keep me"


def test_refuses_source_overwrite_even_when_flag_set(tmp_path):
    source = tmp_path / "source.mp4"; source.write_bytes(b"source")
    timeline = tmp_path / "edl.json"
    timeline.write_text(json.dumps({"clips": [{"source": str(source), "in": 0, "out": 1}]}))
    with pytest.raises(ValidationError, match="must not overwrite"):
        render_timeline(timeline, source, overwrite=True)
