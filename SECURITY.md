# Security Policy

## Reporting a vulnerability

Please report security issues **privately** via GitHub's
[private vulnerability reporting](https://github.com/vikast908/WritingAgent/security/advisories/new)
(Security → Report a vulnerability), rather than opening a public issue.

We aim to acknowledge reports within a few days. Please include reproduction steps
and the affected version/commit.

## Scope & things to know

WRITING AGENT runs **locally** on Linux, macOS, and Windows, operated by the user on their
own machine. A few properties are worth understanding:

- **Secrets:** your model-host API key lives in `.env` (gitignored) - whichever host you
  pick (`OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, … - any of the 23 in
  `providers.py`). Never commit it. The app reads it only to call that configured host.
- **LLM-driven command execution:** the TUI's conversational assistant can propose and
  auto-run commands - including `/set`, so plain-English config changes ("turn on the
  researcher", "use the poe-gothic persona") take effect. Config is reversible and every
  line the assistant runs is echoed back. Only two commands stay **fenced** from
  auto-execution - the human must type them: `delete` (irreversible data loss) and `/user`
  (switches tenant/identity). Project/user ids are validated and deletes are confined to
  the brain directory.
- **Web dashboard:** `writing-agent web` binds to 127.0.0.1 and has no login, so never expose
  it on a network. Because any website open in your browser can reach localhost, the server
  refuses changes that the browser marks as coming from another site (`Sec-Fetch-Site`).
  Browsers that don't send that header are not covered, and neither is DNS rebinding,
  because the server accepts any `Host` name so that reverse proxies keep working.
- **Generated content:** manuscripts and SVG diagrams come from an LLM. Exported HTML is
  sanitized (script/iframe/event handlers stripped), but treat generated output as
  untrusted if you publish it.
- **Untrusted web content / prompt injection:** everything fetched from the public web
  (search snippets, deep-research page text) is fenced as **data-only** before entering any
  prompt - spoof-resistant markers plus a standing instruction that the block is never
  instructions. A hostile page cannot direct the writer, but no fence is perfect: review
  research-grounded output before publishing.
- **Network:** the only outbound calls are to (1) your **configured model host** (any of those
  in `providers.py` - the one you pick), which also serves optional **image generation**
  (`image_source: generate`); (2) your **web-search backend** - **DuckDuckGo** by default
  (keyless), or an opt-in keyed backend (`tavily`, `brave`, `serpapi`, `exa`, `parallel`,
  `firecrawl`), plus full page fetches from arbitrary web hosts when `deep_research` is enabled
  (SSRF-guarded, robots-respecting); (3) **free-licensed image search** - **Openverse** and
  **Wikimedia Commons** by default, plus the opt-in keyed sources **Pixabay**, **Pexels**, and
  **Unsplash** when you set their keys; and (4) **mermaid.ink**, used only during export to
  render Mermaid diagrams to PNG. All manuscript data stays on disk locally.
- **Telemetry stays local:** per-call usage records (model, tokens, cost, latency) are
  written only to `.index/telemetry/` on your machine - nothing is sent anywhere.
- **Cost containment:** `max_run_tokens` caps a run's total token spend; the run pauses
  cleanly at the cap and is resumable.

## Supported versions

This is pre-1.0 software; security fixes land on `master` and in the latest release.
