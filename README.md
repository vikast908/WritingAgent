<div align="center">

<img src="assets/writing-agent-banner.svg" alt="Writing Agent. Turn a topic into an article that argues a point and shows its sources." width="860">

[![Docs](https://img.shields.io/badge/docs-read_them-ffe32e?style=flat-square&labelColor=17191d)](https://docs-writingagent.vercel.app/)
[![PyPI](https://img.shields.io/pypi/v/writing-agent?style=flat-square&labelColor=17191d&color=5b6675)](https://pypi.org/project/writing-agent/)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-5b6675?style=flat-square&labelColor=17191d)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-5b6675?style=flat-square&labelColor=17191d)](LICENSE)

Give it a topic and pick an angle. It researches, drafts, checks its own work,<br>
and hands you a finished piece you can question line by line.

[**Get started**](#get-started) · [**What you get**](#what-you-get) · [**Real output**](#read-real-output) · [**Docs**](https://docs-writingagent.vercel.app/)

</div>

![A tour of the app: type a topic, pick an angle, watch the sections being written, click a source number, change one paragraph, and export.](assets/media/tour.gif)

<div align="center"><sub>The app on made-up demo text. The writing is sped up: a real piece takes several minutes to about an hour.<br>
<a href="https://docs-writingagent.vercel.app/guides/web-dashboard/">Watch it as a video you can pause</a></sub></div>

## Get started

```bash
pip install writing-agent     # Python 3.10 or newer, on Windows, macOS or Linux
writing-agent web
```

The app opens in your browser. Paste a key from OpenRouter, OpenAI, Anthropic, DeepSeek, Google or
another provider, or [run a model on your own computer](https://docs-writingagent.vercel.app/reference/models/).
You pay the provider directly, and your drafts stay on your machine.

**No key yet?** Choose **Read a finished example** on the first screen.

## Why not just ask a chatbot?

A chatbot will write 2,000 fluent words on anything. Then you find out that the piece takes no position
and some of the numbers are invented. Writing Agent splits the work into steps that check each other.

| The problem | What happens instead |
|---|---|
| It says nothing | It commits to a claim someone could disagree with. A separate checker sends back sections that don't advance it |
| You can't tell what's true | Cited claims are compared with the source. Click a number to see what the check found |
| It sounds like AI | Stock phrasing is found and those sentences are rewritten |
| One change rewrites everything | You change one passage, see the difference word by word, and can bring back any draft |
| A crash loses the work | Every step is saved. Stop at any point and continue later |

## What you get

### An argument, not a summary

You choose between three angles before any writing starts. Each one says what it would argue, how it
would open, and who it's for.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/media/angles-dark.webp">
  <img src="assets/media/angles-light.webp" alt="Three proposed angles. Each has a title, the point it would argue, an opening line and the intended reader." width="720">
</picture>

### Sources next to the sentences that use them

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/media/read-dark.webp">
  <img src="assets/media/read-light.webp" alt="A finished article. Numbers in the text point to the sources listed in the margin.">
</picture>

Click a number to see the source. If it only partly backs the sentence, you find out here, before your
readers do.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/media/source-dark.webp">
  <img src="assets/media/source-light.webp" alt="A popover on a source number, warning that the claim is only partly backed up by the source.">
</picture>

### Edits that stay where you put them

Say what you want changed in your own words. Nothing is saved until you keep it, and numbers that are
new to the section are pointed out.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/media/edit-dark.webp">
  <img src="assets/media/edit-light.webp" alt="A paragraph with a suggested rewrite. Removed words are struck through and new words are highlighted." width="720">
</picture>

### And the rest of the job

- **Export** to PDF, Word, EPUB, a web page, Markdown or plain text, or copy it ready for Medium, Substack or X.
- **Your voice.** Six voices, or give it samples of your own writing to follow.
- **Quick, Standard or Deep.** One choice sets how many drafts, fixes and checks each section gets.
- **Pictures.** Diagrams, free-licensed photos, or generated images if you turn them on.
- **Search and social.** Keyword checks, headlines and posts for a finished piece.
- **Books**, in beta. They keep track of characters, places and timeline across chapters.

## Prefer the terminal?

The same pieces open in the terminal app. Run `writing-agent` and use commands or plain English.

![The terminal app: a large banner, first commands, your projects and the current settings.](assets/media/terminal-welcome.webp)

![A run in the terminal, with two of four sections done and a log of the steps.](assets/media/terminal-run.webp)

Or skip the interface:

```bash
export OPENROUTER_API_KEY=...
writing-agent write --abstract "The psychology of decision fatigue"
```

| Use it as | Start with | Good for |
|---|---|---|
| **App** | `writing-agent web` | Writing, checking and editing. New features land here |
| **Terminal app** | `writing-agent` | Staying in the terminal. Maintained, no new features |
| **Commands** | `writing-agent write`, `run`, `export` … | Scripts and CI |
| **Python** | `from writingagent import Agent` | [Your own programs](https://docs-writingagent.vercel.app/project/api/) |

There is also a small [Gradio demo](demo/) you can host yourself.

## Read real output

- [**Your Voice Assistant's 100ms Problem**](examples/voicebot-article/manuscript.md), a technical article, with
  [the 46 sources behind it](examples/voicebot-article/evidence_report.md)
- [**Three shorter articles**](examples/ab-pilot/) on vector databases, A/B tests and microservices
- [**The Misprint File**](examples/sample-run/), a three-chapter book, with every working file

## What to expect

- **Cost.** Two measured articles cost about $0.15 (two sections) and $0.52 (six sections, 59 minutes) with
  the default models. Yours depends on the model and the length. [You can set a limit](https://docs-writingagent.vercel.app/reference/cost/).
- **It needs a read from you.** The checks are run by a model and can miss things.
- **How it compares.** In a [three-topic pilot against Claude](benchmarks/blind_ab/RESULTS.md) it was stronger
  on sourcing, and Claude's pieces were easier to read. Claude was also the judge, so treat that as a hint, not proof.

## Learn more

| | |
|---|---|
| [Quickstart](https://docs-writingagent.vercel.app/quickstart/) | From install to a finished article |
| [How it works](https://docs-writingagent.vercel.app/concepts/how-it-works/) | What each step does |
| [Models and providers](https://docs-writingagent.vercel.app/reference/models/) | Which services work, and a model for each job |
| [Settings](https://docs-writingagent.vercel.app/reference/settings/) and [commands](https://docs-writingagent.vercel.app/reference/commands/) | The full reference |
| [`docs/plan.md`](docs/plan.md) and [`docs/design.md`](docs/design.md) | The engineering spec and the design guide |

## Contributing

```bash
git clone https://github.com/vikast908/WritingAgent && cd WritingAgent
pip install -e ".[dev]"
ruff check . && pytest        # runs offline, no key needed
```

Issues and pull requests are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md); security reports go
through [SECURITY.md](SECURITY.md). What changed lately is in the [changelog](CHANGELOG.md).

[MIT license](LICENSE). Built and maintained by [@vikast908](https://github.com/vikast908).
