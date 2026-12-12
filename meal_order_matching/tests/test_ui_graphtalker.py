"""Offline GraphTalker boundary checks. No real credentials or network calls."""
from base64 import b64decode
import io
import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import requests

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


# Shapes observed on GraphTalker 2.0.0 on AllegroGraph 9.1.0. All text is synthetic.
EVENTS = """event: start
data: {"question":"private prompt","continue":[]}

event: iteration
data: {"n":1,"output":"private log"}

event: iteration
data: {"n":2,"output":"tool result"}

event: answer
data: {"text":" Evidence from the graph — 750 meals. "}

event: context
data: {"percentage":0.1,"tokens":123}

event: done
data: {"iterations":2,"host":"localhost","port":10035,"catalog":"/","repository":"meal_order_matching"}

"""
ORIGIN = "http://127.0.0.1:10035"
LAUNCH = ORIGIN + "/repositories/meal_order_matching/graphtalker"


@pytest.fixture
def client(monkeypatch):
    """Exercise real request building, auth, redirects, streaming and closing."""
    fake = SimpleNamespace(
        catalogs=[{"id": "/", "readable": True, "writable": False}],
        launch_status=303, location="/graphtalker/35216/", stream_status=200,
        events=EVENTS, calls=[], streams=[], heartbeat_status=204,
    )

    def send(adapter, request, **kwargs):
        fake.calls.append(request)
        response = requests.Response()
        response.url, response.request = request.url, request
        if request.url == ORIGIN + "/catalogs":
            response.status_code = 200
            body = json.dumps(fake.catalogs)
        elif request.url == LAUNCH:
            response.status_code = fake.launch_status
            response.headers["Location"] = fake.location
            body = "private launch details"
        elif request.url == ORIGIN + "/graphtalker/35216/api/heartbeat":
            response.status_code = fake.heartbeat_status
            body = ""
        elif request.url == ORIGIN + "/graphtalker/35216/stream":
            if isinstance(fake.events, Exception):
                raise fake.events
            response.status_code = fake.stream_status
            response.headers["Content-Type"] = "text/event-stream"
            body = fake.events
            response.close = MagicMock(wraps=response.close)
            fake.streams.append(response)
        else:
            pytest.fail(f"Unexpected request to {request.url}")
        response.raw = io.BytesIO(body.encode())
        return response

    monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
    return fake


@pytest.mark.parametrize("key, value", [
    ("GRAPH_TALKER_USER", ""), ("GRAPH_TALKER_PASSWORD", " "), ("GRAPH_TALKER_USER", "writer"),
])
def test_browser_link_does_not_enable_chat_or_use_writer_credentials(monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    assert not gt.configured()
    assert gt.native_url() == LAUNCH
    with pytest.raises(RuntimeError, match="separate"):
        gt.ask("Which offers?", 1)


def test_browser_link_is_scoped_and_escaped(monkeypatch):
    monkeypatch.setenv("AGRAPH_CATALOG", "test cases")
    monkeypatch.setenv("AGRAPH_REPOSITORY", "meal#order")
    assert gt.native_url() == ORIGIN + "/catalogs/test%20cases/repositories/meal%23order/graphtalker"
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
    client.catalogs = catalogs
    with pytest.raises(RuntimeError, match="read-only"):
        gt.ask("Which kitchen?", 1)
    assert [r.url for r in client.calls] == [ORIGIN + "/catalogs"]


def test_questions_use_web_stream_without_eval_and_reference_the_selected_round(client):
    assert gt.configured() and not client.calls
    for number in (1, 2, 3):
        assert gt.ask("What happened?", number) == "Evidence from the graph — 750 meals."
        assert [(r.method, r.url) for r in client.calls[-3:]] == [
            ("GET", ORIGIN + "/catalogs"), ("GET", LAUNCH),
            ("POST", ORIGIN + "/graphtalker/35216/stream"),
        ]
        body = json.loads(client.calls[-1].body)
        assert body["continue"] is False and body["maxIterations"] == 25
        prompt = body["question"]
        assert prompt.endswith("What happened?")
        assert f"pm:Meal_Matching_Decision_Round_{number}" in prompt
        assert "TIMEZONE()" in prompt and "synthetic" in prompt
        assert ("Review_Evaluation" in prompt) == (number >= 2)
        assert ("Pickup_Readiness_Evaluation" in prompt) == (number == 3)
        assert "password" not in prompt
    assert len(client.calls) == 9
    for request in client.calls:
        assert b64decode(request.headers["Authorization"].removeprefix("Basic ")) == b"reader:read-password"
    for stream in client.streams:
        stream.close.assert_called_once()


def test_launch_keeps_credentials_and_question_on_original_server(client):
    client.location = "https://other.invalid/graphtalker/35216/chat?private=details"
    assert gt.ask("What changed?", 3) == "Evidence from the graph — 750 meals."
    assert client.calls[-1].url == ORIGIN + "/graphtalker/35216/stream"


@pytest.mark.parametrize("location", ["", "/login", "/graphtalker/0", "/graphtalker/99999",
                                      "/graphtalker/35216/other"])
def test_invalid_launch_never_sends_question(client, location):
    client.location = location
    with pytest.raises(RuntimeError, match="instance address"):
        gt.ask("Why?", 1)
    assert len(client.calls) == 2


@pytest.mark.parametrize("stage, status", [("launch", 403), ("stream", 404), ("stream", 307)])
def test_http_error_is_specific_and_no_retry_or_redirect(client, stage, status):
    setattr(client, stage + "_status", status)
    client.events = "private provider details"
    with pytest.raises(RuntimeError, match=f"HTTP {status}") as error:
        gt.ask("Why?", 2)
    assert "private" not in str(error.value)
    assert len(client.calls) == (2 if stage == "launch" else 3)


@pytest.mark.parametrize("events, message", [
    ("event: error_msg\ndata: private error\n\n", "reported an error"),
    ('event: answer\ndata: {"text":"private partial answer"}\n\n', "completion event"),
    ('event: done\ndata: {"aborted":true}\n\n', "stopped"),
    ('event: done\ndata: {}\n\n', "without an answer"),
    ("event: answer\ndata: private invalid JSON\n\n", "response failed"),
    (requests.Timeout("private provider data"), "timed out"),
    (requests.ConnectionError("private provider data"), "question failed"),
])
def test_bad_response_never_exposes_details_or_resends(client, events, message):
    client.events = events
    with pytest.raises(RuntimeError, match=message) as error:
        gt.ask("What changed?", 3)
    assert "private" not in str(error.value)
    assert len(client.calls) == 3
    for stream in client.streams:
        stream.close.assert_called_once()


def test_parse_multiline_data_and_ignore_comments(client):
    client.events = (": heartbeat\r\n\r\nevent:answer\r\ndata: {\r\ndata: \"text\":\"yes\"}\r\n\r\n"
                     "event:done\r\ndata: {}\r\n\r\n")
    assert gt.ask("Why?", 1) == "yes"


def test_long_questions_send_heartbeat_only_until_finished(monkeypatch):
    event, beat = MagicMock(), MagicMock()
    beat.return_value.__enter__.return_value.status_code = 204
    event.wait.side_effect = [False, True]
    monkeypatch.setattr(gt, "Event", lambda: event)
    monkeypatch.setattr(requests, "post", beat)
    with gt._keep_alive(ORIGIN + "/graphtalker/35216", ("reader", "read-password")):
        pass
    event.set.assert_called_once()
    beat.assert_called_once_with(ORIGIN + "/graphtalker/35216/api/heartbeat",
                                 auth=("reader", "read-password"), timeout=(3, 5), allow_redirects=False)


@pytest.mark.parametrize("limit", [True, False, -4, 0, 101, "25", 25.5, None])
def test_invalid_limit_never_launches_or_bills(client, limit):
    with pytest.raises(ValueError, match="iterations"):
        gt.ask("What changed?", 3, max_iterations=limit)
    assert not client.calls


def test_named_round_takes_priority_over_selected_round(client):
    gt.ask("Why was Round 1 deferred?", 3)
    prompt = json.loads(client.calls[-1].body)["question"]
    assert "Meal_Matching_Inputs_Round_1" in prompt
    assert "Meal_Matching_Inputs_Round_3" not in prompt
    assert "Pickup_Readiness" not in prompt
    gt.ask("What changed since the previous round?", 3)
    prompt = json.loads(client.calls[-1].body)["question"]
    assert "Meal_Matching_Inputs_Round_3" in prompt
    assert "Meal_Matching_Inputs_Round_2" in prompt
    gt.ask("Compare Round 1 and Round 3", 2)
    prompt = json.loads(client.calls[-1].body)["question"]
    assert "Meal_Matching_Inputs_Round_1" in prompt and "Meal_Matching_Inputs_Round_3" in prompt


def test_user_can_continue_after_limit_then_start_fresh_on_same_instance(client):
    chats = gt.Conversations()
    client.events = EVENTS.replace("Evidence from the graph — 750 meals.",
                                   "Maximum iterations reached without completion")
    first = chats.ask("Why?", 1, max_iterations=15)
    assert first.limit_reached and first.iterations == 2
    assert sum(r.url.endswith("/stream") for r in client.calls) == 1
    client.events = EVENTS
    assert chats.heartbeat(first.conversation)
    second = chats.ask("Please finish", 1, max_iterations=35,
                       conversation=first.conversation, follow_up=True)
    assert not second.limit_reached and second.answer == "Evidence from the graph — 750 meals."
    assert second.conversation != first.conversation
    assert not chats.heartbeat(first.conversation)
    third = chats.ask("And now?", 3, conversation=second.conversation, follow_up=True)
    chats.ask("New question", 2, conversation=third.conversation, follow_up=False)
    streams = [json.loads(r.body) for r in client.calls if r.url.endswith("/stream")]
    assert [x["continue"] for x in streams] == [False, True, True, False]
    assert [x["maxIterations"] for x in streams] == [15, 35, 25, 25]
    assert sum(r.url == LAUNCH for r in client.calls) == 1
    assert sum(r.url.endswith("/catalogs") for r in client.calls) == 4
    assert "Meal_Matching_Inputs_Round_3" in streams[2]["question"]


def test_idle_timeout_and_lost_instances_do_not_silently_resubmit(client, monkeypatch):
    chats = gt.Conversations()
    clock = [0]
    monkeypatch.setattr(gt, "monotonic", lambda: clock[0])
    first = chats.ask("Why?", 1)
    clock[0] = gt.IDLE_SECONDS - 1
    assert chats.heartbeat(first.conversation)
    clock[0] += 2
    assert not chats.heartbeat(first.conversation)
    with pytest.raises(gt.ConversationExpired):
        chats.ask("More?", 2, conversation=first.conversation, follow_up=True)
    assert len(client.streams) == 1
    second = chats.ask("Why?", 2)
    client.heartbeat_status = 404
    assert not chats.heartbeat(second.conversation)
    with pytest.raises(gt.ConversationExpired):
        chats.ask("More?", 2, conversation=second.conversation, follow_up=True)
    assert len(client.streams) == 2
    third = chats.ask("Why?", 3)
    client.stream_status = 410
    with pytest.raises(gt.ConversationExpired):
        chats.ask("More?", 3, conversation=third.conversation, follow_up=True)
    assert len(client.streams) == 4 and not chats.heartbeat(third.conversation)


def test_no_followup_with_forged_replayed_or_different_account_handle(client, monkeypatch):
    chats = gt.Conversations()
    first = chats.ask("Why?", 1)
    for invalid in (None, "http://other.invalid/new", "not-a-handle"):
        assert not chats.heartbeat(invalid)
        with pytest.raises(gt.ConversationExpired):
            chats.ask("Other?", 1, conversation=invalid, follow_up=True)
    assert not gt.Conversations().heartbeat(first.conversation)
    second = chats.ask("More?", 1, conversation=first.conversation, follow_up=True)
    with pytest.raises(gt.ConversationExpired):
        chats.ask("Repeat?", 1, conversation=first.conversation, follow_up=True)
    monkeypatch.setenv("GRAPH_TALKER_USER", "other-reader")
    assert not chats.heartbeat(second.conversation)
    with pytest.raises(gt.ConversationExpired):
        chats.ask("More?", 1, conversation=second.conversation, follow_up=True)
    assert len(client.streams) == 2


def test_permission_rechecked_on_each_followup(client):
    chats = gt.Conversations()
    first = chats.ask("Why?", 1)
    client.catalogs[0]["writable"] = True
    with pytest.raises(RuntimeError, match="read-only"):
        chats.ask("Again?", 1, conversation=first.conversation, follow_up=True)
    assert len(client.streams) == 1
