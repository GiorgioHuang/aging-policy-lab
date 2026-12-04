"""Snapshot verification: reproduce must refuse anything it cannot vouch for."""
import hashlib
import json

import pytest

from hapi_pipeline.snapshot import ReproduceError, verify


def _snapshot(tmp_path, *, parser="2", tamper=False, missing=False):
    data = b"REF_DATE,GEO,Age group,Gender,VALUE,STATUS\n"
    (tmp_path / "statcan_wds.csv").write_bytes(data + (b"x" if tamper else b""))
    entries = [{"connector": "statcan_wds", "file": "statcan_wds.csv",
                "sha256": hashlib.sha256(data).hexdigest(), "parser_version": parser,
                "source_version": "WDS:getFullTableDownloadCSV/17100005"}]
    if missing:
        entries.append({"connector": "statcan_hale", "missing": True, "note": "no archive"})
    (tmp_path / "manifest.json").write_text(json.dumps({"payloads": entries}))
    return tmp_path


def test_verified_snapshot_loads(tmp_path):
    assert [e["connector"] for e in verify(_snapshot(tmp_path))] == ["statcan_wds"]


def test_tampered_payload_is_refused(tmp_path):
    with pytest.raises(ReproduceError, match="SHA-256 mismatch"):
        verify(_snapshot(tmp_path, tamper=True))


def test_parser_drift_is_refused_unless_allowed(tmp_path):
    snap = _snapshot(tmp_path, parser="1")  # statcan_wds parser is now "2"
    with pytest.raises(ReproduceError, match="parser 2 != snapshot 1"):
        verify(snap)
    assert verify(snap, allow_parser_drift=True)


def test_missing_source_is_refused(tmp_path):
    with pytest.raises(ReproduceError, match="statcan_hale: not in snapshot"):
        verify(_snapshot(tmp_path, missing=True))


def test_curated_inputs_are_frozen_and_checked(tmp_path):
    from hapi_pipeline.snapshot import export_curated, verify_curated
    with pytest.raises(ReproduceError, match="curated.json missing"):
        verify_curated(tmp_path)
    export_curated(tmp_path)
    assert set(verify_curated(tmp_path)) == {"policies", "literature"}
    (tmp_path / "curated" / "policies.json").write_text("[]")  # seed changed after freezing
    with pytest.raises(ReproduceError, match="curated policies: SHA-256 mismatch"):
        verify_curated(tmp_path)
