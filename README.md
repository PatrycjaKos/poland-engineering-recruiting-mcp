# Poland engineering recruiting reports: a Claude connector

An MCP server that lets Claude search 2025-2026 reports on engineering and IT hiring in Poland (job boards, recruitment firms, industry bodies, regulation). It always asks which year you want, so you can compare year over year.

Built by [@PatrycjaKos](https://github.com/PatrycjaKos) with Claude (Anthropic).

## Try it in Claude (about a minute)

**Connector address:**
```
https://poland-engineering-recruiting-mcp.onrender.com/mcp
```

1. In Claude, open **Settings → Connectors → Add custom connector**.
2. Paste the address above (keep the `/mcp` on the end), leave OAuth blank, and click **Add**.
3. In a chat, enable the connector from the **+** menu and ask a question.

Notes:
- On Team and Enterprise plans an organisation Owner adds the connector first. Free plans allow one custom connector.
- It runs on a free host, so after idle time the first request can take about a minute.
- The landing page at https://poland-engineering-recruiting-mcp.onrender.com/ repeats these steps.

**Questions to try**
- How did junior hiring change in Poland between 2025 and 2026?
- What do the reports say about remote vs hybrid work for engineers?
- Which specialisations are seeing the strongest salary growth?
- What does the Pay Transparency law require in job ads?

## What it does
| Tool | Purpose |
|---|---|
| `search_quotes(query, years, all_years, verbatim_only, limit)` | Keyword search across all reports, grouped by year |
| `list_years()` | Which years have material |
| `list_reports()` | Reports with publisher, edition year, data years, confidence |
| `get_report(slug)` | Full note for one report |

**Year handling:** the search will not run without a year. If none is given it returns a question for the user, and the server instructions tell Claude to ask first and to offer two years for comparison. Most reports published in 2026 describe 2025 data, so the data year and the publication year can differ.

## Limits (please read)
- Entries are **summaries** compiled from publisher pages and press coverage, not verbatim report text. Only a few short verbatim quotes are included and they are labelled. Each report note carries a **confidence rating** and source links. Verify against the primary report before quoting.
- Publishers use different methods, so figures are not always comparable. For example, 2025 posting growth is reported as +44%, +18% or +8.4% depending on the platform.
- Coverage is strongest for 2025 and 2026. Earlier years appear only as comparison points inside those reports.
- Search is keyword-based, not semantic.
- Several source reports are paywalled, so some notes rely on what the publisher states publicly.

## How the knowledge base grows
A weekly scheduled agent searches for new reports, checks them against a credibility checklist (named original publisher, stated date and method, Poland scope, primary source read), and opens a **pull request** with the proposed notes. Nothing is published until a human merges it. Merging redeploys the server automatically.

## Run it yourself
```bash
uv sync
uv run server.py                                   # stdio, for Claude Desktop
MCP_TRANSPORT=http PORT=8080 uv run server.py      # HTTP at http://localhost:8080/mcp
```
Claude Desktop config for stdio:
```json
{
  "mcpServers": {
    "poland-recruiting": {
      "command": "uv",
      "args": ["--directory", "/ABSOLUTE/PATH/TO/this-repo", "run", "server.py"]
    }
  }
}
```
Deploy: the `Dockerfile` runs on any container host that gives you an HTTPS URL. This one runs on Render and redeploys on every push to `main`. Set `PUBLIC_URL` to your own address so the landing page shows the right connector link.

## Add or edit reports
Add a markdown file to `data/`. Frontmatter fields: `name` (matches the filename), `edition_year`, `data_years`, `description`, `publisher`, `period`, `sources`, `confidence`, and optionally `search: false` to exclude a file from search. State the year in each bullet, because the search tool uses years in the text to filter results.

## Security
There is no login, so anyone with the URL can use it. The data is public report summaries. Don't put anything private in `data/`.
