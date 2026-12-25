"""The dashboard as a writing desk (plan §27): presets, connecting, reading a piece with its
sources, changing a passage, drafts, export. Offline (fake mode), ephemeral local server."""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from writingagent import brain, config, llm, orchestrator
from writingagent import schemas as S
from writingagent.brain import ArticlePaths, BookPaths
from writingagent.config import load_config, load_settings
from writingagent.webui import piece

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture
def server(tmp_brain, monkeypatch, tmp_path):
    from writingagent.webui import server as srv
    monkeypatch.setenv("WRITINGAGENT_FAKE", "1")
    monkeypatch.setattr(config, "_MODELS", tmp_path / "models.yaml")
    srv._jobs = srv.JobManager()
    httpd = srv.make_server(0)
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def _req(base, path, body=None):
    """(status, parsed json or raw bytes)"""
    r = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                               headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            data, kind, code = resp.read(), resp.headers["Content-Type"], resp.status
    except urllib.error.HTTPError as e:
        data, kind, code = e.read(), e.headers["Content-Type"], e.code
    return code, json.loads(data) if "json" in kind else data


def _wait(base, job, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        j = next(j for j in _req(base, "/api/state")[1]["jobs"] if j["id"] == job)
        if j["status"] != "running":
            return j
        time.sleep(0.1)
    raise AssertionError("job did not finish")


@pytest.fixture
def sample(server):
    return server, _req(server, "/api/sample", {})[1]["project"]


def _start(server, **kw):
    ap = _req(server, "/api/plan", {"topic": "x", "mode": "article"})[1]["approaches"][0]["raw"]
    code, d = _req(server, "/api/start", {"topic": "x", "mode": "article", "units": 1, "approach": ap, **kw})
    assert code == 200, d
    return _wait(server, d["job"])


# ── one quality choice, one voice choice ─────────────────────────────────────
@pytest.mark.parametrize("quality", ["quick", "standard", "deep"])
def test_quality_preset_round_trips(tmp_brain, quality):
    s = config.dataclasses.replace(load_settings(), **config.preset_fields(quality=quality))
    assert config.quality_of(s) == quality


def test_shipped_defaults_are_the_standard_preset():
    """The preset must not quietly change what an untouched install does."""
    assert config.quality_of(config.Settings()) == "standard"
    assert config.voice_of(config.Settings()) == "auto"


def test_voice_presets_name_real_personas():
    from writingagent import personas
    assert {v for v in config.VOICE_PRESETS.values() if v} <= set(personas.names())


def test_hand_tuned_settings_read_as_custom(server):
    code, d = _req(server, "/api/settings", {"field": "max_revisions", "value": 5})
    assert code == 200 and d["quality"] == "custom"
    assert _req(server, "/api/preset", {"quality": "deep"})[1]["quality"] == "deep"
    assert load_settings().max_revisions == config.QUALITY_PRESETS["deep"]["max_revisions"]


def test_unknown_preset_is_refused(server):
    assert _req(server, "/api/preset", {"quality": "ultra"})[0] == 400


def test_quality_and_voice_for_one_piece_leave_the_defaults_alone(server):
    before = load_settings()
    j = _start(server, quality="quick", voice="expert")
    assert j["status"] == "done"
    st = brain.read_json(ArticlePaths(j["project"]).run_state)
    assert st["quality"] == "quick" and st["persona"] == config.VOICE_PRESETS["expert"]
    assert load_settings() == before
    assert _req(server, f"/api/piece?project={j['project']}")[1]["quality"] == "quick"


def test_asking_to_review_weak_sections_turns_autonomy_off(server):
    j = _start(server, ask=True)
    assert not brain.read_json(ArticlePaths(j["project"]).run_state)["autonomous"]


# ── connecting a provider ────────────────────────────────────────────────────
def test_a_refused_key_is_not_saved(server, monkeypatch):
    from writingagent.shell import branding
    from writingagent.webui import server as srv
    saved = []
    monkeypatch.setattr(branding, "_write_env_key", lambda *a: saved.append(a))
    monkeypatch.setenv("OPENROUTER_API_KEY", "the-old-one")

    class Refused(Exception):
        status_code = 401

    def refuse(*a, **k):
        raise Refused("no")
    monkeypatch.setattr(srv, "_models_offered", refuse)
    code, d = _req(server, "/api/connect", {"provider": "openrouter", "key": "bad"})
    assert code == 400 and "refused" in d["error"].lower()
    assert not saved and os.environ["OPENROUTER_API_KEY"] == "the-old-one"


def test_another_host_asks_which_model_to_use(server, monkeypatch):
    """The bundled model names are OpenRouter's; on any other host they would 404 mid-run."""
    from writingagent.shell import branding
    from writingagent.webui import server as srv
    monkeypatch.setattr(branding, "_write_env_key", lambda *a: "x")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "")
    monkeypatch.setattr(srv, "_models_offered", lambda pid: ["m-large", "m-small"])
    d = _req(server, "/api/connect", {"provider": "deepseek", "key": "k"})[1]
    assert d["choose"] == ["m-large", "m-small"]
    d = _req(server, "/api/connect", {"provider": "deepseek", "key": "k", "model": "m-large"})[1]
    assert not d["choose"] and load_settings().provider == "deepseek"
    cfg = load_config()
    assert {cfg.model_for(n) for n in ("writer", "critic", "judge")} == {"m-large"}
    llm.configure_provider("openrouter")


# ── reading a piece ──────────────────────────────────────────────────────────
def test_sample_matches_the_published_example():
    a, b = REPO / "src/writingagent/resources/sample", REPO / "examples/voicebot-article"
    for f in (p for p in a.rglob("*") if p.is_file()):
        assert f.read_bytes().split() == (b / f.relative_to(a)).read_bytes().split(), f.name


def test_sample_reads_like_a_finished_piece(sample):
    server, pid = sample
    d = _req(server, f"/api/piece?project={pid}")[1]
    assert d["sample"] and d["phase"] == "done" and d["claim"]
    assert d["sources"] and all(u["state"] == "done" for u in d["units"])
    assert any(b["edit"] for u in d["units"] for b in u["blocks"])
    assert _req(server, "/api/sample", {})[1]["project"] == pid      # asking twice adds no second copy


def _written(aid, body, sources):
    p = ArticlePaths(aid)
    brain.write_text(p.section(1), body)
    brain.write_text(p.manuscript, f"# T\n\n{body}")
    brain.write_text(p.sources_json, json.dumps(sources))
    st = brain.read_json(p.run_state)
    st.update(phase="done", committed=1)
    brain.write_text(p.run_state, json.dumps(st))
    return p


@pytest.fixture
def article(tmp_brain, monkeypatch):
    monkeypatch.setenv("WRITINGAGENT_FAKE", "1")
    return orchestrator.start_article(load_config(), load_settings(), "default", "a",
                                      S.ArticleAngle(title="T", angle="a", audience="e", hook="h"),
                                      "art", 1, 1, autonomous=True)


BODY = "## One\n\nHolding buses cut waiting times by about twenty percent [1]. It was one trial.\n\n```\nx = [1]\n```\n"


def test_unit_blocks_rejoin_to_the_same_text(article):
    """An edit replaces one block's raw text, so every block must be found in the file verbatim."""
    _written(article, BODY, [{"title": "Trial", "url": "https://example.org/a"}])
    unit = next(u for u in piece.view("default", article)["units"] if u["n"] == 1)
    assert all(b["raw"] in BODY for b in unit["blocks"])


def test_changing_a_passage_updates_the_piece_and_keeps_the_old_text(article):
    orchestrator.run(load_config(), "default", article, log=lambda *a: None)
    p = ArticlePaths(article)

    def text():
        unit = next(u for u in piece.view("default", article)["units"] if u["n"] == 1)
        return [b["raw"] for b in unit["blocks"]]
    before = text()
    orchestrator.apply_passage("default", article, 1, before[-1], "A sentence of my own.")
    assert text() == [*before[:-1], "A sentence of my own."]
    assert "A sentence of my own." in brain.read_text(p.manuscript)
    old = next(v for v in piece.history("default", article) if v["label"] != "edited")
    orchestrator.restore_version("default", article, old["name"])
    assert text() == before


def test_a_stale_passage_is_refused(sample):
    server, pid = sample
    code, _ = _req(server, "/api/passage", {"op": "apply", "project": pid, "unit": 1,
                                            "before": "text that is not there", "after": "x"})
    assert code == 400


@pytest.mark.parametrize("version", ["../run_state.json", "nope.md", ""])
def test_restore_only_takes_a_real_version(sample, version):
    server, pid = sample
    assert _req(server, "/api/passage", {"op": "restore", "project": pid, "version": version})[0] in (400, 404)


# ── files ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("src", ["images/../run_state.json", "../run_state.json", "/etc/passwd", "images/nope.png"])
def test_images_come_only_from_the_pieces_own_folder(sample, src):
    server, pid = sample
    assert _req(server, f"/api/image?project={pid}&src={src}")[0] == 404


def test_export_then_download(sample):
    server, pid = sample
    assert _req(server, f"/api/download?project={pid}&format=html")[0] == 404
    assert _req(server, "/api/export", {"project": pid, "format": "html"})[0] == 200
    code, data = _req(server, f"/api/download?project={pid}&format=html")
    assert code == 200 and b"<html" in data.lower()


def test_a_failed_revoicing_says_so(sample, monkeypatch):
    server, pid = sample
    monkeypatch.setattr(orchestrator, "build_restyle", lambda *a, **k: None)
    job = _req(server, "/api/action", {"project": pid, "action": "restyle", "voice": "clear"})[1]["job"]
    assert _wait(server, job)["status"] == "error"
    from writingagent.webui import server as srv
    assert "not saved" in srv._jobs.jobs[job].error


# ── claims and reviews ───────────────────────────────────────────────────────
def test_claim_checks_are_saved_against_the_final_source_numbers(tmp_path):
    from types import SimpleNamespace

    from writingagent.orchestrator.common import _save_claim_checks
    root = tmp_path
    checks = [{"claim": "c", "source": 1, "supported": "partial", "note": "n"}]
    (root / "sources.json").write_text(json.dumps([{"url": "https://a"}, {"url": "https://b"}]))
    _save_claim_checks(SimpleNamespace(root=root, sources_json=root / "sources.json"), 2, checks, [S.Source(title="B", url="https://b", date="")])
    saved = json.loads((root / "claims.json").read_text())["2"]
    assert saved[0]["source"] == 2 and saved[0]["supported"] == "partial"


def test_books_keep_the_quality_they_were_started_with(tmp_brain, monkeypatch):
    monkeypatch.setenv("WRITINGAGENT_FAKE", "1")
    from writingagent.orchestrator import book
    d = S.Direction(title="B", premise="p", tone="t", themes=[], hook="h", why_it_works="w")
    bid = orchestrator.start_book(load_config(), load_settings(), "default", "a", d, "bk", 1, 1)
    st_file = BookPaths(bid).run_state
    st = brain.read_json(st_file)
    st["quality"] = "deep"
    brain.write_text(st_file, json.dumps(st))
    assert config.quality_of(book._project_settings("default", bid)) == "deep"


def test_page_offers_three_places_and_keeps_old_links(server):
    page = _req(server, "/")[1].decode()
    assert "['write'," in page.replace(" ", "") or "write:" in page
    for old in ("studio", "projects", "telemetry", "memory"):
        assert old in page
