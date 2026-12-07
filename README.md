# Kado Model Provider Plugin for Dify

[Kado](https://kado.so) is an advertising-funded, OpenAI-compatible LLM gateway built for end-user applications (consumer chat, Q&A, search, and product assistants).

## Plugin Capabilities (Beyond Plain OpenAI-Compatible Forwarding)

- **Automatic `kado` → `kado-overflow` fallback & 429 resilience:** When enabled in provider settings, HTTP `429` / fair-use limit responses on `kado` automatically retry on `kado-overflow` and surface structured `Retry-After` guidance when limits are exhausted.
- **Optional inline overflow notifications:** Toggle **Inline Notice on Overflow / 429 Details** in provider settings to append a notice in Dify's response stream when a turn falls back to `kado-overflow` and enrich `429` errors with `safety_identifier` tips.
- **Pool routing:** Configure an optional **Pool Slug** in provider settings to route requests to `https://api.kado.so/p/<pool>/v1`.
- **Per-user `safety_identifier` & locality `metadata`:** Forwards Dify's end-user `user` ID (or an explicit `safety_identifier_override` parameter) so rate limits scale per user, plus optional `country` / `region` metadata for localized answers and web search.
- **Built-in web search control:** Per-model `enable_web_search` toggle (`x-kado-web-search: off` when disabled).

## Setup

1. Install this plugin in Dify (via the Dify Marketplace or **Install from GitHub**).
2. Create a Kado API key at [kado.so](https://kado.so).
3. In Dify, go to **Settings → Model Providers → Kado**, paste your `KADO_API_KEY`, configure optional pool / fallback / notification settings, and save.

## Connection Requirements

- Outbound HTTPS access to `https://api.kado.so/v1` (or your configured custom endpoint).
- A valid Kado API key (`KADO_API_KEY`).

## Models

| Model ID | Context Window | Pricing |
| :--- | :--- | :--- |
| `kado` | 128K | $0.00 |
| `kado-overflow` | 128K | $0.00 |

You can also add any BYOK/custom model ID configured in your Kado workspace.

## Resources

- [Source Repository](https://github.com/kado-so/dify-plugin)
- [Kado LLM Docs](https://kado.so/docs/products/llm)
- [Privacy & Data Retention](https://kado.so/docs/data-retention-and-privacy)
