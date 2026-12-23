"""TDQS polling and publication failures must not replace existing badge evidence."""

import importlib.util
import json
from pathlib import Path
from urllib.error import HTTPError

import pytest

SPEC = importlib.util.spec_from_file_location(
    "tdqs_report", Path(__file__).resolve().parents[1] / "scripts" / "tdqs_report.py"
)
assert SPEC and SPEC.loader
tdqs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tdqs)


def test_scoring_posts_once_and_polls_until_complete(monkeypatch):
    calls = []
    completed = {"uid": "new123", "status": "completed", "score": {"serverScore": {}}}
    responses = iter([{"uid": "new123"}, {"status": "queued"}, {"status": "running"}, completed])

    def request(url, key, payload=None):
        calls.append((url, payload))
        return next(responses)

    monkeypatch.setattr(tdqs, "request_json", request)
    monkeypatch.setattr(tdqs.time, "sleep", lambda _: None)
    payload = {"serverName": "WinProLadder", "tools": []}
    assert tdqs.score_tools(payload, "test-key") == completed
    assert calls[0] == (tdqs.API, payload)
    assert all(call == (f"{tdqs.API}/new123", None) for call in calls[1:])


@pytest.mark.parametrize(
    ("response", "message"),
    [
        ({"status": "failed"}, "scoring failed"),
        ({"status": "completed", "uid": "wrong", "score": {"x": 1}}, "mismatched"),
        ({"status": "completed", "uid": "new123", "score": None}, "incomplete"),
    ],
)
def test_failed_or_invalid_scores_are_not_published(monkeypatch, response, message):
    responses = iter([{"uid": "new123"}, response])
    monkeypatch.setattr(tdqs, "request_json", lambda *args: next(responses))
    with pytest.raises(RuntimeError, match=message):
        tdqs.score_tools({"tools": []}, "test-key")


def test_timeout_does_not_submit_again(monkeypatch):
    calls = []

    def request(*args):
        calls.append(args)
        return {"uid": "new123"}

    monkeypatch.setattr(tdqs, "request_json", request)
    with pytest.raises(TimeoutError, match="before submitting again"):
        tdqs.score_tools({"tools": []}, "test-key", timeout=0)
    assert len(calls) == 1


def test_http_errors_do_not_disclose_key_or_remote_body(monkeypatch):
    def fail(*args, **kwargs):
        raise HTTPError(tdqs.API, 401, "test-secret", {}, None)

    monkeypatch.setattr(tdqs, "urlopen", fail)
    with pytest.raises(RuntimeError) as error:
        tdqs.request_json(tdqs.API, "test-secret", {})
    assert "401" in str(error.value)
    assert "test-secret" not in str(error.value)


def test_badge_update_preserves_other_content_and_line_endings(tmp_path):
    original = (
        b'<a href="https://tdqs.dev/reports/old123">'
        b'<img src="https://tdqs.dev/reports/old123/badge.svg"></a>\r\nOther edits\r\n'
    )
    for name in tdqs.READMES:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(original)
    tdqs.update_badges("new123", root=tmp_path)
    for name in tdqs.READMES:
        assert (tmp_path / name).read_bytes() == original.replace(b"old123", b"new123")
    (tmp_path / tdqs.READMES[-1]).write_text("Missing badge", encoding="utf-8")
    with pytest.raises(ValueError, match="exactly two"):
        tdqs.update_badges("other123", root=tmp_path)
    assert (tmp_path / tdqs.READMES[0]).read_bytes() == original.replace(b"old123", b"new123")


def test_artifact_export_never_overwrites_and_rejects_bad_uids(tmp_path):
    target = tmp_path / "tools.json"
    tdqs.save_json(target, {"tools": []})
    with pytest.raises(FileExistsError):
        tdqs.save_json(target, {"tools": ["changed"]})
    assert json.loads(target.read_text()) == {"tools": []}
    for uid in ["../escape", "bad\nvalue", "https://example.com", None]:
        with pytest.raises(ValueError, match="uid"):
            tdqs.report_url(uid)
