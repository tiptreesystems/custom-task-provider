<p align="center">
  <img src="assets/banner.svg" alt="Custom Task Providers — Give Althea new tasks with a few lines of Python" width="100%" />
</p>
<p align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&amp;logoColor=white" alt="Python 3.12" /></a>
  <a href="https://pypi.org/project/tasx/"><img src="https://img.shields.io/badge/built%20on-tasx-638B8D" alt="Built on tasx" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2F6D70.svg" alt="MIT license" /></a>
</p>

# Custom Task Providers

A task provider is a small web service whose tasks [Althea](https://althea.tiptreesystems.com)'s agent can find and run for you. Run the provider, add it in Althea, and the agent can use its tasks.

`tasx` offers two ways to build one:

| | `Provider` | `ProviderApp` |
|---|---|---|
| What it is | The quickstart: each task is a decorated function. | The full SDK `Provider` is built on: services and tasks are classes. |
| Use it for | Most providers. | Several services, task options such as result hints, separate provider and registry keys, or refusing calls without a user id. |
| Example | [`provider.py`](provider.py), below; [`examples/notes/`](examples/notes/) | [`examples/notes/`](examples/notes/), the same provider as `ProviderApp` |

Both work the same way:

- **Tasks.** A task has a name, a description the agent reads, typed arguments the agent fills in, and categories: other words users say for it, which help search find it (a function's docstring, parameters and `@provider.task(categories=[...])` with `Provider`; a `TaskApp` class and `@service.task(categories=[...])` with `ProviderApp`).
- **Search.** Althea's agent finds tasks by searching your provider, in one of three modes: lexical, matching words in each task's name, description and categories, and in its service's description, which for a `Provider` is the provider's (`Provider`'s default); semantic, ranking with an LLM (`ProviderApp`'s default); or custom, [your own search function](https://docs.tiptreesystems.com/custom-providers#how-althea-finds-your-tasks) (`Provider`'s default when you pass one).
- **Background tasks.** Long work can run in the background: the agent gets "running" at once and the result when the task finishes (`background=True` with `Provider`, `@launch` with `ProviderApp`).
- **Authentication.** Althea sends the key you entered with every task call and search (`Authorization: Bearer <key>`), and tasx refuses any other call before a task runs; only `/health` and the API docs (`/docs`, `/redoc`, `/openapi.json`) are open. (`Provider` takes the key from `api_key=` or `TASX_PROVIDER_API_KEY` and refuses to start without one; `ProviderApp` given none reads `TASX_PROVIDER_API_KEY` for task calls and `TASX_REGISTRY_API_KEY` for search, and without them accepts every call.)
- **Users.** Users who connect with `<key>~<their-id>` reach a task as a caller id (`context.caller_id` with `Provider`, `get_task_run_read().caller_id_key` with `ProviderApp`), so a provider can keep each user's data apart (see [`examples/notes/`](examples/notes/)).

[`provider.py`](provider.py), shortened, is a whole `Provider`:

```python
from tasx.provider import Provider

provider = Provider("hello", description="Greets people by name.")

@provider.task
async def say_hello(name: str) -> dict:
    """Say hello to someone by name.

    Args:
        name: The person to greet.
    """
    return {"greeting": f"Hello, {name}!"}

provider.run()
```

Ask Althea to "say hello to Ada", and its agent finds `say-hello` and calls it with `name="Ada"`.

To have a coding agent build one, point Codex or Claude Code at [`AGENTS.md`](AGENTS.md) and say what the provider should do.

[Install](#1-install) · [Public URL](#2-get-a-public-url-and-a-key) · [Run](#3-run) · [Connect](#4-connect-it-in-althea) · [Make it yours](#5-make-it-yours) · [Troubleshooting](#troubleshooting)

## What's in this repository

| Start from | What it shows |
|---|---|
| [`provider.py`](provider.py) | The smallest provider: one task, about 30 lines. Start here. |
| [`examples/notes/`](examples/notes/) | A complete provider, written with both `Provider` and `ProviderApp`: per-user data, a background task, its own search, storage, tests, a smoke check and Docker. |

## 1. Install

You need Git and Python 3.12. Providers are built on `tasx` and `tasc-common` from PyPI.

On Windows, create the venv with `py -3.12 -m venv .venv`, use `.venv\Scripts\python` wherever this file says `.venv/bin/python`, and set a variable with `$env:NAME = "value"` instead of `export NAME=value`.

```bash
git clone https://github.com/tiptreesystems/custom-task-provider.git
cd custom-task-provider
python3.12 -m venv .venv
.venv/bin/python -m pip install "tasx>=0.0.6" "tasc-common>=0.0.8"
```

## 2. Get a public URL and a key

Althea calls your provider over the internet, so it needs a URL that reaches it:

- **A server with a public address:** an `https://` URL from a reverse proxy in front of port 4910. `http://<server-address>:4910`, with port 4910 open, also works but sends your key unencrypted with every call.
- **Your own machine:** an [ngrok](https://ngrok.com/docs/start) tunnel. Every account gets one free dev domain, listed under [Domains](https://ngrok.com/docs/gateway/domains); the URL is `https://<your-dev-domain>`.

Make an API key and keep it; you will paste it into Althea:

```bash
.venv/bin/python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## 3. Run

```bash
export TASX_PROVIDER_BASE_URL=<your URL>
export TASX_PROVIDER_API_KEY=<your key>
.venv/bin/python provider.py
```

The starter listens only on 127.0.0.1, which is enough behind a reverse proxy on the same machine. To serve port 4910 directly, change `host` at the bottom of `provider.py` to `0.0.0.0`.

With ngrok, in a second terminal:

```bash
ngrok config add-authtoken <your authtoken>   # once
ngrok http 4910 --url <your URL>
```

## 4. Connect it in Althea

Check that Althea will find the task by searching it the way Althea does; the reply should list `say-hello`:

```bash
curl -X POST "<your URL>/registry/providers/hello/services/search" \
  -H "Authorization: Bearer <your key>" -H "Content-Type: application/json" \
  -d '{"search": "say hello"}'
```

In Althea, open Settings → Task providers, choose Add, and paste:

```json
{
  "name": "hello",
  "base_url": "<your URL>",
  "api_key": "<your key>"
}
```

The provider should show Online. Then ask Althea to "say hello to Ada".

## 5. Make it yours

Rename the provider and task in `provider.py` and write what your task does. `AGENTS.md` lists the rules a task must follow. When you need to know which user is calling, run work in the background, store data or deploy with Docker, copy from `examples/notes/`. The [custom task provider guide](https://docs.tiptreesystems.com/custom-providers) covers `Provider` and the full SDK it is built on, `ProviderApp`.

## Troubleshooting

| Symptom | Cause |
|---|---|
| Offline in Althea | `base_url` is not reachable from the internet, or the provider is not running. |
| Online, but Althea never finds the tasks | `name` in Althea differs from the provider's name, or `api_key` differs from its key (`TASX_PROVIDER_API_KEY` for a `Provider`). |
| A request to the provider gets 401 or 403 | It sent no `Authorization: Bearer <key>` header (401) or a different key (403). |
| Tasks are found, but every call fails | The provider's `base_url` (`TASX_PROVIDER_BASE_URL` for a `Provider`) is not the public URL. |
| Claude Code ignores `AGENTS.md` | A `CLAUDE.md` or `CLAUDE.local.md` here or in a parent directory takes its place; Claude Code reads `AGENTS.md` natively only without them (v2.1.277 and later). |

## License

[MIT](LICENSE) © Tiptree Advanced Systems Corporation.
