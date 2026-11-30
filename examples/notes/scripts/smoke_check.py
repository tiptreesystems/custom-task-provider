"""Check a running provider the way Althea reaches it: `python -m scripts.smoke_check`.

Uses the same settings as the provider (`.env` or `NOTES_PROVIDER_*`) and calls
`NOTES_PROVIDER_BASE_URL`, so run it against the public URL to test what Althea
sees. Saves one note for the user id `smoke-check` each run. When every check passes, it
prints the configuration to paste into Althea, with a placeholder for the API key.
"""

import http.client
import json
import secrets
import sys
import urllib.error
import urllib.request

from notes_provider.config import Settings

SMOKE_USER_ID = "smoke-check"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Report a redirect as its own status: following it would send the API key to another URL."""

    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(_NoRedirect)


def request(
    settings: Settings,
    method: str,
    path: str,
    body: dict | None = None,
    user_id: str | None = None,
    with_key: bool = True,
):
    headers = {"Content-Type": "application/json"}
    if with_key:
        api_key = settings.api_key.get_secret_value()
        token = api_key if user_id is None else f"{api_key}~{user_id}"
        headers["Authorization"] = f"Bearer {token}"
    http_request = urllib.request.Request(
        settings.base_url + path,
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers=headers,
    )
    try:
        with OPENER.open(http_request, timeout=30) as response:
            status, text = response.status, response.read().decode(errors="replace")
    except urllib.error.HTTPError as error:
        error.close()
        return error.code, None
    except (OSError, http.client.HTTPException):
        return None, None
    try:
        return status, json.loads(text)
    except (ValueError, RecursionError):
        # Not JSON, or JSON nested too deeply to parse.
        return status, None


def task_results(status: int | None, body) -> dict:
    """The results of a task that succeeded, else an empty dict.

    Everything read from a response is checked for its shape first, so a broken
    provider or a proxy's page fails a check instead of crashing the script.
    """
    if status == 200 and isinstance(body, dict) and body.get("task_run_status") == "success":
        results = body.get("results")
        if isinstance(results, dict):
            return results
    return {}


def note_id(note) -> int | None:
    """A note's id, if the note has the shape the provider returns."""
    if isinstance(note, dict) and type(note.get("id")) is int:
        return note["id"]
    return None


def task_run(arguments: dict) -> dict:
    return {
        "id": "trn_smoke_check",
        "agent_id": "agt_smoke_check",
        "agent_session_id": "ses_smoke_check",
        "task_address": "smoke-check",
        "arguments": arguments,
        "created_at": 0.0,
        "updated_at": 0.0,
        "status": "pending",
        "state": None,
        "task_messages": [],
    }


def main() -> int:
    settings = Settings()
    registry = f"/registry/providers/{settings.name}"
    checks = []

    # Althea checks /health without the key, so this does too.
    status, body = request(settings, "GET", "/health", with_key=False)
    checks.append(("health answers", status == 200 and body == {"status": "ok"}, status))

    status, body = request(settings, "GET", registry)
    checks.append((
        f"registry answers as {settings.name!r}",
        status == 200 and isinstance(body, dict) and body.get("name") == settings.name,
        status,
    ))
    # Althea calls tasks at the base_url the provider was started with, not the one in .env.
    checks.append((
        f"provider was started with base_url {settings.base_url!r}",
        status == 200 and isinstance(body, dict) and body.get("base_url") == settings.base_url,
        status,
    ))

    status, body = request(settings, "POST", f"{registry}/services/search", {"search": "save a note"})
    names = [task.get("name") for task in body if isinstance(task, dict)] if status == 200 and isinstance(body, list) else []
    checks.append(("search finds add-note", "add-note" in names, status))

    # A word no earlier run used, so an earlier run's note cannot pass the search check.
    token = f"smoke{secrets.token_hex(6)}"
    status, body = request(settings, "POST", "/all-tasks/add-note", task_run({"text": f"smoke check {token}"}), SMOKE_USER_ID)
    saved_id = note_id(task_results(status, body).get("note"))
    checks.append(("add-note saves a note", saved_id is not None, status))

    status, body = request(settings, "POST", "/all-tasks/search-notes", task_run({"query": token}), SMOKE_USER_ID)
    notes = task_results(status, body).get("notes")
    found_ids = [note_id(note) for note in notes] if isinstance(notes, list) else []
    checks.append(("search-notes finds that note", saved_id is not None and saved_id in found_ids, status))

    # Response bodies can contain credentials echoed by a server or proxy.
    for name, passed, status in checks:
        if passed:
            print(f"ok   {name}")
        else:
            detail = f"HTTP {status}" if status is not None else "no HTTP response"
            print(f"FAIL {name}: {detail}")
    if not all(passed for _, passed, _ in checks):
        return 1

    print("\nIn Althea, add this provider, replacing <NOTES_PROVIDER_API_KEY> with the provider's key and <your-id> with an id of your choice:")
    althea_config = {
        "name": settings.name,
        "base_url": settings.base_url,
        "api_key": "<NOTES_PROVIDER_API_KEY>~<your-id>",
    }
    print(json.dumps(althea_config, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
