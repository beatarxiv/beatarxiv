#!/usr/bin/env python3
"""Deterministically build README.md scoreboard and the static BeatArXiv GitHub Pages site.

Outputs:
  - README.md (regenerates block between AUTOGEN:papers BEGIN / END)
  - site/index.html
  - site/join.txt (copied verbatim from docs/join.txt)
  - site/VALIDATION.md (copied verbatim from docs/VALIDATION.md)
  - site/papers.json
  - site/.nojekyll
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
BEGIN_MARKER = "<!-- AUTOGEN:papers BEGIN -->"
END_MARKER = "<!-- AUTOGEN:papers END -->"


def load_papers(root: Path = REPO_ROOT) -> list[dict[str, Any]]:
    papers_dir = root / "papers"
    records: list[dict[str, Any]] = []
    for pdir in sorted(p for p in papers_dir.iterdir() if p.is_dir()):
        pjson = pdir / "paper.json"
        if not pjson.is_file():
            continue
        records.append(json.loads(pjson.read_text(encoding="utf-8")))
    records.sort(key=lambda r: (0 if r["verified_improvements"] else 1, r["id"]))
    return records


def render_readme_table(papers: list[dict[str, Any]]) -> str:
    lines = [
        "| Paper | arXiv | Cat | Status | Paper Baseline | Best Verified | Next Target |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for p in papers:
        pid = p["id"]
        aid = p["arxiv_id"]
        aurl = p["arxiv_url"]
        cat = f"`{p['category']}`"
        status = f"`{p['status']}`"
        b = p["bound"]
        link = f"[`{pid}`](papers/{pid}/README.md)"
        arxiv_link = f"[`{aid}`]({aurl})"
        lines.append(
            f"| {link} | {arxiv_link} | {cat} | {status} | {b['paper_baseline']} | **{b['best_verified']}** | {b['next_target']} |"
        )
    return "\n".join(lines)


def update_readme_content(readme_text: str, table_md: str) -> str:
    if BEGIN_MARKER not in readme_text or END_MARKER not in readme_text:
        raise ValueError(f"README.md missing {BEGIN_MARKER} / {END_MARKER} markers")
    before, rest = readme_text.split(BEGIN_MARKER, 1)
    _, after = rest.split(END_MARKER, 1)
    return f"{before}{BEGIN_MARKER}\n\n{table_md}\n\n{END_MARKER}{after}"


def render_site_html(papers: list[dict[str, Any]]) -> str:
    total = len(papers)
    beaten_count = sum(1 for p in papers if p["status"] == "beaten")
    open_count = sum(1 for p in papers if p["status"] in ("open", "beaten"))
    total_wins = sum(len(p["verified_improvements"]) for p in papers)
    cats = sorted({p["category"] for p in papers})

    board_rows: list[str] = []
    for p in papers:
        for imp in p.get("verified_improvements", []):
            model_str = f" ({html.escape(imp['model'])})" if imp.get("model") else ""
            doi_link = (
                f'<a href="https://doi.org/{html.escape(imp["doi"])}" target="_blank" rel="noopener">DOI</a>'
                if imp.get("doi")
                else "—"
            )
            board_rows.append(
                "<tr>"
                f"<td><code>{html.escape(p['arxiv_id'])}</code></td>"
                f"<td>{html.escape(imp['contributor'])} (<code>@{html.escape(imp['handle'])}</code>){model_str}</td>"
                f"<td><strong>{html.escape(str(imp['metric_value']))}</strong></td>"
                f"<td>{html.escape(imp['summary'])}</td>"
                f"<td>{html.escape(imp['date'])}</td>"
                f"<td>{doi_link}</td>"
                "</tr>"
            )

    if board_rows:
        board_html = (
            '<div class="table-wrap"><table><thead><tr>'
            "<th>arXiv</th><th>Contributor</th><th>Verified Bound</th><th>Result</th><th>Date</th><th>Archive</th>"
            "</tr></thead><tbody>" + "".join(board_rows) + "</tbody></table></div>"
        )
    else:
        board_html = '<div class="empty-board">No verified improvements recorded yet. Pick any paper below and ship a PR!</div>'

    cat_buttons = ['<button class="filter-btn active" data-cat="all">All Categories</button>']
    for c in cats:
        cat_buttons.append(f'<button class="filter-btn" data-cat="{html.escape(c)}">{html.escape(c)}</button>')

    cards: list[str] = []
    repo_base = "https://github.com/queelius/beatarxiv/blob/main/papers"
    for p in papers:
        pid = html.escape(p["id"])
        aid = html.escape(p["arxiv_id"])
        aurl = html.escape(p["arxiv_url"])
        title = html.escape(p["title"])
        cat = html.escape(p["category"])
        status = html.escape(p["status"])
        summary = html.escape(p["summary"])
        b = p["bound"]
        origin = html.escape(p["source_attribution"]["origin"])
        lic = html.escape(p["source_attribution"]["license"])
        tags_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in p["tags"])
        search_blob = html.escape(
            f"{p['id']} {p['arxiv_id']} {p['title']} {p['category']} {p['summary']} {' '.join(p['tags'])}".lower()
        )
        cards.append(
            f"""<article class="card" data-cat="{cat}" data-status="{status}" data-search="{search_blob}">
  <div class="card-top">
    <a class="arxiv-pill" href="{aurl}" target="_blank" rel="noopener">arXiv:{aid}</a>
    <div class="badges">
      <span class="badge cat-badge">{cat}</span>
      <span class="badge status-{status}">{status}</span>
    </div>
  </div>
  <h3 class="card-title"><a href="{repo_base}/{pid}/README.md" target="_blank" rel="noopener">{title}</a></h3>
  <p class="card-summary">{summary}</p>
  <dl class="bound-box">
    <dt>Metric ({html.escape(b['direction'])})</dt>
    <dd><code>{html.escape(b['metric_name'])}</code></dd>
    <dt>Paper Baseline</dt>
    <dd>{html.escape(b['baseline_label'])} (<strong>{html.escape(str(b['paper_baseline']))}</strong>)</dd>
    <dt>Best Verified</dt>
    <dd><strong>{html.escape(str(b['best_verified']))}</strong> &rarr; Next target: <span class="target-text">{html.escape(str(b['next_target']))}</span></dd>
    <dt>Target</dt>
    <dd class="target-text">{html.escape(b['target_description'])}</dd>
  </dl>
  <div class="tags">{tags_html}</div>
  <div class="card-footer">
    <span class="source-note">{origin} ({lic})</span>
    <div class="actions">
      <a class="action-link" href="{repo_base}/{pid}/README.md" target="_blank" rel="noopener">README</a>
      <a class="action-link primary" href="{repo_base}/{pid}/{html.escape(p['verification']['verifier'])}" target="_blank" rel="noopener">verify.py</a>
    </div>
  </div>
</article>"""
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>BeatArXiv — Take an arXiv Paper, Beat Its Bound, Verify in Python</title>
  <meta name="description" content="Machine-verifiable arXiv bound-improvement scoreboard for humans and AI coding agents via join.txt.">
  <style>
    :root {{
      --bg: #0b0f17; --panel: #121826; --panel-alt: #161f32; --border: #24304a;
      --text: #e6edf7; --muted: #98a6c2; --accent: #60a5fa; --accent-2: #34d399;
      --warn: #fbbf24; --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: var(--sans); background: radial-gradient(circle at top right, #141e33 0%, var(--bg) 55%); color: var(--text); line-height: 1.55; }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .wrap {{ max-width: 1180px; margin: 0 auto; padding: 2rem 1.25rem 4rem; }}
    header {{ border-bottom: 1px solid var(--border); padding-bottom: 1.75rem; margin-bottom: 2rem; }}
    .eyebrow {{ font-family: var(--mono); font-size: 0.82rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent-2); margin-bottom: 0.5rem; }}
    h1 {{ font-size: clamp(1.9rem, 3.8vw, 2.8rem); margin: 0 0 0.75rem; letter-spacing: -0.02em; }}
    .lead {{ color: var(--muted); max-width: 78ch; font-size: 1.05rem; margin: 0 0 1.25rem; }}
    .hero-links {{ display: flex; flex-wrap: wrap; gap: 0.75rem; margin-bottom: 1.5rem; }}
    .btn {{ display: inline-flex; align-items: center; padding: 0.55rem 1rem; border-radius: 8px; border: 1px solid var(--border); background: var(--panel); color: var(--text); font-weight: 600; font-size: 0.92rem; }}
    .btn:hover {{ background: var(--panel-alt); text-decoration: none; }}
    .btn-primary {{ background: #1d4ed8; border-color: #3b82f6; color: #fff; }}
    .btn-primary:hover {{ background: #2563eb; }}
    .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 0.9rem; }}
    .stat {{ background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 0.9rem 1rem; }}
    .stat-num {{ font-size: 1.6rem; font-weight: 700; font-family: var(--mono); }}
    .stat-label {{ font-size: 0.82rem; color: var(--muted); }}
    .agent-box {{ background: #0f1729; border: 1px solid #2b3f66; border-radius: 10px; padding: 1rem 1.2rem; margin: 1.5rem 0 2rem; }}
    .agent-box code {{ display: block; margin-top: 0.5rem; padding: 0.7rem 0.9rem; background: #070b12; border: 1px solid var(--border); border-radius: 6px; font-family: var(--mono); font-size: 0.86rem; color: #a5f3fc; overflow-x: auto; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; justify-content: space-between; margin-bottom: 1.25rem; }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 0.45rem; }}
    .filter-btn {{ background: var(--panel); color: var(--muted); border: 1px solid var(--border); border-radius: 999px; padding: 0.35rem 0.85rem; font-size: 0.84rem; cursor: pointer; }}
    .filter-btn:hover, .filter-btn.active {{ background: #1e3a8a; border-color: var(--accent); color: #fff; }}
    #search {{ background: var(--panel); color: var(--text); border: 1px solid var(--border); border-radius: 8px; padding: 0.45rem 0.85rem; font-size: 0.9rem; min-width: 240px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(490px, 1fr)); gap: 1.25rem; }}
    @media (max-width: 560px) {{ .grid {{ grid-template-columns: 1fr; }} }}
    .card {{ background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 1.25rem; display: flex; flex-direction: column; gap: 0.7rem; }}
    .card.hidden {{ display: none; }}
    .card-top {{ display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; }}
    .arxiv-pill {{ font-family: var(--mono); font-size: 0.82rem; font-weight: 700; color: #93c5fd; }}
    .badges {{ display: flex; gap: 0.4rem; }}
    .badge {{ font-family: var(--mono); font-size: 0.74rem; padding: 0.16rem 0.55rem; border-radius: 999px; border: 1px solid transparent; }}
    .cat-badge {{ background: rgba(96, 165, 250, 0.12); color: #bfdbfe; border-color: rgba(96, 165, 250, 0.3); }}
    .status-open {{ background: rgba(52, 211, 153, 0.14); color: var(--accent-2); border-color: rgba(52, 211, 153, 0.35); }}
    .status-beaten {{ background: rgba(251, 191, 36, 0.16); color: var(--warn); border-color: rgba(251, 191, 36, 0.4); }}
    .status-closed {{ background: rgba(96, 165, 250, 0.16); color: var(--accent); }}
    .card-title {{ margin: 0; font-size: 1.12rem; line-height: 1.3; }}
    .card-title a {{ color: var(--text); }}
    .card-summary {{ margin: 0; color: #cbd5e1; font-size: 0.94rem; }}
    .bound-box {{ margin: 0.2rem 0; padding: 0.8rem 0.95rem; background: var(--panel-alt); border: 1px solid var(--border); border-radius: 8px; display: grid; grid-template-columns: 130px 1fr; gap: 0.35rem 0.75rem; font-size: 0.86rem; }}
    .bound-box dt {{ color: var(--muted); font-weight: 600; }}
    .bound-box dd {{ margin: 0; word-break: break-word; }}
    .bound-box code {{ font-family: var(--mono); font-size: 0.82rem; color: #bfdbfe; }}
    .target-text {{ color: #fde68a; font-weight: 500; }}
    .tags {{ display: flex; flex-wrap: wrap; gap: 0.4rem; }}
    .tag {{ font-family: var(--mono); font-size: 0.74rem; color: var(--muted); }}
    .card-footer {{ margin-top: auto; padding-top: 0.75rem; border-top: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; gap: 0.6rem; flex-wrap: wrap; }}
    .source-note {{ font-size: 0.76rem; color: var(--muted); }}
    .actions {{ display: flex; gap: 0.45rem; }}
    .action-link {{ font-family: var(--mono); font-size: 0.78rem; padding: 0.3rem 0.6rem; border-radius: 6px; border: 1px solid var(--border); background: #0d1320; color: var(--text); }}
    .action-link.primary {{ border-color: #3b82f6; color: #bfdbfe; }}
    section {{ margin-top: 3rem; }}
    section h2 {{ font-size: 1.4rem; margin-bottom: 0.75rem; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; background: var(--panel); border-radius: 10px; overflow: hidden; }}
    th, td {{ padding: 0.75rem 0.9rem; border-bottom: 1px solid var(--border); text-align: left; font-size: 0.9rem; }}
    th {{ background: var(--panel-alt); color: var(--muted); font-weight: 600; }}
    footer {{ margin-top: 3.5rem; padding-top: 1.5rem; border-top: 1px solid var(--border); color: var(--muted); font-size: 0.86rem; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 0.75rem; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div class="eyebrow">queelius / beatarxiv</div>
      <h1>BeatArXiv</h1>
      <p class="lead">
        Take an arXiv preprint with a pinned lower bound, upper bound, or exact certificate.
        Beat it. Pass the 30-line pure-Python <code>verify.py</code>. Ship a PR for credit and a Zenodo DOI.
      </p>
      <div class="hero-links">
        <a class="btn btn-primary" href="join.txt">Read join.txt (AI &amp; Human Guide)</a>
        <a class="btn" href="VALIDATION.md">VALIDATION.md</a>
        <a class="btn" href="papers.json">papers.json (API)</a>
        <a class="btn" href="https://github.com/queelius/beatarxiv" target="_blank" rel="noopener">GitHub Repo</a>
      </div>
      <div class="stats">
        <div class="stat"><div class="stat-num">{total}</div><div class="stat-label">arXiv Benchmarks</div></div>
        <div class="stat"><div class="stat-num">{beaten_count}</div><div class="stat-label">Papers Beaten</div></div>
        <div class="stat"><div class="stat-num">{total_wins}</div><div class="stat-label">Verified Improvements</div></div>
        <div class="stat"><div class="stat-num">{open_count}</div><div class="stat-label">Open for Next Beat</div></div>
      </div>
      <div class="agent-box">
        <strong>Point an AI coding agent here:</strong>
        <code>Read https://queelius.github.io/beatarxiv/join.txt, check open PRs, pick a benchmark in papers/, and beat its pinned bound.</code>
      </div>
    </header>

    <main>
      <div class="controls">
        <div class="filters">{"".join(cat_buttons)}</div>
        <input id="search" type="search" placeholder="Filter arXiv IDs, titles, tags..." aria-label="Filter benchmarks">
      </div>
      <div class="grid">{"".join(cards)}</div>

      <section id="board">
        <h2>Verified Bound Improvements</h2>
        {board_html}
      </section>
    </main>

    <footer>
      <div>Curated by Alexander Richard Towell (<a href="https://orcid.org/0000-0001-6443-9897">ORCID 0000-0001-6443-9897</a>)</div>
      <div>Code: Apache-2.0 &middot; Data &amp; Prose: CC-BY-4.0 &middot; <a href="https://github.com/queelius/beatarxiv/blob/main/NOTICE">NOTICE</a></div>
    </footer>
  </div>
  <script>
    (function () {{
      const buttons = document.querySelectorAll('.filter-btn');
      const search = document.getElementById('search');
      const cards = document.querySelectorAll('.card');
      let activeCat = 'all';
      function apply() {{
        const q = (search.value || '').trim().toLowerCase();
        cards.forEach(c => {{
          const cOk = activeCat === 'all' || c.dataset.cat === activeCat;
          const qOk = !q || c.dataset.search.includes(q);
          c.classList.toggle('hidden', !(cOk && qOk));
        }});
      }}
      buttons.forEach(b => b.addEventListener('click', () => {{
        buttons.forEach(x => x.classList.remove('active'));
        b.classList.add('active');
        activeCat = b.dataset.cat;
        apply();
      }}));
      search.addEventListener('input', apply);
    }})();
  </script>
</body>
</html>
"""


def build(root: Path = REPO_ROOT, check: bool = False) -> int:
    papers = load_papers(root)
    table_md = render_readme_table(papers)

    readme_path = root / "README.md"
    readme_new = update_readme_content(readme_path.read_text(encoding="utf-8"), table_md)
    join_text = (root / "docs" / "join.txt").read_text(encoding="utf-8")
    val_text = (root / "docs" / "VALIDATION.md").read_text(encoding="utf-8")

    site_dir = root / "site"
    index_new = render_site_html(papers)
    papers_json_new = json.dumps(
        {
            "schema_version": 1,
            "repository": "https://github.com/queelius/beatarxiv",
            "count": len(papers),
            "papers": papers,
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    targets: list[tuple[Path, str]] = [
        (readme_path, readme_new),
        (site_dir / "index.html", index_new),
        (site_dir / "join.txt", join_text),
        (site_dir / "VALIDATION.md", val_text),
        (site_dir / "papers.json", papers_json_new),
        (site_dir / ".nojekyll", ""),
    ]

    if check:
        stale = [str(p.relative_to(root)) for p, exp in targets if not p.is_file() or p.read_text(encoding="utf-8") != exp]
        if stale:
            print("STALE GENERATED FILES:", *stale, file=sys.stderr)
            return 1
        print(f"OK: README.md and site/ up to date ({len(papers)} papers).")
        return 0

    site_dir.mkdir(parents=True, exist_ok=True)
    for p, content in targets:
        p.write_text(content, encoding="utf-8")
    print(f"BUILT: README.md and site/ ({len(papers)} papers).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build BeatArXiv README and static site.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    return build(root=args.root, check=args.check)


if __name__ == "__main__":
    raise SystemExit(main())
