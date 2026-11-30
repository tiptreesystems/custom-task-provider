"""The provider and its tasks."""

import re
from typing import Annotated

from pydantic import BaseModel, Field
from tasx.exceptions import TasxUserError
from tasx.provider import Provider, TaskContext
from tasx.provider.utils import lexical_search_task_ids

from notes_provider.config import Settings
from notes_provider.notes import Note, NoteStore

# Althea shows this to the agent for every connected provider.
DESCRIPTION = (
    "Personal notes for the calling user: save a note, search saved notes, "
    "and generate a report of the notes on a topic."
)


class NoteSaved(BaseModel):
    note: Note


class NotesFound(BaseModel):
    notes: list[Note]


class NotesReport(BaseModel):
    topic: str
    note_count: int
    report: str


def require_user_id(caller_id: str | None) -> str:
    """The user half of the composite `<api_key>~<user_id>` key the user entered in Althea."""
    # `<api_key>~` with nothing after the `~` arrives as an empty id.
    if not caller_id:
        raise TasxUserError(
            "This provider keeps notes per user. In Althea's provider settings, "
            "set api_key to your personal key, of the form <api_key>~<your-id>."
        )
    return caller_id


def search(query: str, tasks: list[dict]) -> list[str]:
    """Rank first the tasks whose categories the query names, then by the built-in lexical search.

    The built-in search weighs a task's name most, so "find my note" would rank
    `add-note` first; the categories hold the words that tell these tasks apart,
    so each such word belongs to one task only ("notes" ties all three).
    """
    words = set(re.findall(r"\w+", query.lower()))
    hits = {task["id"]: len(words & {category.lower() for category in task["categories"]}) for task in tasks}
    lexical_rank = {task_id: rank for rank, task_id in enumerate(lexical_search_task_ids(tasks, query))}
    found = [task_id for task_id in hits if hits[task_id] > 0 or task_id in lexical_rank]
    return sorted(found, key=lambda task_id: (-hits[task_id], lexical_rank.get(task_id, len(lexical_rank))))


def build_provider(settings: Settings) -> Provider:
    provider = Provider(
        settings.name,
        description=DESCRIPTION,
        base_url=settings.base_url,
        api_key=settings.api_key.get_secret_value(),
        search=search,
    )
    store = NoteStore(settings.database_path)

    @provider.task(categories=["notes", "add", "save", "jot", "remember", "remind", "reminder"])
    async def add_note(text: str, context: TaskContext) -> NoteSaved:
        """Save a note for the user, such as a reminder, an idea, or something to remember.

        Args:
            text: The note to save, in the user's words.
        """
        return NoteSaved(note=store.add(require_user_id(context.caller_id), text))

    @provider.task(categories=["notes", "search", "find", "look", "recall"])
    async def search_notes(
        query: str, context: TaskContext, limit: Annotated[int, Field(gt=0)] = 10
    ) -> NotesFound:
        """Search the user's saved notes for a word or phrase.

        Args:
            query: A word or phrase the notes contain.
            limit: The most notes to return, newest first.
        """
        return NotesFound(notes=store.search(require_user_id(context.caller_id), query, limit))

    @provider.task(background=True, categories=["notes", "report", "summary", "summarize", "overview"])
    async def generate_report(topic: str, context: TaskContext) -> NotesReport:
        """Write a report of everything the user has noted about a topic.

        Args:
            topic: The topic the report covers, such as a project or a person.
        """
        notes = store.search(require_user_id(context.caller_id), topic)
        await context.send_message_to_agent(
            f"Found {len(notes)} notes about {topic!r}; writing the report."
        )
        return NotesReport(
            topic=topic, note_count=len(notes), report=render_report(topic, notes)
        )

    return provider


def render_report(topic: str, notes: list[Note]) -> str:
    if not notes:
        return f"# {topic}\n\nNo notes mention {topic}."
    lines = [f"# {topic}", ""]
    lines += [f"- {note.created_at[:10]}: {note.text}" for note in reversed(notes)]
    return "\n".join(lines)
