# custom-provider

## Quickstart

### 1. Fork the repository
This repository is designed as a template. 

### 2. Install Dependencies

Run the following command to install the required dependencies:
```bash
pip install tasc-common tasx
```
You might need to install additional dependencies depending on the tasks you implement. 

### 3. Optional: Configure ngrok
If you are running this on a server that is accessible via the internet, you can skip this step.

If you are running the server locally and your machine is not accessible via the internet, you will need to use a service like [ngrok](https://ngrok.com/) to make your server accessible to the remote agent. Ngrok is free for personal use.

It's highly recommended that you use a static domain as opposed to an ephemeral domain so that you don't have to change the URL every time you restart ngrok. Each ngrok account comes with a free static domain. You can set up a static domain by following the instructions in the [ngrok documentation](https://ngrok.com/docs/getting-started/). Once you do, you will have a domain URL that looks like `https://slug-goes-here.ngrok-free.app`.

### 4. Spin up

If you are using ngrok, you should start ngrok with the following command:

```bash
ngrok http --url=https://slug-goes-here.ngrok-free.app 4910
```

If you're not using ngrok, you can skip this step.

Now, from the repo root, run the following to start the server:
```bash
OPENAI_API_KEY=sk-... TASX_PROVIDER_SECRET="any-secret-you-like" TASX_PROVIDER_BASE_URL="https://slug-goes-here.ngrok-free.app" python main.py
```

If you're not using ngrok, you can set `TASX_PROVIDER_BASE_URL` to your server's public URL.

### 5. Test the server

You can test the server by running the following command:

```bash
curl -H "Authorization: Bearer any-secret-you-like" https://slug-goes-here.ngrok-free.app
```

Of course, you will need to replace the URL (`https://slug-goes-here.ngrok-free.app`) to your own static ngrok URL or your server's URL.

To check if the task search functionality is working, you can run the following command:

```bash
curl -X POST \
  https://slug-goes-here.ngrok-free.app/registry/providers/personal/services/search \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer any-secret-you-like" \
  -d '{"search": "notes"}'
```  