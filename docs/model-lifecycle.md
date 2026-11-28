# Model Lifecycle

The RAG chat depends on two hosted models. Providers retire models and API versions, and newer ones are often cheaper
and better, so this file is reviewed on a schedule. `.github/workflows/model-review.yml` reads the date below. Once it
has passed, every push and PR gets a warning, and the monthly run fails, so GitHub emails you.

Next review: 2027-02-28

## Current models

| Role | Setting (Azure app setting) | Code default | Where |
|---|---|---|---|
| Chat LLM | `CLAUDE_MODEL` | `claude-sonnet-5-5` | `rag/llm.py` |
| Refusal fallback | `CLAUDE_FALLBACK_MODEL` (empty = off) | `claude-sonnet-5` | `rag/llm.py` |
| Chat effort | `CLAUDE_EFFORT` (`low` … `max`) | `low` | `rag/llm.py` |
| Chat output cap | `LLM_MAX_TOKENS` (thinking counts toward it) | `4096` | `rag/llm.py` |
| Embeddings | `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` | `text-embedding-3-small` | `rag/embedder.py` |
| Embedding size | `AZURE_OPENAI_EMBEDDING_DIMENSIONS` (unset = 1536) | unset | `rag/embedder.py` |
| Azure OpenAI API version | `AZURE_OPENAI_API_VERSION` | `2024-02-01` | `rag/embedder.py` |

Production reads the Azure app settings. The code defaults apply only when a setting is missing. Keep the code default
equal to the production value: the review workflow checks the default in `rag/llm.py`.

## Review checklist

1. **Chat model.** Check [models overview](https://platform.claude.com/docs/en/about-claude/models/overview) and
   [deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations). If a newer Sonnet is out, or
   ours is deprecated, read its migration notes. Defaults such as thinking and effort change between generations.
   Then compare price per million tokens on the [pricing page](https://platform.claude.com/docs/en/about-claude/pricing).
2. **Embedding model and API version.** Check Azure OpenAI
   [model retirements](https://learn.microsoft.com/azure/ai-services/openai/concepts/model-retirements) and
   [API version lifecycle](https://learn.microsoft.com/azure/ai-services/openai/api-version-deprecation).
3. **Decide** on keep or switch, then add a row to the log below and move "Next review" out by about 3 months.

## How to switch

- **Chat model (no redeploy):** set `CLAUDE_MODEL` in Function App → Settings → Environment variables, then restart.
  Ask a few questions on the live site. Update the code default and this file in the same PR. If the new model isn't a
  Sonnet 5.x, set `CLAUDE_FALLBACK_MODEL` to a fallback it accepts, or leave it empty.
- **Embedding model:** deploy the new model in Azure OpenAI, then set `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`. If its vectors
  aren't 1536 long, also set `AZURE_OPENAI_EMBEDDING_DIMENSIONS`: either its native size, or `1536` to shorten a
  `text-embedding-3-*` model. Then re-run ingest, which rebuilds the index at the new size. Queries fail until ingest
  finishes, because old and new vectors can't be mixed.

## Review log

| Date | Decision |
|---|---|
| 2026-11-28 | Chat moved from `claude-sonnet-4-6` to `claude-sonnet-5-5` (newer, $2/$10 vs $3/$15 per MTok). Effort set to `low` for chat; output cap raised to 4096 because thinking counts toward it. Embeddings unchanged (`text-embedding-3-small`). |
