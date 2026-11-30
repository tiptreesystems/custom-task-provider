"""The same provider as `provider.py`, built with the full SDK, `ProviderApp`.

Each difference from `provider.py` is one `ProviderApp` does not do for you:
- tasks are `TaskApp` classes, and one `ServiceApp` holds them, named `all-tasks`
  so the task URLs match `Provider`'s;
- arguments arrive as decoded JSON, unchecked, so each task converts and
  checks them itself (`checked`), with the error `Provider` gives;
- with no key passed, it reads `TASX_PROVIDER_API_KEY` for task calls and
  `TASX_REGISTRY_API_KEY` for search, and without them accepts every call, so
  the key is passed explicitly;
- search is LLM ranking unless `search_mode` says otherwise;
- `serve_app` serves the root and registry routes, search among them, only when
  asked (see `main.py`).

The full SDK also offers what `Provider` does not, such as
`ProviderAppSettings(allow_anonymous_calls=False)`, which refuses calls that
name no user, and several services; this example keeps the two versions alike.
"""

import json
from typing import Annotated, Any

from pydantic import Field, TypeAdapter, ValidationError
from tasx.enums import SearchMode
from tasx.exceptions import TasxUserError
from tasx.provider import ProviderApp, ProviderAppSettings, ServiceApp, TaskApp, call, launch

from notes_provider.config import Settings
from notes_provider.notes import NoteStore
from notes_provider.provider import (
    DESCRIPTION,
    NoteSaved,
    NotesFound,
    NotesReport,
    render_report,
    require_user_id,
    search,
)


# Declared once, so the bound the agent is shown is the one enforced.
Limit = Annotated[int, Field(gt=0)]


def checked(name: str, value: Any, annotation: Any) -> Any:
    """The argument converted to its declared type, as `Provider` does before a task runs."""
    try:
        return TypeAdapter(annotation).validate_json(json.dumps(value))
    except ValidationError as error:
        raise TasxUserError(f"Argument {name!r} is invalid: {error}") from error


def build_provider_app(settings: Settings) -> ProviderApp:
    provider = ProviderApp(
        name=settings.name,
        base_url=settings.base_url,
        description=DESCRIPTION,
        settings=ProviderAppSettings(
            authorization=settings.api_key.get_secret_value(),
            search_mode=SearchMode.CUSTOM,
            search=search,
        ),
    )
    service = ServiceApp(service_name="all-tasks", description=DESCRIPTION, provider=provider)
    store = NoteStore(settings.database_path)

    @service.task(categories=["notes", "add", "save", "jot", "remember", "remind", "reminder"])
    class AddNote(TaskApp):
        """Save a note for the user, such as a reminder, an idea, or something to remember."""

        @call
        async def entry(self, text: str) -> NoteSaved:
            """
            Args:
                text: The note to save, in the user's words.
            """
            text = checked("text", text, str)
            user_id = require_user_id(self.get_task_run_read().caller_id_key)
            return NoteSaved(note=store.add(user_id, text))

    @service.task(categories=["notes", "search", "find", "look", "recall"])
    class SearchNotes(TaskApp):
        """Search the user's saved notes for a word or phrase."""

        @call
        async def entry(self, query: str, limit: Limit = 10) -> NotesFound:
            """
            Args:
                query: A word or phrase the notes contain.
                limit: The most notes to return, newest first.
            """
            query = checked("query", query, str)
            limit = checked("limit", limit, Limit)
            user_id = require_user_id(self.get_task_run_read().caller_id_key)
            return NotesFound(notes=store.search(user_id, query, limit))

    @service.task(categories=["notes", "report", "summary", "summarize", "overview"])
    class GenerateReport(TaskApp):
        """Write a report of everything the user has noted about a topic."""

        @launch
        async def entry(self, topic: str) -> NotesReport:
            """
            Args:
                topic: The topic the report covers, such as a project or a person.
            """
            topic = checked("topic", topic, str)
            notes = store.search(require_user_id(self.get_task_run_read().caller_id_key), topic)
            await self.send_message_to_agent(
                f"Found {len(notes)} notes about {topic!r}; writing the report."
            )
            return NotesReport(
                topic=topic, note_count=len(notes), report=render_report(topic, notes)
            )

    return provider
