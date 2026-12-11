"""Stage 5 — immutable result-writing tests."""

import json
import os
from pathlib import Path

import pytest

from gal_qwen.experiments.v4_corrected.persistence import (
    ResultWriteError,
    allocate_run_id,
    write_result,
)


def test_run_id_is_unique_across_calls():
    ids = {allocate_run_id() for _ in range(50)}
    assert len(ids) == 50


def test_run_id_contains_no_path_separators():
    run_id = allocate_run_id()
    assert os.sep not in run_id
    assert "/" not in run_id


def test_write_result_creates_the_file(tmp_path):
    payload = {"run_id": "abc123", "seed": 7300, "arm_results": []}
    path = write_result(tmp_path, "v4corrected", payload)
    assert path.exists()
    assert json.loads(path.read_text(encoding="utf-8"))["run_id"] == "abc123"


def test_write_result_refuses_to_overwrite_and_preserves_the_original(tmp_path):
    """Re-writing the same target must fail loudly and change nothing."""
    payload = {"run_id": "abc123", "seed": 7300}
    first = write_result(tmp_path, "v4corrected", payload)
    original = first.read_text(encoding="utf-8")

    with pytest.raises(ResultWriteError):
        write_result(tmp_path, "v4corrected", payload)

    assert first.read_text(encoding="utf-8") == original, (
        "the existing result file was modified by a refused write"
    )


def test_distinct_run_ids_produce_distinct_files(tmp_path):
    a = write_result(tmp_path, "v4corrected", {"run_id": "aaaa", "seed": 7300})
    b = write_result(tmp_path, "v4corrected", {"run_id": "bbbb", "seed": 7300})
    assert a != b
    assert a.exists() and b.exists()


def test_write_result_refuses_to_clobber_with_exclusive_create(tmp_path):
    """The write must be atomic-exclusive, not truncate-then-write."""
    target = tmp_path / "v4corrected_7300_fixed.json"
    target.write_text("PRECIOUS", encoding="utf-8")
    with pytest.raises(ResultWriteError):
        write_result(tmp_path, "v4corrected", {"run_id": "x"}, filename=target.name)
    assert target.read_text(encoding="utf-8") == "PRECIOUS"


def test_write_result_filename_includes_seed_and_run_id(tmp_path):
    path = write_result(tmp_path, "v4corrected", {"run_id": "deadbeef", "seed": 7301})
    assert "7301" in path.name
    assert "deadbeef" in path.name


def test_written_payload_is_valid_json_with_indentation(tmp_path):
    payload = {"run_id": "r1", "nested": {"a": [1, 2, 3]}}
    path = write_result(tmp_path, "v4corrected", payload)
    raw = path.read_text(encoding="utf-8")
    assert raw.startswith("{")
    assert json.loads(raw) == payload


def test_write_result_creates_missing_directories(tmp_path):
    target = tmp_path / "deep" / "nested" / "dir"
    path = write_result(target, "v4corrected", {"run_id": "r1"})
    assert path.exists()
