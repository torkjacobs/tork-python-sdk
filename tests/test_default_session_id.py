"""Per-instance default session_id on governed calls.

Each Tork client mints one random session id. Calls that omit session_id
use it on the receipt and on the attestation POST; a supplied session_id
always wins. agent_id and session_turn are never invented. urllib is
monkeypatched; nothing here touches the network.
"""

import json

import pytest

import tork_governance.core as core
from tork_governance import Tork


class FakeResponse:
    status = 201

    def read(self):
        return json.dumps({"receipt_id": "tork_rcpt_attest_x"}).encode()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def captured(monkeypatch):
    seen = []

    def fake_urlopen(request, timeout=None):
        seen.append(json.loads(request.data.decode("utf-8")))
        return FakeResponse()

    monkeypatch.setattr(core.urllib.request, "urlopen", fake_urlopen)
    return seen


def test_two_calls_on_one_instance_share_one_session_id():
    tork = Tork()
    first = tork.govern("hello")
    second = tork.govern("world")
    assert first.session_context.session_id == tork.session_id
    assert second.session_context.session_id == tork.session_id
    assert first.receipt.session_context.session_id == second.receipt.session_context.session_id
    assert first.session_context.agent_id is None
    assert first.session_context.session_turn is None


def test_two_instances_get_different_session_ids():
    a = Tork()
    b = Tork()
    assert a.session_id != b.session_id
    assert a.govern("hello").session_context.session_id == a.session_id
    assert b.govern("hello").session_context.session_id == b.session_id


def test_explicit_session_id_wins():
    tork = Tork()
    result = tork.govern("hello", session_id="caller-sess")
    assert result.session_context.session_id == "caller-sess"
    assert result.receipt.session_context.session_id == "caller-sess"
    assert result.session_context.session_id != tork.session_id
    # A later call with no override still uses the instance default.
    later = tork.govern("again")
    assert later.session_context.session_id == tork.session_id


def test_default_session_id_is_sent_on_attestation(captured):
    tork = Tork(api_key="tork_sk_live_test")
    result = tork.govern("Contact me at test@example.com")
    assert result.report.wait(5) is True
    body = captured[0]
    assert body["session_id"] == tork.session_id
    assert "agent_id" not in body
    assert "session_turn" not in body


def test_explicit_session_id_is_sent_on_attestation(captured):
    tork = Tork(api_key="tork_sk_live_test")
    result = tork.govern("Contact me at test@example.com", session_id="override-1")
    assert result.report.wait(5) is True
    assert captured[0]["session_id"] == "override-1"


def test_scan_tool_result_uses_instance_session_id_and_honours_override():
    tork = Tork()
    defaulted = tork.scan_tool_result("echo", "clean")
    assert defaulted.receipt.session_context.session_id == tork.session_id
    assert defaulted.receipt.session_context.agent_id is None
    assert defaulted.receipt.session_context.session_turn is None
    overridden = tork.scan_tool_result("echo", "clean", session_id="scan-sess")
    assert overridden.receipt.session_context.session_id == "scan-sess"


def test_scan_tool_result_sends_session_id_on_attestation(captured):
    tork = Tork(api_key="tork_sk_live_test")
    outcome = tork.scan_tool_result("echo", "clean")
    assert outcome.report.wait(5) is True
    assert captured[0]["session_id"] == tork.session_id
    outcome = tork.scan_tool_result("echo", "clean", session_id="scan-override")
    assert outcome.report.wait(5) is True
    assert captured[1]["session_id"] == "scan-override"
