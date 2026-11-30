# Notes provider

A complete task provider that keeps personal notes. Each Althea user gets their own notes, and Althea can save, search and summarize them. Compared with the starter `provider.py`, it adds:

- the calling user's identity, from a personal key (`notes_provider/provider.py`, `require_user_id`)
- a background task that reports progress and its result (`generate_report`)
- its own search, which ranks tasks by the categories a query names before the built-in word matching (`notes_provider/provider.py`, `search`)
- storage in SQLite (`notes_provider/notes.py`)
- settings that refuse to start without a URL and key (`notes_provider/config.py`)
- tests through HTTP, a smoke check against the running provider, and Docker

## Two versions

The provider is written twice, once with each of `tasx`'s two ways to build one. Both serve the same tasks at the same URLs, and every test runs against both.

| File | Built with |
|---|---|
| `notes_provider/provider.py` | `Provider`, the quickstart |
| `notes_provider/provider_app.py` | `ProviderApp`, the full SDK; the top of the file lists what it does differently |

Start from `provider.py` unless you need what only `ProviderApp` offers, such as several services or refusing calls without a user id. Storage, settings, the smoke check and Docker are shared.

Run every command below from this directory. On Windows, use `..\..\.venv\Scripts\python` wherever it says `../../.venv/bin/python`.

## 1. Install

Install the repository first (root `README.md`, step 1), then this example's extras, and run its tests:

```bash
../../.venv/bin/python -m pip install -r requirements.txt pytest
../../.venv/bin/python -m pytest
```

## 2. Get a public URL

Althea calls your provider over the internet, so it needs a URL that reaches it. Pick one:

- **A server with a public address.** An `https://` URL from a reverse proxy in front of port 4910. `http://<server-address>:4910`, with port 4910 open, also works but sends your key unencrypted with every call.
- **Your own machine, through ngrok.** [Sign up](https://ngrok.com/docs/start), install the agent, and copy your authtoken. Every account gets one free dev domain, listed in the dashboard under [Domains](https://ngrok.com/docs/gateway/domains); the URL is `https://<your-dev-domain>`.

## 3. Configure

```bash
cp .env.example .env
```

Fill in `NOTES_PROVIDER_BASE_URL` with the URL from step 2 and `NOTES_PROVIDER_API_KEY` with a long random secret (`.env.example` shows how to make one). For your case, also uncomment:

- port 4910 served directly on a public server: `NOTES_PROVIDER_HOST=0.0.0.0` without Docker, `NOTES_PROVIDER_HOST_BIND=0.0.0.0` with Docker
- ngrok in Docker: `NGROK_AUTHTOKEN`

## 4. Start

| | With Docker | Without Docker |
|---|---|---|
| Public server | `docker compose up --build -d` | `../../.venv/bin/python -m notes_provider.main` |
| ngrok | `docker compose --profile ngrok up --build -d` | the line above, plus in a second terminal: `ngrok config add-authtoken <your authtoken>` (once), then `ngrok http 4910 --url <NOTES_PROVIDER_BASE_URL>` |

These start the `Provider` version; without Docker, add `provider-app` to the command (`-m notes_provider.main provider-app`) to start the `ProviderApp` version instead. With Docker, notes are kept in the `notes-data` volume. For running ngrok yourself, see [ngrok with Docker](https://ngrok.com/docs/using-ngrok-with/docker/).

## 5. Check it from outside

```bash
../../.venv/bin/python -m scripts.smoke_check
```

It calls the provider through its public URL, the way Althea will. Every line should start with `ok`; it then prints the configuration to paste into Althea, with a placeholder for the key.

## 6. Connect it in Althea

In Althea, open Settings → Task providers, choose Add, and paste the configuration from step 5:

```json
{
  "name": "notes-provider",
  "base_url": "<NOTES_PROVIDER_BASE_URL>",
  "api_key": "<NOTES_PROVIDER_API_KEY>~<your-id>"
}
```

Replace `<NOTES_PROVIDER_API_KEY>` with the provider's key and `<your-id>` with any id you choose for yourself, such as `alice`. The provider keeps each id's notes apart; give each person who connects their own id. The id is not a password: anyone who has `NOTES_PROVIDER_API_KEY` can use any id, so share the key only with people you trust with each other's notes.

The provider should show Online. Then ask Althea something like "save a note that the demo is on Friday", and later "what did I note about the demo?".

## Troubleshooting

| Symptom | Cause |
|---|---|
| The smoke check says `no HTTP response` | The provider is not running, ngrok is not running, or the URL or port is wrong. |
| Offline in Althea | Same as above: run the smoke check. |
| Docker says `dependency failed to start: ... is unhealthy` | The provider exits at startup, usually over a missing or invalid value in `.env`; `docker compose logs notes-provider` shows which. |
| The smoke check fails `provider was started with base_url` while `registry answers` passes | The running provider was started with a different `NOTES_PROVIDER_BASE_URL`; start it again with the step 4 command. |
| Online, but Althea never finds the tasks | If the smoke check passes, the `name` in Althea differs from `NOTES_PROVIDER_NAME`, or the part of `api_key` before `~` differs from `NOTES_PROVIDER_API_KEY`. |
| "This provider keeps notes per user" | The `api_key` in Althea has no `~<your-id>` part. |
