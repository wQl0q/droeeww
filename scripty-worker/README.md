# Scripty Worker

Cloudflare Worker backend for the ScriptRunner Scripty chat. It uses Cloudflare Workers AI with Qwen 3.8 27B.

## What it does

- Accepts chat messages at `POST /chat`.
- Calls `@cf/qwen/qwen3.8-27b` through the Workers AI binding.
- Returns JSON: `{ "reply": "..." }`.
- Provides `GET /health` for a simple health check.
- Limits request size, message count, and message length.
- Adds a best-effort rate limit of 6 requests per minute per IP.
- Does not store chat messages on the Worker.

The per-IP limiter is approximate and can affect people sharing the same network. It is an initial beta safeguard, not a complete authentication or anti-abuse system. Before a public launch, add proper user authentication and per-account quotas.

## Deploy

1. Use a Cloudflare account with Workers AI access. If account setup or billing details are required, have a parent or guardian manage that step.
2. Install Node.js on a development computer.
3. From this folder, install Wrangler: `npm install --save-dev wrangler`.
4. Sign in: `npx wrangler login`.
5. Deploy: `npx wrangler deploy`.
6. Copy the deployed Worker HTTPS URL, for example `https://scriptrunner-scripty.<your-subdomain>.workers.dev`.
7. In ScriptRunner, open the Scripty tab, tap **Настройки**, and paste the Worker URL.

The Worker uses the Workers AI binding configured in `wrangler.toml`; no model API key is embedded in the Android app.

## Free usage

Workers AI currently has a daily free Neurons allocation. Usage above the free allocation requires a paid Workers plan and is billed according to Cloudflare's current pricing. On the Free plan, requests stop when the included limit is reached. Check the current limits before making Scripty public:

- https://developers.cloudflare.com/workers-ai/platform/pricing/
- https://developers.cloudflare.com/workers-ai/models/qwen3.8-27b/

## Privacy

The Android app stores chat history locally in app preferences. The text of recent chat messages is sent to the configured Worker when the user sends a message. The current first version does not automatically attach project files or source code. Do not send passwords, personal information, API keys, or other secrets.
