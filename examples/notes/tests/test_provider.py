from conftest import key_for, task_run

SEARCH = "/registry/providers/notes-provider/services/search"


def test_health_answers_without_a_key(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_a_wrong_key_is_rejected(client):
    response = client.post(
        "/all-tasks/add-note",
        json=task_run({"text": "hi"}),
        headers={"Authorization": "Bearer wrong-key"},
    )
    assert response.status_code == 403


def test_a_missing_key_is_rejected(client):
    response = client.post("/all-tasks/add-note", json=task_run({"text": "hi"}))
    assert response.status_code == 401


def test_search_rejects_a_wrong_or_missing_key(client):
    # tasx checks search's key in a different code path from task calls'.
    wrong = client.post(SEARCH, json={"search": "save a note"}, headers={"Authorization": "Bearer wrong-key"})
    missing = client.post(SEARCH, json={"search": "save a note"})
    assert (wrong.status_code, missing.status_code) == (403, 401)


def test_the_registry_describes_the_provider_under_its_name(client):
    response = client.get("/registry/providers/notes-provider", headers=key_for(None))
    assert response.status_code == 200
    assert "Personal notes" in response.json()["description"]


def test_search_finds_the_matching_task_without_an_llm_key(client):
    response = client.post(SEARCH, json={"search": "save a note"}, headers=key_for(None))
    assert response.status_code == 200
    assert response.json()[0]["name"] == "add-note"


def test_search_ranks_by_the_verb_the_query_uses(client):
    def first(query: str) -> str:
        return client.post(SEARCH, json={"search": query}, headers=key_for(None)).json()[0]["name"]

    assert first("find my note about the demo") == "search-notes"
    assert first("summarize my notes") == "generate-report"
    assert first("save a note") == "add-note"
    assert first("write a report") == "generate-report"
    assert first("search my note") == "search-notes"


def test_each_user_sees_only_their_own_notes(client):
    client.post("/all-tasks/add-note", json=task_run({"text": "Buy oat milk"}), headers=key_for("alice"))

    alice = client.post("/all-tasks/search-notes", json=task_run({"query": "milk"}), headers=key_for("alice"))
    bob = client.post("/all-tasks/search-notes", json=task_run({"query": "milk"}), headers=key_for("bob"))

    assert [note["text"] for note in alice.json()["results"]["notes"]] == ["Buy oat milk"]
    assert bob.json()["results"]["notes"] == []


def test_search_ignores_case_in_any_alphabet(client):
    client.post("/all-tasks/add-note", json=task_run({"text": "ÉCOLE on Monday"}), headers=key_for("alice"))

    found = client.post("/all-tasks/search-notes", json=task_run({"query": "école"}), headers=key_for("alice"))
    assert [note["text"] for note in found.json()["results"]["notes"]] == ["ÉCOLE on Monday"]


def test_a_plain_key_gets_a_message_asking_for_a_personal_key(client):
    response = client.post("/all-tasks/add-note", json=task_run({"text": "hi"}), headers=key_for(None))
    assert response.json()["task_run_status"] == "failed"
    assert "<api_key>~<your-id>" in response.json()["status_message"]


def test_an_empty_user_id_gets_the_same_message(client):
    response = client.post("/all-tasks/add-note", json=task_run({"text": "hi"}), headers=key_for(""))
    assert response.json()["task_run_status"] == "failed"
    assert "<api_key>~<your-id>" in response.json()["status_message"]


def test_a_search_limit_below_one_is_refused(client):
    response = client.post(
        "/all-tasks/search-notes", json=task_run({"query": "milk", "limit": -1}), headers=key_for("alice")
    )
    assert response.json()["task_run_status"] == "failed"
    assert "Argument 'limit' is invalid" in response.json()["status_message"]


def test_arguments_are_converted_to_their_types_or_refused(client):
    found = client.post(
        "/all-tasks/search-notes", json=task_run({"query": "milk", "limit": "5"}), headers=key_for("alice")
    )
    refused = client.post("/all-tasks/add-note", json=task_run({"text": 123}), headers=key_for("alice"))

    assert found.json()["task_run_status"] == "success"
    assert "Argument 'text' is invalid" in refused.json()["status_message"]


def test_a_refused_note_is_not_saved(client):
    client.post("/all-tasks/add-note", json=task_run({"text": 123}), headers=key_for("alice"))

    saved = client.post("/all-tasks/search-notes", json=task_run({"query": "123"}), headers=key_for("alice"))
    assert saved.json()["results"]["notes"] == []


def test_a_report_runs_in_the_background_and_reaches_the_runner(client, runner):
    client.post("/all-tasks/add-note", json=task_run({"text": "Atlas demo on Friday"}), headers=key_for("alice"))

    response = client.post("/all-tasks/generate-report", json=task_run({"topic": "Atlas"}), headers=key_for("alice"))

    assert response.json()["task_run_status"] == "running"
    kinds = [kind for kind, _ in runner]
    assert kinds == ["message", "result"]
    report = runner[1][1]
    assert report["note_count"] == 1
    assert "Atlas demo on Friday" in report["report"]
