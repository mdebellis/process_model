"""Exercise local and portable pages without a running database or model."""
import json

from lxml import html
import pytest

from meal_order_matching import ui


def model(src):
    return json.loads(html.fromstring(src).get_element_by_id("data").text)


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setenv("AGRAPH_HOST", "localhost")
    monkeypatch.setenv("AGRAPH_PROTOCOL", "http")
    monkeypatch.setenv("AGRAPH_REPOSITORY", "meal_order_matching")
    monkeypatch.setenv("AGRAPH_USER", "existing-login")
    monkeypatch.setenv("AGRAPH_PASSWORD", "existing-secret")
    monkeypatch.setenv("GRAPH_TALKER_USER", "question-login")
    monkeypatch.setenv("GRAPH_TALKER_PASSWORD", "question-secret")


def test_portable_snapshot_and_new_file_only(tmp_path, configured):
    path = tmp_path / "copies" / "demo.html"
    assert ui.main(["--export", str(path)]) == 0
    doc = path.read_text(encoding="utf-8")
    root = html.fromstring(doc)
    assert not root.xpath("//script[@src] | //link[@href] | //img[@src]")
    assert "existing-secret" not in doc and "question-secret" not in doc
    assert "localhost" not in doc
    state = model(doc)
    assert state["token"] is state["nativeUrl"] is None
    assert [r["eligible_capacity"] for r in state["rounds"]] == [750, 1050, 1000]
    assert state["rounds"][2]["readiness"]["ready_quantity"] == 900
    assert len(state["queries"]) == 7
    assert [q.splitlines()[0] for q in state["contextGraphs"]] == [
        f"# Meal order context through Round {n}" for n in (1, 2, 3)]
    assert ui.main(["--export", str(path)]) == 2
    assert path.read_text(encoding="utf-8") == doc


def test_no_automatic_repository_export(tmp_path):
    with pytest.raises(SystemExit):
        ui.main(["--agraph", "--export", str(tmp_path / "example.html")])


def test_graph_text_cannot_close_the_data_script():
    label = '</script><div id="fake-data">unexpected</div>'
    raw = ui.page({"name": label})
    assert label not in raw
    assert model(raw)["name"] == label


def test_local_replay_always_disables_direct_chat(configured):
    client = ui.create_app({}).test_client()
    page = client.get("/")
    assert page.status_code == 200
    assert page.headers["Cache-Control"] == "no-store"
    assert model(page.data)["token"] is None
    assert client.post("/api/ask", json={"question": "Why?", "round": 1}).status_code == 403
    assert client.get("/", headers={"Host": "invalid.invalid"}).status_code == 400


def test_agraph_without_dedicated_login_offers_only_handoff(configured, monkeypatch):
    monkeypatch.delenv("GRAPH_TALKER_USER")
    client = ui.create_app({}, agraph=True).test_client()
    state = model(client.get("/").data)
    assert state["token"] is None
    assert state["contextGraphs"] == ui.context_graph_queries()
    assert state["nativeUrl"].endswith("/repositories/meal_order_matching/graphtalker")
    assert client.post("/api/ask").status_code == 403


def test_agraph_question_requires_session_and_valid_request(configured, monkeypatch):
    client = ui.create_app({}, agraph=True).test_client()
    page = client.get("/").get_data(as_text=True)
    assert "existing-secret" not in page and "question-secret" not in page
    token = model(page)["token"]
    assert token
    headers = {"X-Meal-Session": token}
    question = {"question": "Which kitchens?", "round": 3}
    assert client.post("/api/ask", json=question).status_code == 403
    assert client.post("/api/ask", headers=headers, json=[]).status_code == 400
    assert client.post("/api/ask", headers=headers, json={"round": 1}).status_code == 400
    assert client.post("/api/ask", headers=headers, json=dict(question, round=4)).status_code == 400
    for bad in ({"maxIterations": 0}, {"maxIterations": "35"}, {"continue": "true"}, {"conversation": []}):
        assert client.post("/api/ask", headers=headers, json=question | bad).status_code == 400
    assert client.post("/api/heartbeat", json={}).status_code == 403
    assert client.post("/api/heartbeat", headers=headers, json={}).status_code == 410
    calls = []

    def answer(self, q, n, **options):
        calls.append(options)
        return ui.ui_graphtalker.Reply(f"Round {n} · {q}", 14, "handle")

    monkeypatch.setattr(ui.ui_graphtalker.Conversations, "ask", answer)
    assert client.post("/api/ask", headers=headers, json=question).json == {
        "answer": "Round 3 · Which kitchens?", "iterations": 14,
        "conversation": "handle", "limitReached": False}
    assert calls == [dict(max_iterations=25, conversation=None, follow_up=False)]
    followup = question | {"conversation": "handle", "continue": True, "maxIterations": 40}
    assert client.post("/api/ask", headers=headers, json=followup).status_code == 200
    assert calls[-1] == dict(max_iterations=40, conversation="handle", follow_up=True)
    monkeypatch.setattr(ui.ui_graphtalker.Conversations, "heartbeat", lambda self, h: h == "handle")
    assert client.post("/api/heartbeat", headers=headers, json={"conversation": "handle"}).status_code == 204

    def unavailable(*args, **options):
        if options["follow_up"]:
            raise ui.ui_graphtalker.ConversationExpired("Conversation expired.")
        raise RuntimeError("GraphTalker unavailable.")
    monkeypatch.setattr(ui.ui_graphtalker.Conversations, "ask", unavailable)
    failure = client.post("/api/ask", headers=headers, json=question)
    assert failure.status_code == 502 and failure.json["error"] == "GraphTalker unavailable."
    assert client.post("/api/ask", headers=headers, json=followup).status_code == 410
