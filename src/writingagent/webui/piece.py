"""One piece as the dashboard shows it: text in blocks, sources, claim checks, saved drafts.

Everything is read from the project folder, so a piece looks the same while it is being
written, after a restart, and when another surface wrote it. Nothing here calls a model.

A finished article carries no [N] markers (they are stripped at assembly), but each section's
committed draft under versions/ still has them. `_mark` puts them back for display by matching
sentences, so a claim can be traced to its source. A sentence that was reworked beyond
recognition simply gets no marker.
"""
from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

from .. import brain, polish
from ..brain import ArticlePaths, BookPaths

_MATCH = 0.6                      # share of words two sentences must have in common to be the same claim
_HEADING = re.compile(r"#{1,6} \S")
_LIST = re.compile(r"\s*(?:[-*+]|\d+\.) \S")
_IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)[^)]*\)\s*")
_MARKS = re.compile(r"((?:[ \t]?\[\d+\](?!\())+)")
_LATE_MARKS = re.compile(r"([.!?])((?:[ \t]?\[\d+\](?!\())+)")
_SENTENCE = re.compile(r"\S.*?(?:[.!?][\"'”’)\]*_]*(?=\s|\Z)|\Z)", re.DOTALL)
_VERSION = re.compile(r"(section_|ch)(\d{2,})\.v(\d+)\.md")
_VERSION_HEADER = re.compile(r"\A<!-- v\d+(?: · (.*?))? -->\n")
_REF_ROW = re.compile(r"(?m)^\s*\d+\.\s+\*\*(\d+)\*\*\s*·\s*([^·]+?)\s*·\s*\[(.*?)\]\((https?://[^)\s]+)\)")


def split_blocks(text: str) -> list[dict]:
    """Markdown as a list of {kind, raw}. Every `raw` is an exact slice of `text`, which is
    what lets an edit replace one block and nothing else."""
    lines = text.split("\n")
    out: list[dict] = []
    start, fence = None, False

    def close(end: int) -> None:
        nonlocal start
        if start is None:
            return
        raw = "\n".join(lines[start:end])
        first = raw.lstrip()
        kind = ("code" if first.startswith("```") else "list" if _LIST.match(raw)
                else "image" if _IMAGE.fullmatch(raw.strip()) else "quote" if first.startswith("> ")
                else "table" if first.startswith("|") else "text")
        # Blank lines between items don't end a list: keep it one block, or numbering restarts.
        if kind == "list" and out and out[-1]["kind"] == "list":
            out[-1]["raw"] = "\n".join(lines[out[-1]["_at"]:end])
        else:
            out.append({"kind": kind, "raw": raw, "_at": start})
        start = None

    for i, ln in enumerate(lines):
        if ln.lstrip().startswith("```"):
            if not fence and start is None:
                start = i
            fence = not fence
            if not fence:
                close(i + 1)
        elif fence:
            continue
        elif not ln.strip() or re.fullmatch(r"\s*-{3,}\s*|\s*<!--.*-->\s*", ln):
            close(i)
        elif _HEADING.match(ln):
            close(i)
            out.append({"kind": "heading", "raw": ln, "_at": i})
        elif start is None:
            start = i
    close(len(lines))
    for b in out:
        del b["_at"]
    return out


def _words(sentence: str) -> tuple[str, ...]:
    return tuple(re.findall(r"\w+", _MARKS.sub("", sentence).lower()))


def _cited(text: str) -> list[tuple[tuple[str, ...], str]]:
    """(words, "[1][3]") for each sentence of a drafted section that cites something."""
    text = _LATE_MARKS.sub(r"\2\1", text)     # "claim. [3]" cites the sentence before it
    out = []
    for block in split_blocks(text):
        if block["kind"] in ("text", "list", "quote"):
            for m in _SENTENCE.finditer(block["raw"]):
                nums = list(dict.fromkeys(re.findall(r"\[(\d+)\](?!\()", m.group())))
                if nums:
                    out.append((_words(m.group()), "".join(f"[{n}]" for n in nums)))
    return out


def _mark(raw: str, cited: list) -> str:
    """`raw` with source markers put back after the sentences that had them."""
    out, at = [], 0
    for m in _SENTENCE.finditer(raw):
        words = _words(m.group())
        if len(words) < 4 or not cited:
            continue
        have = set(words)

        def score(c, have=have):
            other = set(c[0])
            return len(have & other) / (len(have | other) or 1)
        best = max(cited, key=score)
        if best[0] == words or score(best) >= _MATCH:
            cited.remove(best)
            body = m.group()
            cut = m.start() + len(body.rstrip(" \"'”’)]*_").rstrip(".!?"))
            out += [raw[at:cut], best[1]]
            at = cut
    return "".join(out) + raw[at:]


def _versions(paths) -> list[dict]:
    d = paths.root / "versions"
    out = []
    for f in sorted(d.glob("*.md")) if d.exists() else []:
        m = _VERSION.fullmatch(f.name)
        if m:
            with open(f, encoding="utf-8") as fh:
                h = _VERSION_HEADER.match(fh.readline())
            out.append({"name": f.name, "unit": int(m.group(2)), "v": int(m.group(3)),
                        "label": (h.group(1) if h else "") or "draft", "at": f.stat().st_mtime})
    out.sort(key=lambda v: (v["unit"], v["v"]))
    return out


def _version_text(paths, v: dict) -> str:
    return _VERSION_HEADER.sub("", brain.read_text(paths.root / "versions" / v["name"]) or "")


def _blocks(text: str, cited: list | None = None, editable_in: str | None = None) -> list[dict]:
    out = []
    for b in split_blocks(text):
        if b["kind"] == "image":
            if m := _IMAGE.fullmatch(b["raw"].strip()):
                b.update(alt=m.group(1), src=m.group(2))
        if cited and b["kind"] in ("text", "list", "quote"):
            b["text"] = _mark(b["raw"], cited)
        b["edit"] = b["kind"] != "image" and (editable_in or "").count(b["raw"]) == 1
        out.append(b)
    return out


def _heading_of(blocks: list[dict]) -> str:
    return re.sub(r"^#+ ", "", blocks[0]["raw"]) if blocks and blocks[0]["kind"] == "heading" else ""


def _article_parts(ms: str) -> tuple[str, list[str], str]:
    """(header, section bodies, references) of an assembled article. A rule inside a section
    keeps its text with that section, so nothing in the file goes missing on screen."""
    header: list[str] = []
    units: list[str] = []
    refs: list[str] = []
    for part in ms.split("\n\n---\n\n"):
        s = re.sub(r"^(?:-{3,}\s*)+", "", part.strip()).strip()
        if refs or s.startswith("## References"):
            refs.append(s)
        elif s.startswith("## "):
            units.append(s)
        elif units:
            units[-1] += "\n\n---\n\n" + s
        else:
            header.append(s)
    return "\n\n".join(header), units, "\n\n".join(refs)


def _sources(paths, ms: str) -> list[dict]:
    """The numbered source list, with the influence score the finished References gave each."""
    scored = {url: (int(score), date.strip(), title)
              for score, date, title, url in _REF_ROW.findall(ms)}
    rows = brain.read_json(paths.sources_json) or [
        {"title": title, "url": url, "date": date} for url, (_s, date, title) in scored.items()]
    out = []
    for n, s in enumerate(rows, 1):
        url = str(s.get("url") or "")
        score, date, _t = scored.get(url, (None, "", ""))
        date = str(s.get("date") or date or "")
        out.append({"n": n, "title": s.get("title") or url, "url": url,
                    "site": (urlparse(url).hostname or "").removeprefix("www."),
                    "date": "" if date.lower() in ("n.d.", "n/a") else date,
                    "influence": score, "authority": polish.source_authority(url)})
    return out


def _review(paths, state: dict, n: int) -> dict | None:
    if not state.get("pending_review"):
        return None
    if state.get("review_kind") == "consolidation":
        return {"kind": "consolidation", "issues": []}
    crit = brain.read_json(paths.eval_of(n)) or {}
    return {"kind": "unit", "n": n, "confidence": crit.get("confidence"),
            "issues": [{"what": b.get("detail", ""), "fix": b.get("fix", "")}
                       for b in crit.get("blocking") or []]}


def view(uid: str, pid: str) -> dict:
    """Everything the piece page needs. Raises FileNotFoundError for an unknown project."""
    art = ArticlePaths(pid, uid)
    article = art.run_state.exists()
    paths = art if article else BookPaths(pid, uid)
    state = brain.read_json(paths.run_state)
    if state is None:
        raise FileNotFoundError(f"no project '{pid}'")
    ms = brain.read_text(paths.manuscript) or ""
    if isinstance(paths, ArticlePaths):
        plan = brain.read_json(paths.outline_json) or {}
        planned = [s.get("heading", "") for s in plan.get("sections") or []]
    else:
        plan = brain.read_json(paths.root / "plan.json") or {}
        planned = [c.get("title", "") for c in
                   (brain.read_json(paths.root / "toc.json") or {}).get("chapters") or []]
    versions = _versions(paths)
    newest: dict[int, dict] = {}
    committed: dict[int, dict] = {}
    for v in versions:
        newest[v["unit"]] = v
        if v["label"] == "committed":
            committed[v["unit"]] = v

    header = ""
    assembled: list[str] = []
    if article and ms:
        header, assembled, _refs = _article_parts(ms)
    current = state.get("current_section" if article else "current_chapter") or 0
    writing = state.get("phase") in ("sections", "chapters")
    units = []
    for n in range(1, max(len(planned), len(assembled)) + 1):
        unit: dict = {"n": n, "heading": planned[n - 1] if n <= len(planned) else "", "state": "planned",
                "blocks": []}
        done = assembled[n - 1] if n <= len(assembled) else brain.read_text(paths.ch(n))
        if done is not None:
            # Book chapters number their sources per chapter, so only articles can be traced.
            cited = (_cited(_version_text(paths, committed[n]))
                     if article and n in committed and not _MARKS.search(done) else None)
            own = brain.read_text(paths.ch(n))
            if own is None:
                own = done.split("\n\n---\n\n")[0]
            unit.update(state="done", blocks=_blocks(done, cited, own))
        elif writing and n == current and n in newest:
            text = brain.read_text(paths.ch_draft(n)) or _version_text(paths, newest[n])
            unit.update(state="drafting", draft=newest[n]["v"], label=newest[n]["label"],
                        blocks=_blocks(text))
        unit["heading"] = _heading_of(unit["blocks"]) or unit["heading"]
        units.append(unit)
    if ms and not article:            # front and back matter exist only in the assembled book
        units = _around_chapters(ms, units)

    angle = re.search(r"(?m)^\*([^*].*)\*$", header)
    title = re.search(r"(?m)^# (.+)$", header)
    checks = brain.read_json(paths.root / "claims.json") or {}
    thesis = brain.read_json(paths.root / "thesis.json") or {}
    return {
        "id": pid, "mode": "article" if article else "book", "phase": state.get("phase", "?"),
        "title": (title.group(1) if title else plan.get("title")) or pid,
        "angle": angle.group(1) if angle else plan.get("angle") or plan.get("premise") or "",
        "claim": thesis.get("claim") or "", "author": state.get("author") or "",
        "sample": bool(state.get("sample")), "quality": state.get("quality") or "",
        "words": polish.prose_word_count(ms), "minutes": polish.read_time_min(ms) if ms else 0,
        "committed": state.get("committed", 0), "total": len(planned),
        "can_rewrite": not article or not assembled or len(assembled) == len(planned),
        "units": units, "sources": _sources(paths, ms),
        "traced": article, "checks": checks, "deep": bool(state.get("deep_research")),
        "review": _review(paths, state, current),
    }


def _around_chapters(ms: str, units: list[dict]) -> list[dict]:
    first = units[0]["blocks"][0]["raw"] if units and units[0]["blocks"] else None
    last = units[-1]["blocks"][-1]["raw"] if units and units[-1]["blocks"] else None
    if not first or not last or first not in ms or last not in ms:
        return units
    front, back = ms[:ms.index(first)], ms[ms.rindex(last) + len(last):]
    extra = {"state": "done", "heading": ""}
    return ([{**extra, "n": 0, "blocks": _blocks(front)}] if front.strip(" -\n") else []) + units + (
        [{**extra, "n": 0, "blocks": _blocks(back)}] if back.strip(" -\n") else [])


def history(uid: str, pid: str) -> list[dict]:
    """Saved drafts, by unit, with word counts."""
    art = ArticlePaths(pid, uid)
    paths = art if art.run_state.exists() else BookPaths(pid, uid)
    if not paths.run_state.exists():
        raise FileNotFoundError(f"no project '{pid}'")
    return [{**v, "words": len(_version_text(paths, v).split())} for v in _versions(paths)]


def image_path(root: Path, src: str) -> Path | None:
    """A figure of this project (images/<name>), or None."""
    m = re.fullmatch(r"images/([\w.\- ]+\.(?:svg|png|jpe?g|gif|webp))", src, re.IGNORECASE)
    p = root / "images" / m.group(1) if m else None
    return p if p and p.is_file() else None
