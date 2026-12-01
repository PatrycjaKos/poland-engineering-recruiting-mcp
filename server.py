"""MCP server for the Poland engineering recruiting reports (2025-2026).

Tools: list_years, list_reports, search_quotes, get_report.
Searching requires the caller to name the year(s). If none is given, the tool
returns a question to put to the user instead of results.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path

from mcp.server import MCPServer

DATA_DIR = Path(__file__).parent / "data"
YEAR_RE = re.compile(r"\b(20(?:19|2[0-7]))\b")
STOP = set(
    "a an and are as at be by for from has have in is it of on or that the this to was were with what how "
    "did do does about than then their they them vs per".split()
)

INSTRUCTIONS = """\
Reference data: 2025-2026 reports on engineering/IT recruiting in Poland.

YEAR RULE (important): before calling search_quotes, ask the user which year or years they want
(e.g. "2025", "2026", or both to compare year over year). Do not guess the year. If the user
already named a year or asked for a comparison, use it. Note for the user: most reports published
in 2026 describe 2025 data, so ask whether they mean the data year or the publication year when it
matters. Pass several years to compare them. Use all_years=True only if the user asks for everything.

Honesty rules: results are excerpts from compiled notes (summaries) unless labelled VERBATIM.
Always cite the report and its source URL. Figures from different publishers use different
methods and are not directly comparable; say so when comparing years across sources.
"""

mcp = MCPServer("poland-recruiting-reports", instructions=INSTRUCTIONS)


# ---------------------------------------------------------------- data loading
@dataclass
class Chunk:
    report: str
    title: str
    text: str
    section: str
    years: set[int]
    verbatim: bool
    tokens: list[str] = field(default_factory=list)


@dataclass
class Report:
    slug: str
    meta: dict
    body: str
    chunks: list[Chunk]


def _parse_frontmatter(raw: str) -> tuple[dict, str]:
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", raw, re.S)
    if not m:
        return {}, raw
    meta: dict = {}
    key = None
    for line in m.group(1).splitlines():
        if re.match(r"^\s+-\s+", line) and key:
            meta.setdefault(key, []).append(re.sub(r"^\s+-\s+", "", line).strip())
        elif ":" in line:
            key, _, val = line.partition(":")
            key, val = key.strip(), val.strip()
            if val.startswith("[") and val.endswith("]"):
                meta[key] = [v.strip() for v in val[1:-1].split(",") if v.strip()]
            elif val:
                meta[key] = val
            else:
                meta[key] = []
    return meta, m.group(2)


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[\w%]+", text.lower()) if t not in STOP and len(t) > 1]


def _chunk(slug: str, meta: dict, body: str) -> list[Chunk]:
    default_years = {int(y) for y in meta.get("data_years", []) if str(y).isdigit()}
    title = next((l[2:].strip() for l in body.splitlines() if l.startswith("# ")), slug)
    chunks: list[Chunk] = []
    section, verbatim = "", False
    buf: list[str] = []

    def flush() -> None:
        text = "\n".join(buf).strip()
        buf.clear()
        if not text or text.startswith("|---") or set(text) <= set("|- "):
            return
        years = {int(y) for y in YEAR_RE.findall(text)} or default_years
        chunks.append(Chunk(slug, title, text, section, years, verbatim, _tokens(f"{section} {text}")))

    for line in body.splitlines():
        if line.startswith("#"):
            flush()
            section = line.lstrip("#").strip()
            verbatim = section.lower().startswith("verbatim")
        elif line.startswith("- ") or line.startswith("|"):
            flush()
            buf.append(line)
        elif line.startswith(("  ", "\t")) and buf:
            buf.append(line)
        elif line.strip():
            flush()
            buf.append(line)
        else:
            flush()
    flush()
    return chunks


def _load() -> dict[str, Report]:
    reports: dict[str, Report] = {}
    for path in sorted(DATA_DIR.glob("*.md")):
        meta, body = _parse_frontmatter(path.read_text(encoding="utf-8"))
        slug = meta.get("name", path.stem)
        reports[slug] = Report(slug, meta, body, _chunk(slug, meta, body))
    return reports


REPORTS = _load()
ALL_CHUNKS = [c for r in REPORTS.values() if r.meta.get("search") != "false" for c in r.chunks]
DF: dict[str, int] = {}
for _c in ALL_CHUNKS:
    for _t in set(_c.tokens):
        DF[_t] = DF.get(_t, 0) + 1


def _years_available() -> dict[int, int]:
    counts: dict[int, int] = {}
    for c in ALL_CHUNKS:
        for y in c.years:
            counts[y] = counts.get(y, 0) + 1
    return dict(sorted(counts.items()))


def _score(query_tokens: list[str], chunk: Chunk, phrase: str) -> float:
    if not query_tokens:
        return 0.0
    n = len(ALL_CHUNKS)
    score = 0.0
    for q in query_tokens:
        idf = math.log(1 + n / (1 + DF.get(q, 0)))
        tf = sum(1 for t in chunk.tokens if t == q or (len(q) >= 5 and t.startswith(q[:5])))
        score += idf * (1 + math.log(tf)) if tf else 0.0
    if phrase and phrase in chunk.text.lower():
        score *= 1.5
    return score


def _fmt(c: Chunk) -> str:
    meta = REPORTS[c.report].meta
    kind = "VERBATIM QUOTE" if c.verbatim else "summary note (not a verbatim quote)"
    src = meta.get("sources", [""])
    src_url = src[0] if isinstance(src, list) and src else ""
    text = c.text.lstrip("- ").strip()
    return (
        f"[{kind}] {text}\n"
        f"  - Report: {c.title} | {meta.get('publisher', '?')} | edition {meta.get('edition_year', '?')} "
        f"| years in excerpt: {', '.join(map(str, sorted(c.years)))} | confidence: {meta.get('confidence', '?')}\n"
        f"  - Source: {src_url} (slug: {c.report})"
    )


# ---------------------------------------------------------------------- tools
@mcp.tool()
def list_years() -> str:
    """Show which years the reports cover and how much material exists per year.

    Call this to tell the user what is available before asking which year(s) they want.
    """
    counts = _years_available()
    lines = [f"- {y}: {n} excerpts" for y, n in counts.items() if y >= 2022]
    return (
        "Years with material (excerpt counts, a rough measure of coverage):\n"
        + "\n".join(lines)
        + "\n\nCoverage is strongest for 2025 and 2026. Earlier years appear only as comparison points "
        "inside those reports (for example posting counts for 2022-2024). Most reports published in "
        "2026 describe 2025 data, so ask the user whether they mean the data year or the publication year."
    )


@mcp.tool()
def list_reports() -> str:
    """List all reports with publisher, edition year, data years and confidence."""
    out = []
    for r in REPORTS.values():
        m = r.meta
        out.append(
            f"- {r.slug}: {m.get('publisher', '?')} | edition {m.get('edition_year', '?')} | "
            f"data years {', '.join(m.get('data_years', []))} | confidence: {m.get('confidence', '?')}"
        )
    return "\n".join(out)


@mcp.tool()
def search_quotes(
    query: str,
    years: list[int] | None = None,
    all_years: bool = False,
    verbatim_only: bool = False,
    limit: int = 6,
) -> str:
    """Search excerpts across all Poland recruiting reports.

    IMPORTANT: ask the user which year(s) they want BEFORE calling this tool, and pass them in
    `years` (for example [2025] or [2025, 2026] to compare year over year). If `years` is empty and
    `all_years` is False, no search runs and a question for the user is returned instead.

    Args:
        query: Keywords, e.g. "junior hiring", "AI salaries", "remote work".
        years: Years to search, e.g. [2025, 2026]. Several years return results grouped by year.
        all_years: Only True if the user explicitly wants all years.
        verbatim_only: Return only exact quotes. Few exist; most excerpts are summary notes.
        limit: Max results per year (default 6).
    """
    avail = _years_available()
    if not years and not all_years:
        listing = ", ".join(str(y) for y in avail if y >= 2024)
        return (
            "NO SEARCH RUN: the year is missing. Ask the user: which year or years should I search "
            f"(available: {listing})? They can name two to compare year over year, e.g. 2025 and 2026. "
            "Note that most reports published in 2026 describe 2025 data. Then call this tool again with `years`."
        )

    qtokens = _tokens(query)
    phrase = query.lower().strip()
    targets = sorted(avail) if all_years else sorted(set(years or []))
    if all_years:
        targets = [y for y in targets if y >= 2022]

    sections: list[str] = []
    for y in targets:
        pool = [c for c in ALL_CHUNKS if y in c.years and (c.verbatim or not verbatim_only)]
        scored = sorted(((_score(qtokens, c, phrase), c) for c in pool), key=lambda x: -x[0])
        hits = [c for s, c in scored if s > 0][:limit]
        if not hits:
            note = "no matching excerpts"
            if y not in avail:
                note += " (this year is not covered by the reports)"
            sections.append(f"## {y}\n{note}.")
        else:
            sections.append(f"## {y}\n" + "\n\n".join(_fmt(c) for c in hits))

    footer = (
        "\n\nNotes: excerpts come from compiled notes and are summaries unless labelled VERBATIM. "
        "Figures from different publishers use different methods (job boards vs surveys vs recruiter data) "
        "and are not directly comparable. Verify against the primary report before quoting."
    )
    if len(targets) > 1:
        footer += (
            " For year-over-year comparison, prefer figures from the same publisher; "
            "only some reports include prior-year numbers."
        )
    return "\n\n".join(sections) + footer


@mcp.tool()
def get_report(slug: str) -> str:
    """Return the full text of one report note by slug (see list_reports)."""
    r = REPORTS.get(slug)
    if not r:
        return f"Unknown slug '{slug}'. Available: {', '.join(REPORTS)}"
    return r.body.strip()


if __name__ == "__main__":
    import os

    if os.environ.get("MCP_TRANSPORT", "stdio") == "http":
        # Public/remote mode: stateless streamable HTTP at /mcp. The host's TLS proxy provides https.
        mcp.run(
            transport="streamable-http",
            host="0.0.0.0",
            port=int(os.environ.get("PORT", "8080")),
            stateless_http=True,
        )
    else:
        mcp.run(transport="stdio")
