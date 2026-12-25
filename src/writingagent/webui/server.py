"""The web dashboard's HTTP server (plan §25).

Pure stdlib: ThreadingHTTPServer + SSE. One JSON API over the same engine the TUI
drives (api.Agent / orchestrator / telemetry / trace / skills / config), plus a
single-page app served from static/index.html.

Design constraints:
- **Local, single-user**: binds 127.0.0.1 only; no auth (same trust boundary as the
  TUI on the same machine). Do NOT expose this on a network interface.
- **Other websites may not change anything**: any site the user has open can reach
  localhost, so POSTs the browser marks as cross-site are refused (CSRF). User/project
  ids are validated before they touch a path.
- **One active run at a time**: llm.run_session serializes runs process-wide anyway,
  so the job manager enforces a single live job and returns 409 for a second.
- **Never lie about state**: every view reads the on-disk brain (run_state,
  telemetry JSONL, agent_trace.jsonl) - the same files the TUI uses, so the two
  surfaces can't drift.
"""
from __future__ import annotations

import dataclasses
import json
import os
import re
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .. import brain, polish, telemetry, ui
from ..brain import ArticlePaths, BookPaths
from ..config import (
    QUALITY_PRESETS,
    VOICE_PRESETS,
    ModelConfig,
    Settings,
    _clamp_settings,
    load_config,
    load_settings,
    preset_fields,
    quality_of,
    save_config,
    save_settings,
    voice_of,
)
from . import piece

_STATIC = Path(__file__).parent / "static"
_SAMPLE = Path(__file__).parent.parent / "resources" / "sample"
_SAMPLE_ID = "sample-voice-assistant-latency"
_EVENT_CAP = 5000          # max buffered events per job (a run logs ~hundreds)
_MAX_RETAINED_JOBS = 20    # cap finished jobs kept in memory (each holds up to _EVENT_CAP events)
_RECORDS_CAP = 800         # max raw telemetry rows returned per request


# ── Jobs: background runs with buffered, replayable event streams ─────────────
class _Control:
    """Duck-typed run control consumed by orchestrator._apply_run_control."""

    def __init__(self):
        self.pause = False

    def take_manual(self) -> bool:
        return False


class Job:
    def __init__(self, kind: str, project: str | None, uid: str = ""):
        self.id = uuid.uuid4().hex[:10]
        self.uid = uid                   # '' = the configured default user
        self.kind = kind
        self.project = project
        self.status = "running"          # running | done | error | paused
        self.error = ""
        self.deleted = False             # project deleted under this job (see _purge_deleted)
        self.unwound = False             # the worker thread has really stopped
        self.control = _Control()
        self.events: list[dict] = []
        self.cond = threading.Condition()

    def emit(self, event: dict) -> None:
        with self.cond:
            # The cap drops log noise, never the terminal event clients wait for.
            if len(self.events) < _EVENT_CAP or event.get("t") == "done":
                self.events.append(event)
            self.cond.notify_all()

    def log(self, *parts) -> None:
        line = " ".join(str(p) for p in parts)
        self.emit({"t": "log", "line": line})

    def finish(self, status: str, error: str = "") -> None:
        # Idempotent: delete-while-running and the worker's finally both call finish.
        # Status and event change together, or _events could see "finished" and close the
        # stream before the done event was appended. (Condition's lock is reentrant.)
        with self.cond:
            if self.status != "running":
                return
            self.status = status
            self.error = error
            self.emit({"t": "done", "status": status, "error": error,
                       "project": self.project})


class JobManager:
    def __init__(self):
        self.jobs: dict[str, Job] = {}
        self.lock = threading.Lock()

    def active(self) -> Job | None:
        with self.lock:
            return next((j for j in self.jobs.values() if j.status == "running"), None)

    def snapshot(self) -> list[Job]:
        """The jobs as a list, safe to iterate while another request starts one."""
        with self.lock:
            return list(self.jobs.values())

    def _prune(self) -> None:
        """Cap retained finished jobs so a long-lived dashboard doesn't accumulate thousands
        of buffered event dicts (and an ever-growing /api/state payload). Running jobs are
        always kept; the oldest finished jobs beyond the cap are dropped. Caller holds the lock."""
        finished = [jid for jid, j in self.jobs.items() if j.unwound]
        for jid in finished[:max(0, len(finished) - _MAX_RETAINED_JOBS)]:  # dict is insertion-ordered
            del self.jobs[jid]

    def start(self, kind: str, project: str | None, body, uid: str = "") -> Job:
        """Run `body(job)` on a daemon thread. Raises RuntimeError if a job is live."""
        with self.lock:
            if any(j.status == "running" for j in self.jobs.values()):
                raise RuntimeError("a job is already running - one run at a time")
            # Wait out a deleted run: its cleanup must not hit a new project of the same name.
            if any(j.deleted and not j.unwound for j in self.jobs.values()):
                raise RuntimeError("the deleted run is still stopping - try again in a moment")
            self._prune()
            job = Job(kind, project, uid)
            self.jobs[job.id] = job

        def _run():
            try:
                body(job)
                job.finish("paused" if job.control.pause else "done")
            except Exception as e:  # noqa: BLE001 - surface, never kill the server
                job.finish("error", f"{type(e).__name__}: {e}")
            if job.deleted:
                _purge_deleted(job)
            job.unwound = True
        threading.Thread(target=_run, name=f"webui-{kind}", daemon=True).start()
        return job


_jobs = JobManager()


def _purge_deleted(job: Job) -> None:
    """A run can only stop between steps, so one whose project was deleted may write files
    back while unwinding. Remove what it left once the worker is finished."""
    from .. import orchestrator
    try:
        orchestrator.delete_book(job.uid or _uid(), job.project or "")
    except Exception:  # noqa: BLE001 - usually nothing was written back
        pass


# ── Engine helpers ─────────────────────────────────────────────────────────────
def _uid() -> str:
    return load_settings().default_user


def _req_user(params: dict) -> str:
    """The request's user id (default: the configured one), refusing anything that could
    address a path outside the brain dir."""
    uid = params.get("user") or _uid()
    if not brain.is_safe_id(uid):
        raise ValueError("invalid user id")
    return uid


def _req_project(params: dict) -> str:
    pid = params.get("project") or ""
    if not brain.is_safe_id(pid):
        raise ValueError("invalid project id")
    return pid


def _agent(uid: str, **overrides):
    """An api.Agent on the settings saved right now. WRITINGAGENT_PROVIDER outranks the
    saved provider, as in the CLI."""
    from .. import api
    if os.getenv("WRITINGAGENT_PROVIDER"):
        overrides["provider"] = os.environ["WRITINGAGENT_PROVIDER"]
    return api.Agent(user=uid, **overrides)


def _run_config(uid: str):
    """(cfg, settings) as saved right now, applied to the LLM layer - so a provider, timeout
    or fallback changed in Settings takes effect on the next job, not the next restart."""
    agent = _agent(uid)
    agent._apply_runtime()
    return agent.models, agent.settings


def _paths(uid: str, pid: str):
    art = ArticlePaths(pid, uid)
    return art if art.run_state.exists() else BookPaths(pid, uid)


def _title(root) -> str:
    """The piece's human title (articles: outline.json, books: plan.json) - '' when absent."""
    for name in ("outline.json", "plan.json"):
        data = brain.read_json(root / name) or {}
        if data.get("title"):
            return str(data["title"])
    return ""


def _project_overview(uid: str) -> list[dict]:
    from .. import orchestrator
    out = []
    for pid, ptype in brain.list_projects(uid):
        try:
            st = orchestrator.status(uid, pid)
        except Exception:  # noqa: BLE001 - a corrupt project must not hide the rest
            st = {}
        is_article = ptype == "article"
        cur, tot = (("current_section", "num_sections") if is_article
                    else ("current_chapter", "num_chapters"))
        paths = _paths(uid, pid)
        ms = brain.read_text(paths.manuscript) or ""
        out.append({
            "id": pid, "title": _title(paths.root),
            "mode": ptype, "phase": st.get("phase", "?"),
            "unit": st.get(cur), "total_units": st.get(tot),
            "committed": st.get("committed", 0),
            "pending_review": bool(st.get("pending_review")),
            "agentic": st.get("controller") == "agentic",
            "words": polish.prose_word_count(ms) if ms else 0,
            "sample": bool(st.get("sample")),
            "updated": paths.run_state.stat().st_mtime if paths.run_state.exists() else 0,
        })
    return out


def _options() -> dict:
    """Selectable option lists for the Settings dropdowns + restyle (register/persona/
    emotion) and the export format set - every enum setting becomes a dropdown."""
    from .. import emotions, fields, images, personas, providers, registers, search
    return {
        "registers": list(registers.names()),
        "personas": list(personas.names()),
        "emotions": list(emotions.names()),
        "fields": list(fields.names()),
        "export_formats": ["pdf", "epub", "html", "docx", "txt", "md"],
        "citation_styles": ["influence", "numeric", "apa", "mla", "chicago", "ap", "none"],
        "search_providers": list(search.PROVIDERS),
        "image_sources": list(images.image_sources()),
        "modes": ["article", "book"],
        "cost_modes": ["standard", "budget"],
        "agentic_policies": ["default", "llm", "trace"],
        "diagram_engines": ["auto", "d2", "builtin"],
        "providers": list(providers.names()),
    }


def _setup(s: Settings) -> dict:
    """Whether a real run could start now, and what the first-run screen offers if not."""
    from .. import providers
    from ..shell.branding import _FIRST_RUN_CHOICES, SIGNUP_URLS, _active_provider, _provider_needs_key
    s = dataclasses.replace(s, provider=os.getenv("WRITINGAGENT_PROVIDER") or s.provider)
    active = _active_provider(s)
    return {
        "ready": not _provider_needs_key(s),
        "demo": bool(os.getenv("WRITINGAGENT_FAKE")),
        "provider": active.id if active else s.provider,
        "provider_name": active.name if active else s.provider,
        "home": str(brain.HOME),
        "hosts": [{"id": p.id, "name": p.name, "note": p.notes, "url": SIGNUP_URLS.get(p.id, ""),
                   "has_key": bool(providers.api_key_for(p)), "pick": p.id in _FIRST_RUN_CHOICES}
                  for p in providers._PROVIDERS
                  if p.key_env and not p.local and p.id not in ("custom", "bedrock", "azure")],
    }


def _mask(v: str) -> str:
    """Show only the last 4 chars of a key, so the UI can confirm what's set without leaking it."""
    v = v or ""
    return ("•" * max(0, min(len(v) - 4, 12)) + v[-4:]) if v else ""


def _key_envs() -> set[str]:
    """Every env var the UI is allowed to write - the model hosts', search backends', and
    keyed image sources' key vars. A setkey for anything outside this set is rejected."""
    from .. import images, providers, search
    envs: set[str] = set()
    for p in providers._PROVIDERS:
        envs.update(p.key_env)
    for b in search._BACKENDS.values():
        envs.add(b.key_env)
    for ib in images._IMG_BACKENDS.values():
        if ib.key_env:
            envs.add(ib.key_env)
    return envs


def _keys_payload() -> dict:
    """Masked key status for every model host + keyed search + keyed image provider."""
    import os

    from .. import images, providers, search
    hosts = []
    for p in providers._PROVIDERS:
        if p.local or p.id in ("custom", "bedrock", "azure") or not p.key_env:
            continue   # local servers / gateways don't take a single first-party key
        val = providers.api_key_for(p) or ""
        hosts.append({"id": p.id, "name": p.name, "env": p.key_env[0],
                      "set": bool(val), "masked": _mask(val)})
    searches = []
    for name, b in search._BACKENDS.items():
        val = os.getenv(b.key_env, "")
        searches.append({"id": name, "name": name, "env": b.key_env,
                         "set": bool(val), "masked": _mask(val)})
    # only the keyed image sources need a row; openverse/wikimedia are keyless
    imgs = []
    for name, ib in images._IMG_BACKENDS.items():
        if not ib.key_env:
            continue
        val = os.getenv(ib.key_env, "")
        imgs.append({"id": name, "name": ib.label, "env": ib.key_env,
                     "set": bool(val), "masked": _mask(val)})
    return {"hosts": hosts, "search": searches, "images": imgs}


def _themes() -> dict:
    # STOPS feeds the web palette renderer (distinct dark surfaces per theme);
    # hex-only fields are applied as CSS vars, Rich colour names (e.g. grey54) are skipped.
    keep = ("GOLD", "GOLD_HI", "INK", "PARCH", "DIM", "RULE", "ERR",
            "ON_CLR", "OFF_CLR", "DESC", "STOPS")
    return {name: {k.lower(): v for k, v in t.items() if k in keep}
            for name, t in ui.THEMES.items()}


def _settings_payload(s: Settings) -> list[dict]:
    out = []
    for f in dataclasses.fields(s):
        v = getattr(s, f.name)
        out.append({"name": f.name, "value": v,
                    "type": ("bool" if isinstance(v, bool)
                             else "int" if isinstance(v, int)
                             else "float" if isinstance(v, float) else "str")})
    return out


def _apply_setting(field: str, value) -> Settings:
    s = load_settings()
    valid = {f.name: f for f in dataclasses.fields(Settings)}
    if field not in valid:
        raise ValueError(f"unknown setting '{field}'")
    # Coerce by the field's DECLARED type (its default), never the current runtime value:
    # a value corrupted to the wrong type (e.g. default_user saved as an int) must not make
    # every future write coerce the same wrong way.
    fld = valid[field]
    declared = fld.default if fld.default is not dataclasses.MISSING else getattr(s, field)
    if isinstance(declared, bool):
        value = value if isinstance(value, bool) else str(value).lower() in ("1", "true", "yes", "on")
    elif isinstance(declared, int):
        value = int(value)
    elif isinstance(declared, float):
        value = float(value)
    else:
        value = str(value)
    setattr(s, field, value)
    s = _clamp_settings(s)
    save_settings(s)
    return s


def _apply_preset(quality: str, voice: str) -> Settings:
    """Make a quality and/or voice choice the default for new pieces."""
    fields = preset_fields(quality, voice)
    if not fields:
        raise ValueError("choose a quality or a voice")
    s = load_settings()
    for name, value in fields.items():
        setattr(s, name, value)
    save_settings(s)
    return s


def _models_offered(pid: str) -> list[str]:
    """The model names a host lists for this key. Free: no tokens. Raises if the key is refused."""
    from openai import OpenAI

    from .. import providers
    p = providers.REGISTRY[providers.resolve(pid)]
    key = providers.api_key_for(p)
    headers = dict(getattr(p, "headers", ()) or ())
    if p.id == "anthropic":      # its /models route wants its own headers, not a bearer token
        headers |= {"x-api-key": key or "", "anthropic-version": "2023-06-01"}
    client = OpenAI(base_url=providers.base_url_for(p), api_key=key or "not-needed",
                    default_headers=headers or None, timeout=15, max_retries=1)
    if p.id == "openrouter":     # lists its models to anyone, so ask about the key itself
        client.get("/key", cast_to=object)
    return [m.id.removeprefix("models/") for m in client.models.list().data]


def _connect(body: dict) -> dict:
    """First-run setup: save a host's key, check it, and make that host the one that writes.

    The bundled model names are OpenRouter's. Any other host needs one of its own, so the reply
    lists what the host offers (`choose`) until the request names a `model`."""
    from .. import providers
    from ..shell.branding import _write_env_key
    p = providers.REGISTRY.get(providers.resolve(body.get("provider") or ""))
    if p is None or not p.key_env:
        raise ValueError("unknown model host")
    key = "".join((body.get("key") or "").split())
    before = os.environ.get(p.key_env[0])
    if key:
        os.environ[p.key_env[0]] = key           # live for the check, saved only if it passes
    elif not providers.api_key_for(p):
        raise ValueError(f"paste your {p.name} key first")
    model = (body.get("model") or "").strip()
    offered, listed = [], True
    try:
        offered = _models_offered(p.id)
    except Exception as e:  # noqa: BLE001 - tell a refused key from a host that can't list models
        status = getattr(e, "status_code", None)
        if status not in (404, 405, 501):
            if key:
                os.environ.pop(p.key_env[0], None)
                if before is not None:
                    os.environ[p.key_env[0]] = before
            raise ValueError(f"{p.name} refused that key. Check it and try again."
                             if status in (400, 401, 403) else
                             f"couldn't reach {p.name}: {str(e)[:160]}") from e
        listed = False
    persisted = bool(_write_env_key(p.key_env[0], key)) if key else True

    cfg = load_config()
    if model:
        cfg.set_all(model)
        cfg.set_fallback("")                     # the old fallback belongs to the old host
        save_config(cfg)
    elif p.id == "openrouter":                   # the bundled names are OpenRouter's own
        if listed and cfg.default not in offered:
            save_config(ModelConfig.bundled())
    elif not listed or cfg.default not in offered:
        return {"ok": True, "choose": sorted(offered), "provider": p.id, "persisted": persisted}
    _apply_setting("provider", p.id)
    from .. import llm
    llm.configure_provider(p.id)
    return {"ok": True, "choose": None, "provider": p.id, "persisted": persisted}


def _add_sample(uid: str) -> str:
    """Put the bundled example article in the library as an ordinary, deletable piece."""
    import shutil
    paths = ArticlePaths(_SAMPLE_ID, uid)
    if paths.run_state.exists():
        return _SAMPLE_ID
    ms = (_SAMPLE / "manuscript.md").read_text(encoding="utf-8")
    header, sections, _refs = piece._article_parts(ms)
    title = re.search(r"(?m)^# (.+)$", header).group(1)
    claim = re.search(r"(?m)^> (.+)$", (_SAMPLE / "evidence_report.md").read_text(encoding="utf-8"))
    paths.ensure()
    shutil.copytree(_SAMPLE, paths.root, dirs_exist_ok=True)
    brain.write_json(paths.outline_json, {
        "title": title, "angle": re.search(r"(?m)^\*(.+)\*$", header).group(1),
        "target_word_count": len(ms.split()),
        "sections": [{"number": n, "heading": s.split("\n", 1)[0].removeprefix("## "), "purpose": "",
                      "include_code": "```" in s, "include_image": "](images/" in s}
                     for n, s in enumerate(sections, 1)]})
    if claim:
        brain.write_json(paths.root / "thesis.json", {"claim": claim.group(1)})
    brain.write_json(paths.run_state, {
        "uid": uid, "article_id": _SAMPLE_ID, "mode": "article", "phase": "done", "sample": True,
        "num_sections": len(sections), "committed": len(sections), "current_section": len(sections) + 1,
        "pending_review": False, "autonomous": True})
    return _SAMPLE_ID


# Artifact whitelist: name -> relative path under the project root. promo/* and
# versions/* resolve dynamically but stay inside the root (checked) and inside
# a fixed suffix set - the server must never become a file browser.
_ARTIFACTS = {
    "manuscript": "manuscript.md",
    "thesis": "thesis.md",
    "evidence": "evidence_report.md",
    "seo": "seo_report.md",
    "table_read": "table_read.md",
    "eval": "eval_report.md",
    "keywords": "keywords.json",
    "outline": "outline.md",
    "toc": "toc.md",
    "cohesion": "cohesion_report.md",
}
_ART_RASTER = {".png", ".jpg", ".jpeg", ".gif", ".webp"}   # binary; served as a data-URI <img>
_ART_OK_SUFFIX = {".md", ".json", ".txt", ".jsonl", ".svg"} | _ART_RASTER
_ART_DYN = re.compile(r"^(promo|versions|restyled|images)/[\w.\- ]+$")


def _artifact_path(root: Path, name: str) -> Path | None:
    rel = _ARTIFACTS.get(name) or (name if _ART_DYN.match(name) else None)
    if not rel:
        return None
    p = (root / rel).resolve()
    try:
        p.relative_to(root.resolve())
    except ValueError:
        return None
    return p if (p.suffix in _ART_OK_SUFFIX and p.exists()) else None


def _artifact_list(root: Path) -> list[str]:
    have = [k for k, rel in _ARTIFACTS.items() if (root / rel).exists()]
    for sub in ("promo", "restyled"):
        have += [f"{sub}/{p.name}" for p in sorted((root / sub).glob("*.md"))]
    return have


def _trace_records(uid: str, pid: str) -> list[dict]:
    from .. import agentic
    try:
        return agentic.trace.read(_paths(uid, pid))
    except Exception:  # noqa: BLE001 - no trace (non-agentic run) is normal
        return []


def _plain_x_thread(md: str) -> str:
    """The promo X-thread markdown as paste-ready plain text: drop headers and bold/italic
    markers, keep the tweets and their separators."""
    import re
    out = []
    for ln in md.splitlines():
        ln = re.sub(r"^#+\s*", "", ln)                 # markdown headers
        ln = re.sub(r"\*\*(.+?)\*\*", r"\1", ln)       # **bold**
        ln = re.sub(r"(?<!\*)\*(?!\*)(.+?)\*", r"\1", ln)  # *italics*
        out.append(ln)
    return "\n".join(out).strip()


def _evals(uid: str, pid: str) -> dict:
    p = _paths(uid, pid)
    state = brain.read_json(p.run_state) or {}
    per_attempt = []
    # articles: eval_*.json in the root; books: eval/chNN.json
    files = p.eval.glob("ch*.json") if isinstance(p, BookPaths) else p.root.glob("eval_*.json")
    for f in sorted(files):
        d = brain.read_json(f)
        if d:
            per_attempt.append(d)
    return {"scores": state.get("scores") or [], "insights": state.get("insights") or [],
            "attempts": per_attempt,
            "eval_report": brain.read_text(p.root / "eval_report.md") or ""}


def _memory(uid: str) -> dict:
    """Everything the agent remembers about one user, for the Memory view: the five
    memory types (profile, learned skills, watch-list, standing preferences, voice
    exemplars) with the stats and bodies the UI needs to display and manage them."""
    from .. import retrieval
    from .. import skills as skills_mod
    rows = skills_mod.list_skills(uid)          # name/status/stats, frontmatter-accurate
    bodies = {}                                 # name -> full md, keyed to match rows[].name
    d = brain.skills_dir(uid)
    if d.exists():
        for p in sorted(d.glob("*.md")):
            text = p.read_text(encoding="utf-8")
            fm = retrieval._parse_frontmatter(text)
            bodies[str(fm.get("name") or p.stem)] = text
    return {
        "profile": brain.read_text(brain.user_profile(uid)) or "",
        "skills": rows,
        "skill_bodies": bodies,
        "watch_list": brain.read_text(brain.watch_list(uid)) or "",
        "preferences": brain.list_preferences(uid),
        "voice": brain.list_voice(uid),
    }


def _memory_op(uid: str, body: dict) -> dict:
    """Mutate one memory item. Dispatched on (kind, op); every branch is a small, explicit
    write so the Memory UI can add/edit/delete without a generic file-write surface."""
    from .. import skills as skills_mod
    kind = body.get("kind", "")
    op = body.get("op", "")
    text = body.get("text", "")
    if kind == "profile":                        # free-text markdown; blank clears
        if text.strip():
            brain.write_text(brain.user_profile(uid), text)
        else:
            brain.user_profile(uid).unlink(missing_ok=True)
        return {"ok": True}
    if kind == "watch":
        if text.strip():
            brain.write_text(brain.watch_list(uid), text)
        else:
            brain.watch_list(uid).unlink(missing_ok=True)
        return {"ok": True}
    if kind == "pref":
        if op == "add":
            brain.record_preference(uid, text)
        elif op == "delete":
            if not brain.delete_preference(uid, text):
                raise ValueError("preference not found")
        else:
            raise ValueError(f"unknown pref op: {op}")
        return {"ok": True}
    if kind == "skill":
        name = body.get("name", "")
        if op == "status":
            if not skills_mod.set_skill_status(uid, name, body.get("status", "")):
                raise ValueError("skill not found")
        elif op == "delete":
            if not skills_mod.delete_skill(uid, name):
                raise ValueError("skill not found")
        else:
            raise ValueError(f"unknown skill op: {op}")
        return {"ok": True}
    if kind == "voice":
        if op == "add":
            name = brain.add_voice_exemplar(uid, body.get("title", ""), text)
            if not name:
                raise ValueError("paste some text to save an exemplar")
            return {"ok": True, "name": name}
        if op == "delete":
            if not brain.delete_voice_exemplar(uid, body.get("name", "")):
                raise ValueError("exemplar not found")
            return {"ok": True}
        raise ValueError(f"unknown voice op: {op}")
    raise ValueError(f"unknown memory kind: {kind}")


# ── Job bodies ─────────────────────────────────────────────────────────────────
def _emit_state(job: Job, uid: str, pid: str) -> None:
    try:
        st = brain.read_json(_paths(uid, pid).run_state) or {}
        job.emit({"t": "state", "state": {k: st.get(k) for k in (
            "phase", "committed", "current_section", "current_chapter",
            "num_sections", "num_chapters", "pending_review")}})
    except Exception:  # noqa: BLE001
        pass


def _job_log(job: Job, uid: str):
    """A log callback that also snapshots run state after every line."""
    def log(*parts):
        job.log(*parts)
        if job.project:
            _emit_state(job, uid, job.project)
    return log


def _finish_piece(job: Job, cfg, settings, uid: str, pid: str, log) -> None:
    """The `write` tail: auto seo+promote (LOCAL artifacts only - never posts
    anywhere) + md/html export, only for a FINISHED run."""
    from .. import orchestrator
    st = orchestrator.status(uid, pid)
    if st.get("phase") != "done":
        log(f"run paused ({st.get('phase')}) - resume it from the Library when ready")
        return
    if getattr(settings, "auto_promote", True):
        try:
            orchestrator.apply_seo(cfg, uid, pid, log=log)
            orchestrator.build_promo_pack(cfg, uid, pid, log=log)
        except Exception as e:  # noqa: BLE001
            log(f"[promote] skipped ({type(e).__name__})")
    for fn in ("export_md", "export_html"):
        try:
            getattr(orchestrator, fn)(uid, pid, log=log)
        except Exception as e:  # noqa: BLE001 - export deps may be missing
            log(f"[export] {fn[7:]} failed ({type(e).__name__})")


def _job_start(job: Job, payload: dict) -> None:
    """Create a project from a picked approach and run it end-to-end."""
    from .. import api, orchestrator
    from .. import schemas as S
    uid = payload.get("user") or _uid()
    mode = payload.get("mode") or load_settings().mode
    log = _job_log(job, uid)
    # Per-piece choices - applied to THIS run's settings only, so a specific piece can differ
    # from the global defaults. Whitelisted.
    _PIECE = {"register", "field", "citation_style", "persona", "emotion", "seo_keyword"}
    overrides = {k: v for k, v in (payload.get("overrides") or {}).items()
                 if k in _PIECE and isinstance(v, str) and v.strip()}
    if overrides:
        log("overrides for this piece: " + ", ".join(f"{k}={v}" for k, v in overrides.items()))
    quality = payload.get("quality") or ""
    overrides = {**preset_fields(quality, payload.get("voice") or ""), **overrides}
    agent = _agent(uid, **overrides)
    raw = payload.get("approach") or {}
    schema = S.ArticleAngle if mode == "article" else S.Direction
    approach = api.Approach(index=1, title=raw.get("title", ""),
                            summary=raw.get("angle", raw.get("premise", "")),
                            raw=schema(**raw))
    log(f"creating {mode} from angle: {approach.title!r}...")
    project = agent.create(
        payload.get("topic", ""), mode=mode, approach=approach,
        units=int(payload["units"]) if payload.get("units") else None,
        requirements=(payload.get("intake") or "").strip() or None,
        author=(payload.get("author") or "").strip() or None,
        autonomous=not payload.get("ask"))
    if quality in QUALITY_PRESETS:       # so a resume, from anywhere, keeps this piece's level
        run_state = _paths(uid, project.id).run_state
        brain.write_json(run_state, {**(brain.read_json(run_state) or {}), "quality": quality})
    job.project = project.id
    job.emit({"t": "project", "project": project.id})
    log(f"project '{project.id}' created - running...")
    cfg, settings = _run_config(uid)
    orchestrator.run(cfg, uid, project.id, log=log, control=job.control)
    _finish_piece(job, cfg, settings, uid, project.id, log)


def _job_resume(job: Job, payload: dict) -> None:
    from .. import orchestrator
    uid = payload.get("user") or _uid()
    pid = job.project or ""
    log = _job_log(job, uid)
    cfg, settings = _run_config(uid)
    orchestrator.run(cfg, uid, pid, log=log, control=job.control,
                     force=bool(payload.get("force")))
    _finish_piece(job, cfg, settings, uid, pid, log)


def _job_approve(job: Job, payload: dict) -> None:
    """Take a part that was waiting for the author as it is, then carry on writing."""
    from .. import orchestrator
    uid = payload.get("user") or _uid()
    cfg, _settings = _run_config(uid)
    log = _job_log(job, uid)
    if orchestrator.approve_escalation(cfg, uid, job.project, log=log) is None:
        raise ValueError("nothing is waiting for a decision")
    _job_resume(job, payload)


def _job_action(job: Job, payload: dict) -> None:
    """One-off project actions that may take LLM time: evaluate/seo/promote/
    evidence/tableread/export/polish."""
    from .. import orchestrator
    uid = payload.get("user") or _uid()
    pid, action = job.project or "", payload.get("action")
    log = _job_log(job, uid)
    cfg, settings = _run_config(uid)
    if action == "evaluate":
        r = orchestrator.evaluate_project(cfg, uid, pid, log=log)
        job.emit({"t": "result", "scores": r["scores"], "metrics": r["metrics"],
                  "summary": r["summary"]})
    elif action == "seo":
        orchestrator.apply_seo(cfg, uid, pid,
                               keyword=payload.get("keyword", ""), log=log)
    elif action == "promote":
        orchestrator.build_promo_pack(cfg, uid, pid,
                                      formats=payload.get("formats"), log=log)
    elif action == "evidence":
        orchestrator.build_evidence_report(uid, pid, log=log)
    elif action == "tableread":
        orchestrator.run_table_read(cfg, uid, pid,
                                    persona=payload.get("persona"), log=log)
    elif action == "restyle":
        voice = preset_fields(voice=payload.get("voice") or "")
        out = orchestrator.build_restyle(cfg, uid, pid, register=payload.get("register", ""),
                                         persona=voice.get("persona") or payload.get("persona", ""),
                                         emotion=payload.get("emotion", ""), log=log)
        if not out:   # the rewrite lost too much text (or never came back): nothing was saved
            raise RuntimeError("The rewrite came back incomplete, so it was not saved. Try again.")
        job.emit({"t": "result", "path": str(out)})
    elif action == "revise":
        n = int(payload.get("unit") or 0)
        orchestrator.snapshot_unit(uid, pid, n)
        orchestrator.revise_unit(cfg, uid, pid, n, (payload.get("instruction") or "").strip(), log=log)
    elif action == "polish":
        orchestrator.repolish_manuscript(uid, pid, settings, log=log)
    elif action == "export":
        fmt = payload.get("format", "md")
        out = _export(uid, pid, fmt, log=log)
        job.emit({"t": "result", "path": str(out)})
    else:
        raise ValueError(f"unknown action '{action}'")


def _export(uid: str, pid: str, fmt: str, log=lambda *_a: None):
    from .. import orchestrator
    if fmt not in brain.EXPORT_DELIVERABLE_BY_FORMAT:
        raise ValueError(f"unknown export format '{fmt}'")
    return getattr(orchestrator, f"export_{fmt}")(uid, pid, log=log)


# ── HTTP layer ─────────────────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    server_version = "WritingAgentWeb/1.0"
    protocol_version = "HTTP/1.1"

    # -- plumbing ---------------------------------------------------------------
    def log_message(self, fmt, *args):  # quiet the default stderr access log
        pass

    def _json(self, obj, status: int = 200) -> None:
        data = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _err(self, msg: str, status: int = 400) -> None:
        self._json({"error": msg}, status)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except ValueError:
            return {}

    def _cross_site(self) -> bool:
        """Whether a browser says another website sent this request.

        Uses the browser's own verdict rather than comparing Host and Origin, which would
        refuse a dashboard reached through a reverse proxy. Clients that don't send the
        header (curl, scripts, older browsers) are let through.
        """
        return self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site")

    # -- GET --------------------------------------------------------------------
    def do_GET(self):  # noqa: N802 - http.server API
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        route = u.path
        try:
            if route in ("/", "/index.html"):
                return self._static("index.html", "text/html; charset=utf-8")
            if route.startswith("/static/"):
                return self._static_file(route[len("/static/"):])
            if route == "/api/state":
                return self._state()
            if route == "/api/project":
                return self._project(q)
            if route == "/api/piece":
                return self._json(piece.view(_req_user(q), _req_project(q)))
            if route == "/api/history":
                return self._json({"versions": piece.history(_req_user(q), _req_project(q))})
            if route == "/api/image":
                return self._image(q)
            if route == "/api/download":
                return self._download(q)
            if route == "/api/artifact":
                return self._artifact(q)
            if route == "/api/trace":
                return self._json({"records": _trace_records(_req_user(q), _req_project(q))})
            if route == "/api/rejected":
                return self._rejected(q)
            if route == "/api/evals":
                return self._json(_evals(_req_user(q), _req_project(q)))
            if route == "/api/telemetry":
                return self._telemetry(q)
            if route == "/api/memory":
                return self._json(_memory(_req_user(q)))
            if route == "/api/keys":
                return self._json(_keys_payload())
            if route == "/api/share":
                return self._share(q)
            if route == "/api/events":
                return self._events(q)
            return self._err("not found", 404)
        except BrokenPipeError:
            pass
        except ValueError as e:         # a rejected id
            self._err(str(e), 400)
        except FileNotFoundError as e:
            self._err(str(e), 404)
        except Exception as e:  # noqa: BLE001 - one bad request must not kill the server
            try:
                self._err(f"{type(e).__name__}: {e}", 500)
            except Exception:  # noqa: BLE001
                pass

    def _static(self, name: str, ctype: str) -> None:
        p = _STATIC / name
        data = p.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    _STATIC_TYPES = {".woff2": "font/woff2", ".css": "text/css; charset=utf-8",
                     ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml",
                     ".png": "image/png", ".ico": "image/x-icon"}

    def _static_file(self, rel: str) -> None:
        """Serve a whitelisted asset from the static dir (fonts/css/js only).
        Path-traversal guarded: the resolved file must stay inside _STATIC and
        carry a known asset suffix - the server is not a file browser."""
        p = (_STATIC / rel).resolve()
        try:
            p.relative_to(_STATIC.resolve())
        except ValueError:
            return self._err("forbidden", 403)
        if not p.is_file() or p.suffix not in self._STATIC_TYPES:
            return self._err("not found", 404)
        # Assets are content-stable for a session; fonts especially benefit from caching.
        self._file(p, self._STATIC_TYPES[p.suffix], {"Cache-Control": "public, max-age=86400"})

    def _file(self, p: Path, ctype: str, headers: dict) -> None:
        data = p.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _image(self, q: dict) -> None:
        """One of the piece's own figures. The sandbox keeps an SVG opened directly from
        running script on this origin."""
        p = piece.image_path(_paths(_req_user(q), _req_project(q)).root, q.get("src", ""))
        if not p:
            return self._err("no such figure", 404)
        import mimetypes
        self._file(p, mimetypes.guess_type(p.name)[0] or "application/octet-stream",
                   {"Cache-Control": "no-store", "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'"})

    def _download(self, q: dict) -> None:
        """The file the last export wrote."""
        uid, pid, fmt = _req_user(q), _req_project(q), q.get("format", "")
        name = brain.EXPORT_DELIVERABLE_BY_FORMAT.get(fmt)
        p = brain.resolve_export_dir(uid, pid) / name if name else None
        if not p or not p.is_file():
            return self._err("export it first", 404)
        self._file(p, "application/octet-stream",
                   {"Cache-Control": "no-store", "Content-Disposition": f'attachment; filename="{pid}.{fmt}"'})

    def _state(self) -> None:
        s = load_settings()
        cfg = load_config()
        active = _jobs.active()
        self._json({
            "user": s.default_user,
            "theme": s.theme,
            "themes": _themes(),
            "options": _options(),
            "settings": _settings_payload(s),
            "setup": _setup(s),
            "quality": quality_of(s),
            "voice": voice_of(s),
            "voices": list(VOICE_PRESETS),
            "samples": len(brain.list_voice(s.default_user)),
            "models": {"default": cfg.default, "fallback": cfg.fallback,
                       "nodes": cfg.to_dict()["nodes"]},
            "projects": _project_overview(s.default_user),
            "active_job": ({"id": active.id, "kind": active.kind,
                            "project": active.project} if active else None),
            "jobs": [{"id": j.id, "kind": j.kind, "project": j.project,
                      "status": j.status} for j in _jobs.snapshot()],
        })

    def _project(self, q: dict) -> None:
        from .. import orchestrator
        uid, pid = _req_user(q), _req_project(q)
        p = _paths(uid, pid)
        if not p.run_state.exists() and not (p.root / "plan.json").exists():
            return self._err(f"no project '{pid}'", 404)
        state = brain.read_json(p.run_state) or {}
        self._json({
            "id": pid,
            "title": _title(p.root),
            "status": orchestrator.status(uid, pid),
            "state": state,
            "artifacts": _artifact_list(p.root),
            "has_trace": bool(_trace_records(uid, pid)),
        })

    def _artifact(self, q: dict) -> None:
        uid, pid = _req_user(q), _req_project(q)
        path = _artifact_path(_paths(uid, pid).root, q.get("name", ""))
        if not path:
            return self._err("unknown artifact", 404)
        if path.suffix.lower() in _ART_RASTER:
            # Binary image: read_text would crash. Hand the SPA an <img> data-URI it can
            # inject as-is (same code path as an inline SVG), so raster dropped-figures render.
            import base64
            import mimetypes
            media = mimetypes.guess_type(path.name)[0] or "image/png"
            b64 = base64.b64encode(path.read_bytes()).decode()
            text = (f'<img src="data:{media};base64,{b64}" '
                    f'style="max-width:100%;height:auto" alt="{path.name}">')
            return self._json({"name": q.get("name"), "text": text})
        self._json({"name": q.get("name"), "text": path.read_text(encoding="utf-8")})

    def _share(self, q: dict) -> None:
        """Platform-ready copy of the finished piece. medium/substack: a self-contained HTML
        body (images + diagrams inlined) to paste into a draft with formatting intact. x: the
        promo X-thread as plain text (needs a Promote pass first)."""
        uid, pid = _req_user(q), _req_project(q)
        target = (q.get("target") or "medium").lower()
        p = _paths(uid, pid)
        title = _title(p.root) or pid
        if target == "x":
            xt = brain.read_text(p.root / "promo" / "x-thread.md") or ""
            if not xt.strip():
                return self._json({"target": "x", "missing": True,
                                   "hint": "Run Promote to generate the X thread first."})
            return self._json({"target": "x", "title": title, "text": _plain_x_thread(xt)})
        md = brain.read_text(p.manuscript) or ""
        if not md.strip():
            return self._err("no manuscript yet — finish the run first", 404)
        from .. import export
        html = export.markdown_to_share_html(md, base_dir=str(p.root))
        self._json({"target": target, "title": title, "html": html, "text": md})

    def _rejected(self, q: dict) -> None:
        """Dropped/unused artifacts for review (plan §26): recorded rejects (unused images)
        plus the draft-variant snapshots under versions/ that weren't the committed final."""
        from ..orchestrator.common import read_rejected
        uid, pid = _req_user(q), _req_project(q)
        p = _paths(uid, pid)
        versions = []
        vdir = p.root / "versions"
        if vdir.exists():
            versions = sorted(f.name for f in vdir.glob("*.md"))
        imgs = []
        idir = p.root / "images"
        if idir.exists():
            ms = brain.read_text(p.manuscript) or ""
            for f in sorted(idir.glob("*")):
                if f.name not in ms:                     # generated but not in the final piece
                    imgs.append(f"images/{f.name}")
        self._json({"records": read_rejected(p), "versions": versions, "unused_images": imgs})

    def _telemetry(self, q: dict) -> None:
        project = q.get("project") or None
        run_id = q.get("run_id") or None
        recs = telemetry.load_records(project)
        if run_id:
            recs = [r for r in recs if r.get("run_id") == run_id]
        self._json({"summary": telemetry.summarize(project, run_id),
                    "records": recs[-_RECORDS_CAP:]})

    def _events(self, q: dict) -> None:
        """SSE: replay the job's buffered events, then stream live ones."""
        job = _jobs.jobs.get(q.get("job", ""))
        if not job:
            return self._err("unknown job", 404)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        # SSE has no Content-Length: the stream is delimited by connection close,
        # so keep-alive must be off or clients block forever after the last event.
        self.send_header("Connection", "close")
        self.close_connection = True
        self.end_headers()
        i = 0
        while True:
            with job.cond:
                while i >= len(job.events) and job.status == "running":
                    job.cond.wait(timeout=15.0)
                    if i >= len(job.events):     # keep-alive comment on idle
                        try:
                            self.wfile.write(b": ping\n\n")
                            self.wfile.flush()
                        except (BrokenPipeError, ConnectionError, OSError):
                            return
                batch = job.events[i:]
                i = len(job.events)
            for ev in batch:
                try:
                    self.wfile.write(f"data: {json.dumps(ev, default=str)}\n\n".encode())
                    self.wfile.flush()
                except (BrokenPipeError, ConnectionError, OSError):
                    return
            if job.status != "running" and i >= len(job.events):
                return

    # -- POST -------------------------------------------------------------------
    def do_POST(self):  # noqa: N802 - http.server API
        route = urlparse(self.path).path
        body = self._body()                       # always drained, or keep-alive breaks
        if self._cross_site():
            return self._err("forbidden", 403)
        try:
            if route == "/api/preset":
                s = _apply_preset(body.get("quality", ""), body.get("voice", ""))
                return self._json({"ok": True, "settings": _settings_payload(s),
                                   "quality": quality_of(s), "voice": voice_of(s)})
            if route == "/api/connect":
                return self._json(_connect(body))
            if route == "/api/sample":
                return self._json({"project": _add_sample(_req_user(body))})
            if route == "/api/passage":
                return self._passage(body)
            if route == "/api/export":
                return self._json({"path": str(_export(_req_user(body), _req_project(body),
                                                       body.get("format", "")))})
            if route == "/api/plan":
                return self._plan(body)
            if route == "/api/start":
                preset_fields(body.get("quality") or "", body.get("voice") or "")   # refuse a typo now
                return self._start_job("start", None, _job_start, body)
            if route == "/api/resume":
                return self._start_job("run", _req_project(body), _job_resume, body)
            if route == "/api/action":
                return self._start_job(body.get("action", "action"),
                                       _req_project(body), _job_action, body)
            if route == "/api/pause":
                return self._pause(body)
            if route == "/api/review":
                return self._review(body)
            if route == "/api/settings":
                s = _apply_setting(body.get("field", ""), body.get("value"))
                return self._json({"ok": True, "settings": _settings_payload(s),
                                   "quality": quality_of(s), "voice": voice_of(s)})
            if route == "/api/models":
                return self._models(body)
            if route == "/api/setkey":
                return self._setkey(body)
            if route == "/api/testkey":
                return self._testkey(body)
            if route == "/api/delete":
                return self._delete(body)
            if route == "/api/memory":
                return self._json(_memory_op(_req_user(body), body))
            return self._err("not found", 404)
        except FileNotFoundError as e:  # e.g. a review for a project that doesn't exist
            self._err(str(e), 404)
        except RuntimeError as e:       # job already running
            self._err(str(e), 409)
        except ValueError as e:         # a bad/rejected request (e.g. memory validation)
            self._err(str(e), 400)
        except Exception as e:  # noqa: BLE001
            self._err(f"{type(e).__name__}: {e}", 500)

    def _plan(self, body: dict) -> None:
        agent = _agent(_req_user(body))
        approaches = agent.plan(body.get("topic", ""),
                                mode=body.get("mode") or None)
        self._json({"approaches": [
            {"index": a.index, "title": a.title, "summary": a.summary,
             "hook": a.hook, "audience": a.audience, "tone": a.tone,
             "raw": a.raw.model_dump()} for a in approaches]})

    def _start_job(self, kind: str, project: str | None, fn, body: dict) -> None:
        job = _jobs.start(kind, project, lambda j: fn(j, body), uid=_req_user(body))
        self._json({"job": job.id, "kind": kind, "project": project})

    def _pause(self, body: dict) -> None:
        job = _jobs.jobs.get(body.get("job", ""))
        if not job:
            return self._err("unknown job", 404)
        if job.status != "running":
            return self._err(f"job is {job.status}, not running", 400)
        job.control.pause = True
        # Immediate feedback in the live log (pause itself lands after the current
        # write/critique step — model calls can't be aborted mid-token).
        job.log("[i] pause requested — finishing the current step, then stopping (resumable)")
        self._json({"ok": True})

    def _passage(self, body: dict) -> None:
        """Edit in place: `suggest` a rewrite (writes nothing), `apply` one, or `restore` a draft."""
        from .. import orchestrator
        uid, pid, op = _req_user(body), _req_project(body), body.get("op")
        if _jobs.active():                       # a run may be writing the same files
            raise RuntimeError("something is being written - wait for it to finish or pause it")
        if op == "suggest":
            cfg, _settings = _run_config(uid)
            return self._json(orchestrator.suggest_passage(
                cfg, uid, pid, int(body.get("unit") or 0), body.get("before") or "",
                body.get("instruction") or ""))
        if op == "apply":
            orchestrator.apply_passage(uid, pid, int(body.get("unit") or 0),
                                       body.get("before") or "", body.get("after") or "")
        elif op == "restore":
            orchestrator.restore_version(uid, pid, body.get("version") or "")
        else:
            raise ValueError(f"unknown passage op: {op}")
        self._json({"ok": True})

    def _review(self, body: dict) -> None:
        """Answer a part that is waiting for the author. `approve` takes it as it is; an
        instruction sends it back. With `resume` the writing carries on straight away."""
        from .. import orchestrator
        if body.get("approve"):
            return self._start_job("run", _req_project(body), _job_approve, body)
        if body.get("resume") and _jobs.active():   # don't record an answer we can't act on
            raise RuntimeError("a job is already running - one run at a time")
        orchestrator.record_instruction(
            _req_user(body), _req_project(body),
            int(body.get("unit", 0)), body.get("instruction", ""))
        if body.get("resume"):
            return self._start_job("run", _req_project(body), _job_resume, body)
        self._json({"ok": True})

    def _models(self, body: dict) -> None:
        cfg = load_config()
        node, slug = body.get("node", ""), (body.get("slug") or "").strip()
        if not slug:
            return self._err("missing model slug")
        if node == "default":
            cfg.set_default(slug)
        elif node == "all":
            cfg.set_all(slug)
        else:
            cfg.set_node(node, slug)
        save_config(cfg)
        self._json({"ok": True, "models": cfg.to_dict()})

    def _setkey(self, body: dict) -> None:
        """Write an API key to .env in the agent home (shared with the TUI). Only known key
        env vars are accepted - no arbitrary environment writes from the browser."""
        env = (body.get("env") or "").strip()
        val = (body.get("value") or "").strip()
        if env not in _key_envs():
            return self._err(f"unknown key variable '{env}'", 400)
        if not val:
            return self._err("empty key", 400)
        from ..shell.branding import _write_env_key
        path = _write_env_key(env, val)   # sets it live AND persists to .env when writable
        self._json({"ok": True, "env": env, "masked": _mask(val), "persisted": bool(path)})

    def _testkey(self, body: dict) -> None:
        """Verify a key with a real, cheap probe: a free /models list for a model host, a
        1-result live search for a search provider. Returns {ok, detail} - never raises."""
        import os
        kind, pid = body.get("kind", ""), body.get("id", "")
        try:
            if kind == "search":
                from .. import search
                b = search._BACKENDS.get(pid)
                if not b:
                    return self._json({"ok": False, "detail": "unknown search provider"})
                if not os.getenv(b.key_env):
                    return self._json({"ok": False, "detail": "no key set"})
                res = b.fn("connectivity test", 1)
                return self._json({"ok": True, "detail": f"reached it - {len(res)} result(s)"})
            if kind == "image":
                from .. import images
                ib = images._IMG_BACKENDS.get(pid)
                if not ib:
                    return self._json({"ok": False, "detail": "unknown image source"})
                if ib.key_env and not os.getenv(ib.key_env):
                    return self._json({"ok": False, "detail": "no key set"})
                res = images.fetch_source(pid, "landscape", 1)
                return self._json({"ok": True, "detail": f"reached it - {len(res)} image(s)"})
            from .. import providers
            p = providers.REGISTRY.get(providers.resolve(pid))
            if p is None:
                return self._json({"ok": False, "detail": "unknown host"})
            key = providers.api_key_for(p)
            if key is None and not p.local:
                return self._json({"ok": False, "detail": "no key set"})
            _models_offered(p.id)   # 401 on a bad key; otherwise fine and free (no tokens)
            return self._json({"ok": True, "detail": "key accepted"})
        except Exception as e:  # noqa: BLE001 - a failed probe is a result, not a 500
            msg = str(e)
            hint = "bad key" if "401" in msg or "auth" in msg.lower() else "no /models probe (key may still be valid)" if "404" in msg else msg[:160]
            self._json({"ok": False, "detail": hint})

    def _delete(self, body: dict) -> None:
        """Permanently delete a project at any phase (draft, running, finished).

        If a live job is writing that project, request a pause and finish the job so
        the Live run view doesn't keep a ghost stream. Disk delete may still fail
        on Windows if a file is locked mid-write — caller sees a clear error.
        """
        from .. import orchestrator
        pid = body.get("project", "")
        if body.get("confirm") != pid:
            return self._err("confirm must equal the project id")
        uid = _req_user(body)
        # Stop any in-flight job for this project (ongoing runs).
        for job in _jobs.snapshot():
            if job.status == "running" and job.project == pid:
                job.control.pause = True
                job.deleted = True
                try:
                    job.log("[i] project deleted — stopping run")
                except Exception:  # noqa: BLE001
                    pass
                # Mark finished so EventSource clients close; the worker may still
                # unwind, but the UI no longer treats it as live.
                if job.status == "running":
                    job.finish("error", "project deleted")
        try:
            orchestrator.delete_book(uid, pid)
        except FileNotFoundError:
            return self._err(f"no project '{pid}'", 404)
        except PermissionError as e:
            return self._err(str(e), 409)
        except ValueError as e:
            return self._err(str(e), 400)
        self._json({"ok": True})


def _load_env() -> None:
    """Load API keys from the agent home's .env (and a dev checkout's own .env) into the
    process — the same thing the CLI does — so the dashboard picks up keys written by the Keys
    tab / setkey even when it's launched directly (not via the console script), and after a
    restart. No override: an already-set environment variable wins."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()                       # nearest .env above this package (dev checkouts)
    load_dotenv(brain.HOME / ".env")    # the agent home (written by setkey); no override


def serve(port: int = 8787, *, open_browser: bool = True, log=print) -> None:
    """Start the dashboard on 127.0.0.1:`port` (blocking). Ctrl-C to stop."""
    _load_env()                         # so real runs work with a key from .env, not just live
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.daemon_threads = True
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
    log(f"Writing Agent web dashboard: {url}  (local only - Ctrl-C to stop)")
    if open_browser:
        import webbrowser
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        log("\nstopped.")
    finally:
        httpd.server_close()


def make_server(port: int = 0) -> ThreadingHTTPServer:
    """A non-blocking server handle for tests (port 0 = ephemeral)."""
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.daemon_threads = True
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    # tests read the bound port from httpd.server_address; wait for readiness
    time.sleep(0.05)
    return httpd
