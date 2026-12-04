# Kado Model Provider Plugin for Dify

[Kado](https://kado.so) is an ad-subsidized, OpenAI-compatible LLM gateway built for end-user applications (consumer chat, Q&A, search, and product assistants).

- **Permanent $0 free tier** with no credit card required
- **128K context window** on `kado` and `kado-overflow`
- **Per-user scaling limits** — Dify's end-user ID is forwarded automatically

## Setup

1. Install this plugin in Dify (via the Dify Marketplace or **Install from GitHub**).
2. Create a Kado API key at [kado.so](https://kado.so).
3. In Dify, go to **Settings → Model Providers → Kado**, paste your `KADO_API_KEY`, and save.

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
