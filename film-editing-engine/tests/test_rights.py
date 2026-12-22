import pytest
from cinema_cut.rights import assert_music_cleared
from cinema_cut.errors import RightsGateError


def test_hold_blocks_release():
    with pytest.raises(RightsGateError):
        assert_music_cleared("m1", {"tracks": [{"track_id": "m1", "license_status": "HOLD"}]})


def test_cleared_requires_scope_and_evidence():
    with pytest.raises(RightsGateError):
        assert_music_cleared("m1", {"tracks": [{"track_id": "m1", "license_status": "CLEARED"}]})


def test_cleared_valid_record_passes():
    rec = {"track_id": "m1", "license_status": "CLEARED", "evidence": ["license.pdf"], "platforms": ["YouTube"], "territories": ["US"], "sync_rights": True, "commercial_use": True, "valid_until": "2030-01-01"}
    assert assert_music_cleared("m1", {"tracks": [rec]}) == rec


def test_platform_scope_is_enforced():
    rec = {"track_id": "m1", "license_status": "CLEARED", "evidence": ["license.pdf"], "platforms": ["Vimeo"], "territories": ["US"], "sync_rights": True, "commercial_use": True, "valid_until": "2030-01-01"}
    with pytest.raises(RightsGateError, match="not cleared for platform"):
        assert_music_cleared("m1", {"tracks": [rec]}, platform="YouTube")


def test_expired_license_is_blocked():
    rec = {"track_id": "m1", "license_status": "CLEARED", "evidence": ["license.pdf"], "platforms": ["*"], "territories": ["*"], "sync_rights": True, "commercial_use": True, "valid_until": "2020-01-01"}
    with pytest.raises(RightsGateError, match="expired"):
        assert_music_cleared("m1", {"tracks": [rec]})
