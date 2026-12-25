"""Regression tests for the reliability audit: each of these failed before its fix.

Grouped by module. Offline (fake mode or stubbed clients), like the rest of the suite."""
import dataclasses
import io
import json
import threading
import time
import types
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import yaml

from writingagent import brain, concurrency, config, llm, orchestrator, slop
from writingagent import schemas as S
from writingagent import skills as skills_mod
from writingagent.brain import ArticlePaths, BookPaths
from writingagent.config import Settings, load_config, load_settings, save_settings


@pytest.fixture
def fake_llm(monkeypatch):
    monkeypatch.setenv("WRITINGAGENT_FAKE", "1")


def _silent(*_a, **_k):
    pass


def _direction():
    return S.Direction(title="Dir", premise="p", tone="dark", themes=["fog"],
                       hook="h", why_it_works="w")


def _angle():
    return S.ArticleAngle(title="T", angle="a", audience="eng", hook="h")


def _book(bid="bk", chapters=1, **kw):
    cfg = load_config()
    kw.setdefault("autonomous", True)
    return cfg, orchestrator.start_book(cfg, load_settings(), "u", "abstract", _direction(),
                                        bid, chapters, 1, **kw)


def _article(aid="art", sections=1, **kw):
    cfg = load_config()
    kw.setdefault("autonomous", True)
    return cfg, orchestrator.start_article(cfg, load_settings(), "u", "abstract", _angle(),
                                           aid, sections, 1, **kw)


# ── Orchestrator: revise / produce ───────────────────────────────────────────
def test_revising_a_finished_book_updates_its_manuscript(tmp_brain, fake_llm, monkeypatch):
    from writingagent.orchestrator import review
    cfg, bid = _book()
    orchestrator.run(cfg, "u", bid, log=_silent)
    paths = BookPaths(bid, "u")
    # Give the chapter its own text (in fake mode every component is the same placeholder).
    brain.write_text(paths.manuscript, "Front.\n\n---\n\nOld chapter body.\n\n---\n\nBack.")
    brain.write_text(paths.ch(1), "Old chapter body.")

    monkeypatch.setattr(review.nodes, "write_chapter",
                        lambda *a, **k: "## Chapter 1\n\nA REVISED chapter body.")
    monkeypatch.setattr(review.humanizer, "humanize", lambda cfg, d, r=None: d)
    orchestrator.revise_unit(cfg, "u", bid, 1, "rewrite it", log=_silent)
    ms = brain.read_text(paths.manuscript)
    assert "A REVISED chapter body." in ms and "Old chapter body." not in ms
    assert ms.startswith("Front.") and ms.rstrip().endswith("Back.")   # patched, not rebuilt


def test_explicit_produce_reassembles_an_edited_book(tmp_brain, fake_llm):
    cfg, bid = _book()
    orchestrator.run(cfg, "u", bid, log=_silent)
    paths = BookPaths(bid, "u")
    brain.write_text(paths.ch(1), "## Chapter 1\n\nHand-edited chapter.")
    orchestrator.run_production(cfg, "u", bid, log=_silent)
    assert "Hand-edited chapter." in brain.read_text(paths.manuscript)


# ── Orchestrator: budget pauses must not lose content ────────────────────────
@pytest.mark.parametrize("n_tasks", [1, 3])
def test_gather_propagates_budget_exceeded(n_tasks):
    def boom():
        raise llm.BudgetExceeded("cap")
    tasks = {"a": boom, **{f"t{i}": (lambda: 1) for i in range(n_tasks - 1)}}
    with pytest.raises(llm.BudgetExceeded):
        concurrency.gather(tasks)
    # ordinary failures still degrade to None
    assert concurrency.gather({"x": lambda: 1 / 0}) == {"x": None}


def test_book_budget_pause_in_production_keeps_front_matter(tmp_brain, fake_llm, monkeypatch):
    from writingagent.orchestrator import book as book_mod
    cfg, bid = _book()
    real = book_mod.nodes.generate_component

    def over_budget(*a, **k):
        raise llm.BudgetExceeded("cap")
    monkeypatch.setattr(book_mod.nodes, "generate_component", over_budget)
    state = orchestrator.run(cfg, "u", bid, log=_silent)
    assert state["phase"] == "production"          # paused there, not marched past it

    monkeypatch.setattr(book_mod.nodes, "generate_component", real)
    assert orchestrator.run(cfg, "u", bid, log=_silent)["phase"] == "done"
    assert list(BookPaths(bid, "u").frontmatter.glob("*.md"))


def test_article_budget_pause_in_cohesion_pass(tmp_brain, fake_llm, monkeypatch):
    from writingagent.orchestrator import article as article_mod
    cfg, aid = _article()

    def over_budget(*a, **k):
        raise llm.BudgetExceeded("cap")
    monkeypatch.setattr(article_mod.nodes, "cohesion_edit", over_budget)
    assert orchestrator.run(cfg, "u", aid, log=_silent)["phase"] == "produce"


# ── Orchestrator: project identity ───────────────────────────────────────────
@pytest.mark.parametrize("make", [_book, _article])
def test_same_title_does_not_overwrite_an_existing_project(tmp_brain, fake_llm, make):
    _, first = make(None)
    _, second = make(None)
    assert first != second
    assert {first, second} <= {p[0] for p in brain.list_projects("u")}


def test_record_instruction_rejects_an_unknown_project(tmp_brain):
    with pytest.raises(FileNotFoundError):
        orchestrator.record_instruction("u", "ghost", 1, "tighter")
    assert not BookPaths("ghost", "u").root.exists()


# ── Orchestrator: review / escalation ────────────────────────────────────────
@pytest.mark.parametrize("kind", ["book", "article"])
def test_approved_escalation_commits_in_the_projects_register(
        tmp_brain, fake_llm, monkeypatch, kind):
    from writingagent import humanizer
    monkeypatch.setenv("WRITINGAGENT_FAKE_VERDICT", "revise")
    cfg, pid = (_book if kind == "book" else _article)(autonomous=False)
    paths = BookPaths(pid, "u") if kind == "book" else ArticlePaths(pid, "u")
    state = brain.read_json(paths.run_state)
    state["register"] = "literary-fiction"
    brain.write_json(paths.run_state, state)
    assert orchestrator.run(cfg, "u", pid, log=_silent)["pending_review"]

    seen = []
    monkeypatch.setattr(humanizer, "humanize",
                        lambda cfg, d, register=None: seen.append(register) or d)
    assert orchestrator.approve_escalation(cfg, "u", pid, log=_silent)
    assert seen == ["literary-fiction"]


def test_approved_escalation_keeps_its_sources(tmp_brain, fake_llm, monkeypatch):
    """Each section numbers its own sources from [1]. Approving one as it is must still move them
    to the article-wide numbers, all the way to the finished References list."""
    from writingagent.orchestrator import article as art
    monkeypatch.setenv("WRITINGAGENT_FAKE_VERDICT", "revise")   # the critic never approves

    def fetch(cfg, paths, outline, state, n, log):
        src = S.Source(title=f"Source {n}", url=f"https://example.org/{n}", date="2024")
        return {"research": ("", [src], "[1] text"), "images": None, "skills": []}
    monkeypatch.setattr(art, "_section_fetch", fetch)
    monkeypatch.setattr(art.nodes, "write_article_section", lambda cfg, outline, section, *a, **k:
                        f"## Part {section.number}\n\nFinding number {section.number} holds [1].")
    monkeypatch.setattr(art.nodes, "cohesion_edit", lambda cfg, outline, body, **k: body)
    settings = dataclasses.replace(load_settings(), use_researcher=True, strip_inline_citations=False)
    cfg = load_config()
    aid = orchestrator.start_article(cfg, settings, "u", "abstract", _angle(), "art", 2, 1,
                                     autonomous=False)
    paths = ArticlePaths(aid, "u")
    outline = brain.read_json(paths.outline_json)
    outline["sections"] = [{**outline["sections"][0], "number": i, "heading": f"Part {i}"} for i in (1, 2)]
    brain.write_json(paths.outline_json, outline)
    brain.write_json(paths.run_state, {**brain.read_json(paths.run_state), "num_sections": 2})

    for _ in range(2):
        assert orchestrator.run(cfg, "u", aid, log=_silent)["pending_review"]
        assert orchestrator.approve_escalation(cfg, "u", aid, log=_silent)
    assert orchestrator.run(cfg, "u", aid, log=_silent)["phase"] == "done"

    assert [s["url"] for s in brain.read_json(paths.sources_json)] == [
        "https://example.org/1", "https://example.org/2"]
    ms = brain.read_text(paths.manuscript)
    assert "number 1 holds [1]" in ms and "number 2 holds [2]" in ms
    assert "https://example.org/1" in ms and "https://example.org/2" in ms


def test_agentic_final_consolidation_review_can_be_forced_past(tmp_brain, fake_llm, monkeypatch):
    monkeypatch.setenv("WRITINGAGENT_FAKE_CONTRADICTION", "1")
    cfg, bid = _book(autonomous=False)
    paths = BookPaths(bid, "u")
    state = brain.read_json(paths.run_state)
    state.update(controller="agentic", agentic_policy="trace")
    brain.write_json(paths.run_state, state)
    for _ in range(4):      # each --force acknowledges at most one review
        state = orchestrator.run(cfg, "u", bid, force=True, log=_silent)
        if state["phase"] == "done":
            break
    assert state["phase"] == "done"


# ── Orchestrator: polish / promote ───────────────────────────────────────────
def _polishable(style):
    cfg, aid = _article()
    orchestrator.run(cfg, "u", aid, log=_silent)
    paths = ArticlePaths(aid, "u")
    state = brain.read_json(paths.run_state)
    state["citation_style"] = style
    brain.write_json(paths.run_state, state)
    brain.write_json(paths.sources_json, [
        {"title": "A Study", "url": "https://example.org/a", "date": "2021"}])
    orchestrator.repolish_manuscript("u", aid, load_settings(), log=_silent)
    return brain.read_text(paths.manuscript)


def test_repolish_keeps_the_projects_citation_style(tmp_brain, fake_llm):
    from writingagent import polish
    src = [{"title": "A Study", "url": "https://example.org/a", "date": "2021"}]
    assert (polish.build_references(polish.score_sources(src, "", ""), style="apa")
            != polish.build_references(polish.score_sources(src, "", ""), style="influence"))
    ms = _polishable("apa")
    refs = polish.build_references(polish.score_sources(
        src, ms.split("## References")[0], ""), style="apa")
    assert refs.splitlines()[-1] in ms


def test_repolish_adds_no_references_when_style_is_none(tmp_brain, fake_llm):
    assert "## References" not in _polishable("none")


def test_promote_keyword_overrides_the_saved_pack(tmp_brain, fake_llm, monkeypatch):
    from writingagent import promote
    cfg, aid = _article()
    orchestrator.run(cfg, "u", aid, log=_silent)
    orchestrator.build_seo_report(cfg, "u", aid, keyword="old keyword", log=_silent)
    seen = []
    monkeypatch.setattr(promote, "repurpose",
                        lambda cfg, fmt, *, pack, **k: seen.append(pack.primary) or "x")
    orchestrator.build_promo_pack(cfg, "u", aid, formats=["tldr"], keyword="new keyword",
                                  log=_silent)
    assert seen == ["new keyword"]


# ── LLM client ───────────────────────────────────────────────────────────────
class _Client:
    """Replays canned responses; `calls` counts requests."""

    def __init__(self, *responses):
        self.responses, self.calls = list(responses), 0
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, **_kw):
        self.calls += 1
        return self.responses.pop(0)


def _resp(content, finish="stop"):
    msg = types.SimpleNamespace(content=content)
    return types.SimpleNamespace(
        choices=[types.SimpleNamespace(message=msg, finish_reason=finish)], usage=None)


class _Out(S.BaseModel):
    text: str


@pytest.mark.parametrize("choices", [None, []])
def test_response_without_choices_is_retried(monkeypatch, choices):
    """OpenRouter reports some upstream failures as HTTP 200 with no choices."""
    monkeypatch.delenv("WRITINGAGENT_FAKE", raising=False)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    bad = types.SimpleNamespace(choices=choices, usage=None)
    c = _Client(bad, _resp('{"text": "ok"}'))
    monkeypatch.setattr(llm, "_get_client", lambda: c)
    assert llm.complete_structured("m", "s", "u", _Out).text == "ok"
    c = _Client(bad, _resp("prose"))
    monkeypatch.setattr(llm, "_get_client", lambda: c)
    assert llm.complete_text("m", "s", "u") == "prose"


def test_extract_json_keeps_code_fences_inside_strings():
    payload = json.dumps({"text": "run ```pip install x``` first"})
    assert json.loads(llm._extract_json(f"```json\n{payload}\n```")) == json.loads(payload)
    assert json.loads(llm._extract_json(f"```\n{payload}\n```")) == json.loads(payload)
    assert json.loads(llm._extract_json(f"```json\n{payload}\n```\nDone.")) == json.loads(payload)


@pytest.mark.parametrize("header,upper", [("3600", 120), ("-5", 120), ("nan", 120)])
def test_retry_after_is_bounded(monkeypatch, header, upper):
    slept = []
    monkeypatch.setattr(llm.time, "sleep", slept.append)
    exc = RuntimeError("429")
    exc.response = types.SimpleNamespace(headers={"retry-after": header})
    llm._backoff_sleep(0, exc)
    assert 0 <= slept[0] <= upper


def test_changing_the_key_rebuilds_the_client(monkeypatch):
    """/setkey with a corrected key must take effect; the demo must never reuse the
    previous visitor's key."""
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setattr(llm, "_provider_id", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-first")
    assert llm._get_client().api_key == "sk-first"
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-second")
    llm.configure_provider("openrouter")
    assert llm._get_client().api_key == "sk-second"


def test_client_survives_a_reset_from_another_thread(monkeypatch):
    """configure_* may drop the shared client while _get_client is about to return it."""
    class ResetOnRelease:
        def __enter__(self):
            pass

        def __exit__(self, *_exc):
            llm._client = None
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setattr(llm, "_provider_id", "openrouter")
    monkeypatch.setattr(llm, "_client_lock", ResetOnRelease())
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-first")
    assert llm._get_client() is not None


# ── Settings / memory ────────────────────────────────────────────────────────
@pytest.mark.parametrize("value", ["python: a guide", "c# basics #1", "yes", "2026", "- x", "null"])
def test_string_settings_round_trip(value):
    save_settings(Settings(seo_keyword=value))
    assert load_settings().seo_keyword == value


def test_wrong_typed_setting_falls_back_instead_of_crashing():
    config._SETTINGS.write_text("num_chapters:\nmin_insight: high\nmode: article\n"
                                "autonomous: true\n", encoding="utf-8")
    s = load_settings()
    assert s.num_chapters == Settings().num_chapters
    assert s.min_insight == Settings().min_insight
    assert s.autonomous is True


def test_save_settings_creates_the_config_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_SETTINGS", tmp_path / "fresh" / "config" / "settings.yaml")
    save_settings(Settings(num_chapters=7))
    assert load_settings().num_chapters == 7


def test_model_slug_with_yaml_syntax_round_trips():
    cfg = load_config()
    cfg.set_node("critic", "weird: slug #1")
    config.save_config(cfg)
    assert yaml.safe_load(config._MODELS.read_text(encoding="utf-8"))
    assert load_config().model_for("critic") == "weird: slug #1"


@pytest.mark.parametrize("save,target", [
    (lambda: save_settings(Settings(num_chapters=7)), "_SETTINGS"),
    (lambda: config.save_config(load_config()), "_MODELS")])
def test_interrupted_save_keeps_the_old_file(tmp_path, monkeypatch, save, target):
    """A crash or full disk mid-save must not leave half a config file behind."""
    path = tmp_path / "f.yaml"
    path.write_text("default: old-model\n", encoding="utf-8")
    monkeypatch.setattr(config, target, path)

    def fail(*_a, **_k):
        raise OSError("disk full")
    monkeypatch.setattr("os.replace", fail)
    with pytest.raises(OSError, match="disk full"):
        save()
    assert path.read_text(encoding="utf-8") == "default: old-model\n"


def test_seeding_defaults_never_drops_user_preferences(tmp_brain):
    mine = [f"my rule {i}" for i in range(brain._PREF_CAP)]
    for m in mine:
        brain.record_preference("u", m)
    brain.seed_default_preferences("u")
    have = {p["text"] for p in brain.list_preferences("u")}
    assert set(mine) <= have
    assert set(slop.DEFAULT_PREFERENCES) <= have
    # The next correction still evicts only the oldest USER entry, not a batch of them.
    brain.record_preference("u", "one more rule")
    have = {p["text"] for p in brain.list_preferences("u")}
    assert have & set(mine) == set(mine[1:]) and "one more rule" in have


def test_duel_never_holds_out_the_required_skill(tmp_brain):
    req = skills_mod.REQUIRED_SKILL
    assert skills_mod.pick_duel_target("u", [req]) is None
    assert skills_mod.pick_duel_target("u", [req, "slow-burn"]) == "slow-burn"


def test_env_key_write_never_discards_an_unreadable_env(tmp_path, monkeypatch):
    from writingagent.shell import branding
    monkeypatch.setattr(brain, "HOME", tmp_path / "home")
    monkeypatch.setenv("TAVILY_API_KEY", "")
    assert branding._write_env_key("TAVILY_API_KEY", "t1")      # creates the home
    env = tmp_path / "home" / ".env"
    env.write_bytes(b"OPENAI_API_KEY=keep\n# caf\xe9\n")         # not valid UTF-8
    branding._write_env_key("TAVILY_API_KEY", "t2")
    assert b"OPENAI_API_KEY=keep" in env.read_bytes()


def test_pasted_key_with_a_line_break_adds_no_env_lines(tmp_path, monkeypatch):
    from writingagent.shell import branding
    monkeypatch.setattr(brain, "HOME", tmp_path)
    (tmp_path / ".env").write_text("OPENAI_API_KEY=keep\n", encoding="utf-8")
    branding._write_env_key("TAVILY_API_KEY", "abc\nOPENAI_API_KEY=evil")
    lines = (tmp_path / ".env").read_text(encoding="utf-8").splitlines()
    assert [ln for ln in lines if ln.startswith("OPENAI_API_KEY=")] == ["OPENAI_API_KEY=keep"]


# ── API ──────────────────────────────────────────────────────────────────────
def test_agent_settings_apply_to_the_run_budget(tmp_brain, fake_llm):
    from writingagent import Agent
    agent = Agent(user="u", mode="article", autonomous=True, max_run_tokens=1234)
    seen = []
    agent.create("topic", units=1).run(progress=lambda _l: seen.append(llm.run_budget()))
    assert set(seen) == {1234}


def test_write_returns_paused_result_when_nothing_to_export(tmp_brain, fake_llm, monkeypatch):
    from writingagent import Agent
    from writingagent.orchestrator import article as article_mod

    def over_budget(*a, **k):
        raise llm.BudgetExceeded("cap")
    monkeypatch.setattr(article_mod.nodes, "write_article_section", over_budget)
    r = Agent(user="u").write("topic", mode="article", units=1, export="md")
    assert r.export_path is None and not r.status.done


# ── Shell ────────────────────────────────────────────────────────────────────
def _shell_state(book):
    from writingagent.cli.app import _COMMANDS, build_parser
    return {"uid": "u", "book": book, "chat_history": [], "_commands": _COMMANDS,
            "_parser": build_parser(load_settings()), "_known_commands": set(_COMMANDS)}


def test_shell_delete_by_name_spares_the_active_project(tmp_brain, fake_llm):
    from writingagent.shell.dispatch import _dispatch_command
    _article("keep-me")
    _article("old-draft")
    state = _shell_state("keep-me")
    _dispatch_command(["delete", "old-draft", "--yes"], None, load_config(), load_settings(),
                      state, interactive=True)
    assert [p[0] for p in brain.list_projects("u")] == ["keep-me"]
    assert state["book"] == "keep-me"


def test_shell_delete_prompt_names_the_requested_project(tmp_brain, fake_llm):
    from writingagent.shell.dispatch import _dispatch_command
    _article("keep-me")
    _article("old-draft")

    class Console:
        text = ""

        def print(self, *a, **k):
            self.text += " ".join(map(str, a)) + "\n"

        def input(self, *_a):
            return "delete"
    state = _shell_state("keep-me")
    _dispatch_command(["delete", "old-draft"], Console(), load_config(), load_settings(),
                      state, interactive=True)
    assert [p[0] for p in brain.list_projects("u")] == ["keep-me"]


def test_slash_command_with_an_apostrophe_does_not_crash(tmp_brain, fake_llm, capsys):
    from writingagent.shell.slash import _handle_slash
    state = _shell_state(None)
    assert _handle_slash("/use don't know", None, load_config(), load_settings(), state)


def test_failing_slash_command_keeps_the_shell_alive(tmp_brain, monkeypatch, capsys):
    from writingagent.shell import slash

    def boom(*a, **k):
        raise RuntimeError("401 unauthorized")
    monkeypatch.setattr(slash, "_compact_history", boom)
    state = _shell_state(None) | {"chat_history": [{"role": "user", "content": "x"}]}
    assert slash._handle_slash("/compact", None, load_config(), load_settings(), state)
    assert "API key" in capsys.readouterr().out
    assert state["chat_history"]


def test_slash_path_keeps_windows_backslashes(monkeypatch):
    from writingagent.shell import slash
    monkeypatch.setattr(slash.os, "name", "nt")
    assert slash._split_args(r'/path default "C:\My Docs\out"') == [
        "/path", "default", r"C:\My Docs\out"]
    monkeypatch.setattr(slash.os, "name", "posix")
    assert slash._split_args(r"/path default /tmp/my\ docs") == ["/path", "default", "/tmp/my docs"]


def test_theme_switch_reaches_every_shell_module(monkeypatch):
    from writingagent import ui
    from writingagent.shell import branding, dispatch, slash
    try:
        ui.apply_theme("vercel")
        branding._sync_palette()
        assert slash.GOLD == dispatch.GOLD == ui.GOLD
    finally:
        ui.apply_theme(ui.DEFAULT_THEME)
        branding._sync_palette()


def test_plain_prompt_shows_article_status(tmp_brain, fake_llm):
    from writingagent.shell.repl import _prompt_state_plain
    cfg, aid = _article()
    state = _shell_state(aid)
    assert _prompt_state_plain(state) == " [article]"
    orchestrator.run(cfg, "u", aid, log=_silent)
    assert _prompt_state_plain(state) == " done"


# ── Export ───────────────────────────────────────────────────────────────────
def test_txt_export_drops_images_and_keeps_identifiers(tmp_path):
    from writingagent import export
    out = export.markdown_to_txt(
        "Intro ![A diagram](images/d.png) text.\n\nSet max_run_tokens and [link](https://x.y).",
        tmp_path / "o.txt")
    text = out.read_text(encoding="utf-8")
    assert "A diagram" not in text and "!" not in text
    assert "max_run_tokens" in text and "link" in text


@pytest.mark.parametrize("plain", [True, False])
def test_write_in_a_script_takes_the_defaults(plain, monkeypatch, capsys):
    """`write` is documented for scripting, but crashed when no one could answer its questions."""
    from rich.console import Console

    from writingagent.cli import interview
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    console = None if plain else Console()
    assert interview._ask_batch(console, "intro", [("Tone?", "plain"), ("Name?", "")]) == ["plain", ""]
    assert interview._pick_approach(console, "topic", ["one", "two"]) == 1


def test_empty_input_is_not_a_person():
    """Windows calls `NUL` a terminal, so `write < NUL` (and scheduled tasks) crashed."""
    import subprocess
    import sys
    code = "from writingagent.cli._common import _at_terminal; print(_at_terminal())"
    out = subprocess.run([sys.executable, "-c", code], stdin=subprocess.DEVNULL,
                         capture_output=True, text=True, timeout=60)
    assert out.stdout.strip() == "False", out.stderr


def test_write_stops_when_a_person_ends_the_input(monkeypatch):
    from writingagent.cli import interview
    stdin = io.StringIO("")
    stdin.isatty = lambda: True
    monkeypatch.setattr("sys.stdin", stdin)
    with pytest.raises(EOFError):
        interview._pick_approach(None, "topic", ["one", "two"])


# ── Web dashboard ────────────────────────────────────────────────────────────
@pytest.fixture
def server(tmp_brain, fake_llm):
    from writingagent.webui import server as srv
    srv._jobs = srv.JobManager()
    httpd = srv.make_server(0)
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def _req(base, path, body=None, headers=None):
    req = urllib.request.Request(
        base + path, data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def test_web_rejects_cross_site_posts(server):
    body = {"field": "min_insight", "value": 1}
    evil = {"Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"}
    assert _req(server, "/api/settings", body, evil)[0] == 403
    assert _req(server, "/api/settings", body, {"Sec-Fetch-Site": "same-site"})[0] == 403
    # The dashboard itself, and a plain local client, still work.
    assert _req(server, "/api/settings", body, {"Sec-Fetch-Site": "same-origin"})[0] == 200
    assert _req(server, "/api/settings", body)[0] == 200


def test_web_still_works_behind_a_reverse_proxy(server):
    body = {"field": "min_insight", "value": 1}
    kept = {"Host": "studio.lan", "Origin": "https://studio.lan", "Sec-Fetch-Site": "same-origin"}
    rewritten = {"Origin": "http://studio.lan"}       # proxy rewrote Host; plain-http browser
    assert _req(server, "/api/state", None, {"Host": "studio.lan"})[0] == 200
    assert _req(server, "/api/settings", body, kept)[0] == 200
    assert _req(server, "/api/settings", body, rewritten)[0] == 200


def test_web_rejects_unsafe_project_and_user_ids(server, tmp_brain):
    outside = tmp_brain / "outside"
    outside.mkdir()
    (outside / "manuscript.md").write_text("secret", encoding="utf-8")
    up = "..%2F..%2F..%2F..%2Foutside"
    status, data = _req(server, f"/api/artifact?project={up}&name=manuscript")
    assert status == 400 and "secret" not in json.dumps(data)
    status, _ = _req(server, "/api/review", {
        "project": "../../../../outside", "unit": 1, "instruction": "x"})
    assert status == 400
    assert not (outside / "run_state.json").exists()
    assert _req(server, "/api/memory?user=..%2F..")[0] == 400


def test_web_events_always_deliver_done(monkeypatch):
    from writingagent.webui import server as srv
    monkeypatch.setattr(srv, "_EVENT_CAP", 3)
    job = srv.Job("run", "p")
    for i in range(10):
        job.log(f"line {i}")
    job.finish("done")
    assert job.events[-1]["t"] == "done"


def test_web_done_event_is_never_missed_by_a_reader():
    """A reader that sees a finished status must also see the done event."""
    from writingagent.webui import server as srv
    job, missed = srv.Job("run", "p"), []
    emit = job.emit

    def reader():
        if job.cond.acquire(timeout=0.2):
            if job.status != "running" and not job.events:
                missed.append(job.status)
            job.cond.release()

    def emit_with_a_reader_racing_in(event):
        t = threading.Thread(target=reader)
        t.start()
        t.join()
        emit(event)
    job.emit = emit_with_a_reader_racing_in
    job.finish("done")
    assert not missed and job.events[-1]["t"] == "done"


def test_web_state_reads_jobs_under_the_lock(server):
    """/api/state used to iterate the live dict and fail when a run started meanwhile."""
    from writingagent.webui import server as srv

    class Guarded(dict):
        def values(self):
            assert srv._jobs.lock.locked(), "jobs read without the lock"
            return super().values()
    srv._jobs.jobs = Guarded()
    assert _req(server, "/api/state")[0] == 200


def test_web_review_of_an_unknown_project_is_404(server):
    body = {"project": "ghost", "unit": 1, "instruction": "x"}
    assert _req(server, "/api/review", body)[0] == 404


def test_web_share_and_evals_for_books(server):
    cfg = load_config()
    bid = orchestrator.start_book(cfg, load_settings(), "default", "a", _direction(), "bk", 1, 1,
                                  autonomous=True)
    orchestrator.run(cfg, "default", bid, log=_silent)
    title = brain.read_json(BookPaths(bid, "default").root / "plan.json")["title"]
    assert title != bid
    assert _req(server, f"/api/share?project={bid}")[1]["title"] == title
    assert _req(server, f"/api/evals?project={bid}")[1]["attempts"]


def test_web_deleting_a_running_project_leaves_no_ghost(server):
    from writingagent.webui import server as srv
    cfg = load_config()
    aid = orchestrator.start_article(cfg, load_settings(), "default", "a", _angle(), "doomed", 1, 1)
    root = ArticlePaths(aid, "default").root
    deleted, unwound = threading.Event(), threading.Event()

    def body(job):
        deleted.wait(10)
        brain.write_json(ArticlePaths(aid, "default").run_state, {"phase": "sections"})
        unwound.set()
    srv._jobs.start("run", aid, body)
    assert _req(server, "/api/delete", {"project": aid, "confirm": aid})[0] == 200
    deleted.set()
    assert unwound.wait(10)
    deadline = time.time() + 5
    while root.exists() and time.time() < deadline:
        time.sleep(0.05)
    assert not root.exists()


def test_web_blocks_new_runs_until_a_deleted_one_stops():
    """Its cleanup deletes by id, so it must not overlap a new project of the same name."""
    from writingagent.webui import server as srv
    jobs, release = srv.JobManager(), threading.Event()
    job = jobs.start("run", None, lambda j: release.wait(10))
    job.deleted = True
    job.finish("error", "project deleted")
    with pytest.raises(RuntimeError, match="still stopping"):
        jobs.start("run", None, lambda j: None)
    release.set()
    deadline = time.time() + 5
    while not job.unwound and time.time() < deadline:
        time.sleep(0.01)
    jobs.start("run", None, lambda j: None)


@pytest.mark.parametrize("env,expected", [("", "deepseek"), ("openai", "openai")])
def test_web_resume_applies_the_chosen_provider(server, monkeypatch, env, expected):
    from writingagent.webui import server as srv
    cfg = load_config()
    aid = orchestrator.start_article(cfg, load_settings(), "default", "a", _angle(), "p", 1, 1,
                                     autonomous=True)
    monkeypatch.setattr(llm, "_provider_id", "openrouter")
    monkeypatch.setattr(llm, "_client", None)
    monkeypatch.setenv("WRITINGAGENT_PROVIDER", env)      # outranks the saved provider
    assert _req(server, "/api/settings", {"field": "provider", "value": "deepseek"})[0] == 200
    _, d = _req(server, "/api/resume", {"project": aid})
    deadline = time.time() + 60
    while srv._jobs.jobs[d["job"]].status == "running" and time.time() < deadline:
        time.sleep(0.05)
    assert llm.active_provider().id == expected


@pytest.mark.parametrize("key,accepted", [("wrong", False), ("right", True)])
def test_web_openrouter_key_check_asks_about_the_key(server, monkeypatch, key, accepted):
    """OpenRouter lists its models to anyone, so a working /models call proves nothing."""
    class Host(BaseHTTPRequestHandler):
        def do_GET(self):
            ok = self.path.endswith("/models") or self.headers.get("Authorization") == "Bearer right"
            body = json.dumps({"data": []} if ok else {"error": {"message": "No auth", "code": 401}}).encode()
            self.send_response(200 if ok else 401)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    host = ThreadingHTTPServer(("127.0.0.1", 0), Host)
    threading.Thread(target=host.serve_forever, daemon=True).start()
    try:
        monkeypatch.setenv("OPENROUTER_BASE_URL", f"http://127.0.0.1:{host.server_address[1]}/api/v1")
        monkeypatch.setenv("OPENROUTER_API_KEY", key)
        _, d = _req(server, "/api/testkey", {"kind": "host", "id": "openrouter"})
    finally:
        host.shutdown()
        host.server_close()
    assert d["ok"] is accepted, d


def test_finished_run_position_does_not_overshoot():
    from writingagent.shell.branding import _unit_pos
    assert _unit_pos({"current_section": 5, "num_sections": 4}, "section") == "4/4"
    assert _unit_pos({"current_chapter": 2, "num_chapters": 8}, "chapter") == "2/8"
    assert _unit_pos({}, "section") == "?/?"
