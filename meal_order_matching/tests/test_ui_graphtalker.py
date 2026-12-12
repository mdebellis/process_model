"""Offline GraphTalker boundary checks. No real credentials or network calls."""
from unittest.mock import MagicMock, create_autospec

import pytest

from meal_order_matching import ui_graphtalker as gt


@pytest.fixture(autouse=True)
def settings(monkeypatch):
    for key, value in {
        "AGRAPH_HOST": "127.0.0.1", "AGRAPH_PROTOCOL": "http", "AGRAPH_PORT": "10035",
        "AGRAPH_USER": "writer", "AGRAPH_PASSWORD": "write-password",
        "AGRAPH_REPOSITORY": "meal_order_matching", "AGRAPH_CATALOG": "",
        "GRAPH_TALKER_USER": "reader", "GRAPH_TALKER_PASSWORD": "read-password",
    }.items():
        monkeypatch.setenv(key, value)


@pytest.fixture
def client(monkeypatch):
    sdk = pytest.importorskip("franz.graphtalker")
    connect = pytest.importorskip("franz.openrdf.connect")
    import requests

    check = MagicMock()
    check.return_value.status_code = 200
    check.return_value.json.return_value = [{"id": "/", "readable": True, "writable": False}]
    monkeypatch.setattr(requests, "get", check)
    open_repo = create_autospec(connect.ag_connect)
    monkeypatch.setattr(connect, "ag_connect", open_repo)
    conn = open_repo.return_value.__enter__.return_value
    talker = create_autospec(sdk.GraphTalkerClient, instance=True)
    conn.startGraphTalker.return_value.__enter__.return_value = talker
    talker.claude_ask.return_value.answer = " Evidence from the graph. "
    return check, open_repo, talker


@pytest.mark.parametrize("key, value", [
    ("GRAPH_TALKER_USER", ""), ("GRAPH_TALKER_PASSWORD", " "), ("GRAPH_TALKER_USER", "writer"),
])
def test_browser_link_does_not_enable_chat_or_use_writer_credentials(monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    assert not gt.configured()
    assert gt.native_url() == "http://127.0.0.1:10035/repositories/meal_order_matching/graphtalker"
    with pytest.raises(RuntimeError, match="separate"):
        gt.ask("Which offers?", 1)


def test_browser_link_is_scoped_and_escaped(monkeypatch):
    monkeypatch.setenv("AGRAPH_CATALOG", "test cases")
    monkeypatch.setenv("AGRAPH_REPOSITORY", "meal#order")
    assert gt.native_url() == "http://127.0.0.1:10035/catalogs/test%20cases/repositories/meal%23order/graphtalker"
    monkeypatch.setenv("AGRAPH_HOST", "user:password@host")
    assert gt.native_url() is None and not gt.configured()


@pytest.mark.parametrize("question, number", [(" ", 1), ("x" * 2001, 2), ("why", 4), ("why", True)])
def test_invalid_questions_never_connect(question, number):
    with pytest.raises(ValueError):
        gt.ask(question, number)


@pytest.mark.parametrize("catalogs", [
    [], None, [{"id": "/", "readable": True}],
    [{"id": "/", "readable": False, "writable": False}],
    [{"id": "/", "readable": True, "writable": True}],
    [{"id": "/", "readable": True, "writable": False}, {"id": "system", "writable": True}],
    [{"id": "other", "readable": True, "writable": False}],
])
def test_permission_check_fails_closed(client, catalogs):
    check, open_repo, _ = client
    check.return_value.json.return_value = catalogs
    with pytest.raises(RuntimeError, match="read-only"):
        gt.ask("Which kitchen?", 1)
    open_repo.assert_not_called()


def test_questions_are_independent_and_reference_the_selected_round(client):
    check, open_repo, talker = client
    assert gt.configured()
    check.assert_not_called()
    for number in (1, 2, 3):
        assert gt.ask("What happened?", number) == "Evidence from the graph."
        prompt = talker.claude_ask.call_args.args[0]
        assert prompt.endswith("What happened?")
        assert f"pm:Meal_Matching_Decision_Round_{number}" in prompt
        assert "TIMEZONE()" in prompt and "synthetic" in prompt
        assert ("Review_Evaluation" in prompt) == (number >= 2)
        assert ("Pickup_Readiness_Evaluation" in prompt) == (number == 3)
        assert "password" not in prompt
    assert check.call_count == open_repo.call_count == 3
    assert check.call_args.args == ("http://127.0.0.1:10035/catalogs",)
    assert check.call_args.kwargs["auth"] == ("reader", "read-password")
    assert not check.call_args.kwargs["allow_redirects"]
    open_repo.assert_called_with(
        "meal_order_matching", host="127.0.0.1", port=10035, protocol="http",
        catalog=None, user="reader", password="read-password",
        create=False, clear=False, session=False,
    )
    assert open_repo.return_value.__enter__.return_value.startGraphTalker.call_count == 3
    assert open_repo.return_value.__exit__.call_count == 3


def test_failed_provider_call_closes_sessions_and_hides_details(client):
    _, open_repo, talker = client
    talker.claude_ask.side_effect = RuntimeError("private provider data")
    with pytest.raises(RuntimeError, match="GraphTalker") as error:
        gt.ask("What changed?", 3)
    assert "private" not in str(error.value)
    open_repo.return_value.__enter__.return_value.startGraphTalker.return_value.__exit__.assert_called_once()
    open_repo.return_value.__exit__.assert_called_once()
