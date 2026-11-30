# Task provider template

This repository holds TASX task providers: HTTP services whose tasks Althea's agent can find and run. `README.md` covers installing, running and connecting one; this file covers changing one; [the custom task provider guide](https://docs.tiptreesystems.com/custom-providers) covers `Provider` and the full SDK it is built on, `ProviderApp`.

## Layout

| Path | Owns |
|---|---|
| `provider.py` | The minimal provider: one task, URL and key from `TASX_PROVIDER_*` variables. Build a new provider from here. |
| `examples/notes/` | A complete provider to copy patterns from, as `Provider` (`notes_provider/provider.py`) and as `ProviderApp` (`notes_provider/provider_app.py`); its `README.md` lists what each file shows. |

## How Althea uses a provider

1. The user enters `{"name", "base_url", "api_key"}` in Althea. Althea shows the provider Online when `GET {base_url}/health` answers.
2. The agent sees the provider's description (`description=...`) and searches its tasks with `POST /registry/providers/{name}/services/search`. A `Provider`'s default search counts the exact words a query shares with each task's name, the description in its docstring (not `Args:`) and `categories`, and with the provider's description; "note" does not match "notes". It runs whenever the agent looks for tasks, so it must stay cheap.
3. To run a task, Althea posts to `{base_url}/{service}/{task}` (`/all-tasks/{task}` for a `Provider`) with `Authorization: Bearer <api_key>`, using the `base_url` the provider was started with, not the one the user entered.
4. A task answers in the same request. A background task (`background=True` with `Provider`) answers "running" at once, and tasx sends its result to Althea when it finishes.

## Adding a task to a `Provider`

1. Write a function decorated with `@provider.task`, with a docstring saying what it does in the words a user would use. Put other words users say for it in `@provider.task(categories=[...])`.
2. Pass `background=True` for work that takes longer than a minute.
3. Type every argument and document each under `Args:` in the docstring; these become the schema the agent fills in. Arguments arrive converted to their types and checked against them, including constraints such as `Annotated[int, Field(gt=0)]`.
4. Return a pydantic model or a dict of JSON values; any other value reaches the agent as `{"result": value}`.
5. Add a test that calls it over HTTP, as `examples/notes/tests/test_provider.py` does.

The task's URL name is its function name in kebab case: `say_hello` is `/all-tasks/say-hello`.

## Rules

- A `Provider` task that takes a `TaskContext` is `async def`; a plain `def` task runs in a thread.
- Every task has a docstring; `Provider` refuses one without.
- Raise `TasxUserError` for anything the user should read. Any other exception reaches the user as "An internal error occurred".
- To know which user is calling a `Provider` task, declare a `context: TaskContext` parameter and read `context.caller_id`, as `examples/notes/notes_provider/provider.py` does; `examples/notes/README.md` explains the personal key it comes from and its limits. Never take a user id from task arguments, which the agent writes.
- Keep `Provider`'s default lexical search unless you pay for an LLM call per search; `ProviderApp` defaults to LLM search.
- To rank tasks your own way, pass a function as `Provider(search=...)`; [the guide](https://docs.tiptreesystems.com/custom-providers#how-althea-finds-your-tasks) lists the task records it receives and shows an example.
- Secrets live in the environment or `.env`, never in code.

## Verifying a change

- The minimal provider: start it and run the search check in `README.md` step 4; the reply should list your task.
- The notes example, from `examples/notes/`: `pytest` covers every task through HTTP, with Althea's runner replaced by the `runner` fixture; `python -m scripts.smoke_check` checks a running provider through its public URL.
