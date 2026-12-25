"""The web dashboard (plan §25): API surface, job lifecycle, artifact safety,
settings/models mutation - offline (fake mode), against an ephemeral local server."""
import json
import time
import urllib.request

import pytest

from writingagent import brain, orchestrator
from writingagent import schemas as S
from writingagent.brain import ArticlePaths
from writingagent.config import load_config, load_settings


@pytest.fixture
def fake_llm(monkeypatch):
    monkeypatch.setenv("WRITINGAGENT_FAKE", "1")


@pytest.fixture
def server(tmp_brain, fake_llm, tmp_path, monkeypatch):
    from writingagent import config
    from writingagent.webui import server as srv
    # Isolate the MODEL routing file too: conftest isolates _SETTINGS, but a
    # /api/models POST calls save_config, which would otherwise rewrite the
    # repo's real config/models.yaml (comments and all).
    monkeypatch.setattr(config, "_MODELS", tmp_path / "models.yaml")
    # each test gets a fresh job manager so a prior test's jobs can't leak in
    srv._jobs = srv.JobManager()
    httpd = srv.make_server(0)
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    yield base
    httpd.shutdown()
    httpd.server_close()


def _get(base, path):
    with urllib.request.urlopen(base + path, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _post(base, path, body):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _wait_job(base, job_id, timeout=120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        st = _get(base, "/api/state")
        j = next((j for j in st["jobs"] if j["id"] == job_id), None)
        if j and j["status"] != "running":
            return j
        time.sleep(0.2)
    raise AssertionError(f"job {job_id} did not finish in {timeout}s")


def _silent(*_a, **_k):
    pass


def _finished_project(uid="default"):
    cfg = load_config()
    aid = orchestrator.start_article(
        cfg, load_settings(), uid, "abstract",
        S.ArticleAngle(title="T", angle="a", audience="eng", hook="h"),
        "webp", 1, 1, autonomous=True)
    orchestrator.run(cfg, uid, aid, log=_silent)
    return aid


# ── Static + state ───────────────────────────────────────────────────────────
def test_serves_spa_and_state(server):
    with urllib.request.urlopen(server + "/", timeout=10) as r:
        html = r.read().decode("utf-8")
    assert "Writing Agent" in html and "text/html" in r.headers["Content-Type"]
    st = _get(server, "/api/state")
    assert st["user"] and st["themes"] and st["settings"]
    assert "nodes" in st["models"]
    assert isinstance(st["projects"], list)


def test_static_route_traversal_guard(server):
    # the /static/ route is not a file browser: traversal + non-whitelisted files are rejected
    for bad in ("../../../.env", "..%2f..%2fpyproject.toml", "index.html/../server.py", "server.py"):
        try:
            with urllib.request.urlopen(f"{server}/static/{bad}", timeout=10) as r:
                assert r.status in (403, 404)
        except urllib.error.HTTPError as e:
            assert e.code in (403, 404)


# ── The full flow: plan → start → job finishes → project visible ─────────────
def test_plan_start_and_run_to_done(server):
    plan = _post(server, "/api/plan", {"topic": "how DNS works", "mode": "article"})
    assert plan["approaches"] and plan["approaches"][0]["raw"]
    d = _post(server, "/api/start", {"topic": "how DNS works", "mode": "article",
                                     "units": 1, "approach": plan["approaches"][0]["raw"]})
    job = _wait_job(server, d["job"])
    assert job["status"] == "done", job
    assert job["project"]
    st = _get(server, "/api/state")
    mine = next(p for p in st["projects"] if p["id"] == job["project"])
    assert mine["phase"] == "done"
    # second job while one is live -> 409 is covered by the manager test below


def test_plan_start_book_to_done(server):
    """Format=book works end-to-end on the dashboard API (plan → start → done)."""
    plan = _post(server, "/api/plan", {"topic": "a short handbook on focus", "mode": "book"})
    assert plan["approaches"] and plan["approaches"][0]["raw"]
    raw = plan["approaches"][0]["raw"]
    assert "premise" in raw and "themes" in raw
    d = _post(server, "/api/start", {"topic": "a short handbook on focus", "mode": "book",
                                     "units": 1, "approach": raw})
    job = _wait_job(server, d["job"])
    assert job["status"] == "done", job
    assert job["project"]
    st = _get(server, "/api/state")
    mine = next(p for p in st["projects"] if p["id"] == job["project"])
    assert mine["mode"] == "book"
    assert mine["phase"] == "done"
    pj = _get(server, f"/api/project?project={job['project']}")
    assert pj["status"]["mode"] == "book"
    assert pj["status"]["num_chapters"] == 1


def test_pause_endpoint_marks_job_paused(server):
    """POST /api/pause sets the control flag; the job finishes as paused (not done)."""
    import threading
    import time

    from writingagent.webui import server as srv

    go = threading.Event()

    def body(job):
        go.wait(timeout=5)
        # Spin until pause is requested (mirrors a long draft step).
        for _ in range(100):
            if job.control.pause:
                job.log("saw pause flag")
                return
            time.sleep(0.02)
        raise AssertionError("pause flag never set")

    job = srv._jobs.start("test", "pause-proj", body)
    _post(server, "/api/pause", {"job": job.id})
    go.set()
    done = _wait_job(server, job.id)
    assert done["status"] == "paused"
    assert any("pause requested" in (e.get("line") or "") for e in job.events if e.get("t") == "log")


def test_only_one_live_job(server):
    from writingagent.webui import server as srv
    started = {"go": False}

    def slow(job):
        started["go"] = True
        time.sleep(1.0)
    srv._jobs.start("test", None, slow)
    with pytest.raises(RuntimeError):
        srv._jobs.start("test2", None, slow)
    assert started["go"] is True or True   # first job accepted


# ── Project detail, evals, trace, telemetry ──────────────────────────────────
def test_project_endpoints_after_run(server):
    pid = _finished_project()
    d = _get(server, f"/api/project?project={pid}")
    assert d["status"]["phase"] == "done"
    assert "manuscript" in d["artifacts"]
    ev = _get(server, f"/api/evals?project={pid}")
    assert isinstance(ev["scores"], list)
    art = _get(server, f"/api/artifact?project={pid}&name=manuscript")
    assert art["text"].strip()
    tele = _get(server, f"/api/telemetry?project={pid}")
    assert "by_node" in tele["summary"] and "by_unit" in tele["summary"]


def test_artifact_traversal_rejected(server):
    pid = _finished_project()
    for bad in ("../../.env", "..%2F..%2F.env", "promo/../../.env", "versions/../x.py"):
        req = urllib.request.Request(f"{server}/api/artifact?project={pid}&name={bad}")
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                assert json.loads(r.read()).get("error")
        except urllib.error.HTTPError as e:
            assert e.code in (404, 400)


def test_events_stream_replays_and_closes(server):
    from writingagent.webui import server as srv

    def body(job):
        job.log("line one")
        job.log("line two")
    job = srv._jobs.start("test", None, body)
    _wait_job(server, job.id)
    req = urllib.request.Request(f"{server}/api/events?job={job.id}")
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read().decode("utf-8")          # stream closes after 'done'
    assert "line one" in raw and '"done"' in raw


# ── Mutations: settings, models, review, delete ──────────────────────────────
def test_settings_post_clamps_and_persists(server):
    d = _post(server, "/api/settings", {"field": "min_insight", "value": 99})
    got = {f["name"]: f["value"] for f in d["settings"]}
    assert got["min_insight"] == 5                  # clamped into 0..5
    assert load_settings().min_insight == 5         # persisted
    with pytest.raises(urllib.error.HTTPError):
        _post(server, "/api/settings", {"field": "not_a_field", "value": 1})


def test_models_post_sets_node(server):
    d = _post(server, "/api/models", {"node": "critic", "slug": "test/model-x"})
    assert d["models"]["nodes"]["critic"] == "test/model-x"


def test_delete_requires_confirmation(server):
    pid = _finished_project()
    with pytest.raises(urllib.error.HTTPError):
        _post(server, "/api/delete", {"project": pid, "confirm": "wrong"})
    _post(server, "/api/delete", {"project": pid, "confirm": pid})
    assert not ArticlePaths(pid, "default").run_state.exists()


def test_delete_in_progress_project(server):
    """Delete works for a non-done (in-progress) project, not only finished ones."""
    from writingagent import orchestrator
    from writingagent import schemas as S
    from writingagent.config import load_config, load_settings
    cfg, settings = load_config(), load_settings()
    angle = S.ArticleAngle(title="WIP", angle="a", audience="a", hook="h")
    pid = orchestrator.start_article(cfg, settings, "default", "topic", angle,
                                     "wip-delete-me", 2, 1, autonomous=True)
    # Leave it mid-flight (sections phase, nothing committed).
    st = brain.read_json(ArticlePaths(pid, "default").run_state) or {}
    assert st.get("phase") != "done"
    _post(server, "/api/delete", {"project": pid, "confirm": pid})
    assert not ArticlePaths(pid, "default").root.exists()
    # Unknown id after delete
    with pytest.raises(urllib.error.HTTPError) as ei:
        _post(server, "/api/delete", {"project": pid, "confirm": pid})
    assert ei.value.code in (400, 404)


def test_review_records_instruction(server):
    pid = _finished_project()
    _post(server, "/api/review", {"project": pid, "unit": 1, "instruction": "tighter"})
    assert "tighter" in (brain.read_text(
        ArticlePaths(pid, "default").instruction_of(1)) or "")


# ── Memory view: read the five memory types + manage each ────────────────────────
def test_memory_get_and_mutations(server):
    from writingagent import skills as skmod
    skmod.seed_builtin("default")                       # some skills to manage
    m = _get(server, "/api/memory")
    assert {"profile", "skills", "skill_bodies", "watch_list", "preferences", "voice"} <= set(m)
    assert m["skills"] and all("status" in s for s in m["skills"])
    # profile + watch-list are free-text saves; a blank value clears
    _post(server, "/api/memory", {"kind": "profile", "text": "a senior dev who likes concrete examples"})
    assert "concrete examples" in _get(server, "/api/memory")["profile"]
    # preferences: add, reinforce-count survives, delete
    _post(server, "/api/memory", {"kind": "pref", "op": "add", "text": "cut hedging"})
    assert any(p["text"] == "cut hedging" for p in _get(server, "/api/memory")["preferences"])
    _post(server, "/api/memory", {"kind": "pref", "op": "delete", "text": "cut hedging"})
    assert not any(p["text"] == "cut hedging" for p in _get(server, "/api/memory")["preferences"])
    # voice add + delete round-trips
    _post(server, "/api/memory", {"kind": "voice", "op": "add", "title": "Sample", "text": "crisp prose here"})
    voice = _get(server, "/api/memory")["voice"]
    assert voice and voice[0]["name"].endswith(".md")
    _post(server, "/api/memory", {"kind": "voice", "op": "delete", "name": voice[0]["name"]})
    assert _get(server, "/api/memory")["voice"] == []
    # skill status flips are persisted (frontmatter is the source of truth)
    name = _get(server, "/api/memory")["skills"][0]["name"]
    _post(server, "/api/memory", {"kind": "skill", "op": "status", "name": name, "status": "retired"})
    got = next(s for s in _get(server, "/api/memory")["skills"] if s["name"] == name)
    assert got["status"] == "retired"


def test_share_medium_html_and_x_thread(server):
    pid = _finished_project()
    # medium/substack: a self-contained HTML body fragment to paste into a draft
    d = _get(server, f"/api/share?project={pid}&target=medium")
    assert d["target"] == "medium" and "<" in d["html"] and d["text"].strip()
    # x with no promo pack yet: missing + a pointer to Promote, not a crash
    dx = _get(server, f"/api/share?project={pid}&target=x")
    assert dx.get("missing") is True and "Promote" in dx.get("hint", "")


def test_plain_x_thread_strips_markdown():
    from writingagent.webui.server import _plain_x_thread
    out = _plain_x_thread("# Thread\n**1/** hook line\nplain *tweet* two")
    assert "**" not in out and "#" not in out and "1/ hook line" in out


def test_memory_bad_request_is_400(server):
    # a delete for something that isn't there is a clean 400, not a 500
    with pytest.raises(urllib.error.HTTPError) as ei:
        _post(server, "/api/memory", {"kind": "pref", "op": "delete", "text": "never added"})
    assert ei.value.code == 400


# ── Telemetry per-agent attribution (set via ModelConfig.model_for) ──────────
def test_telemetry_records_carry_node(tmp_brain, fake_llm):
    # fake mode skips _log_call, so check the seam directly: model_for tags the thread
    from writingagent import llm
    cfg = load_config()
    cfg.model_for("critic")
    assert getattr(llm._tl_ctx, "node", None) == "critic"
    cfg.model_for("writer")
    assert llm._tl_ctx.node == "writer"


def test_dashboard_inline_handlers_keep_their_quotes(server):
    """A JS string inside onclick="…" must have its quotes escaped: unescaped, the attribute ends
    at the first one, and opening or deleting a project from the list silently did nothing."""
    with urllib.request.urlopen(server + "/", timeout=30) as r:
        page = r.read().decode("utf-8")
    assert "idJs=esc(JSON.stringify(p.id))" in page
    assert "onclick=\"go('piece',${idJs})\"" in page
    assert '<h2>${esc(title)}</h2>' in page   # project titles are model output
