# Poland recruiting reports: MCP server

Search 2025-2026 reports on engineering/IT recruiting in Poland (justjoin.it, No Fluff Jobs, Hays, Antal, ABSL and others).

## Tools
| Tool | What it does |
|---|---|
| `search_quotes(query, years, all_years, verbatim_only, limit)` | Keyword search across all reports, grouped by year |
| `list_years()` | Shows which years have material |
| `list_reports()` | Lists reports with publisher, edition year, data years, confidence |
| `get_report(slug)` | Full note for one report |

## Year behaviour
- `search_quotes` will not run without `years` (or `all_years=True`). It returns a question for the user instead.
- The server `instructions` also tell the model to ask the user for the year(s) first and to offer two years for year-over-year comparison.
- A server cannot prompt the user itself. It relies on the client model following these instructions. The tool-level refusal is the backstop.
- Most reports published in 2026 describe 2025 data. Year tags come from the file's `data_years`, overridden by years mentioned in the excerpt text (a heuristic).

## Run
```bash
uv sync            # or: uv pip install "mcp>=2"
uv run server.py   # stdio
```

Claude Desktop config (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "poland-recruiting": {
      "command": "uv",
      "args": ["--directory", "/ABSOLUTE/PATH/TO/poland-recruiting-mcp", "run", "server.py"]
    }
  }
}
```

## Limits
- Most excerpts are summaries written from search results, not verbatim quotes. They are labelled. Only two short verbatim quotes are included (`## Verbatim quotes` sections). Add more from the primary reports, short and with attribution.
- Search is simple keyword scoring, not semantic.
- Year coverage is thin outside 2025-2026.
- Run over stdio, this works on each user's own machine. Wider access needs HTTP hosting, which is not set up here.

## Updating
Add or edit markdown files in `data/`. Frontmatter fields used: `name`, `edition_year`, `data_years`, `publisher`, `sources`, `confidence`, `search: false` (to exclude a file).

## Public hosting (remote MCP over HTTPS)
```bash
MCP_TRANSPORT=http PORT=8080 uv run server.py   # serves http://localhost:8080/mcp (stateless streamable HTTP)
docker build -t poland-recruiting-mcp . && docker run -p 8080:8080 poland-recruiting-mcp   # untested here
```
Deploy the Dockerfile to any container host that gives you an HTTPS URL on the default port 443. Your connector URL is `https://YOUR-HOST/mcp`.
Users add it in Claude under Settings > Connectors > Add custom connector. Team and Enterprise plans need an Owner to add it for the organization.
Before announcing it publicly, read the security notes in the setup guide: no auth means anyone can call it, so keep the data public-safe and add rate limiting at the host.
