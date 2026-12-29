#!/usr/bin/env python3
"""Generate crisp editorial 1200x630 SVG/PNG social cards for beaten benchmarks.

Uses only the Python 3.12 standard library (and `rsvg-convert` when available).
"""

from __future__ import annotations

from html import escape
import shutil
import subprocess
from typing import Any

from contributor_pages import active_record_index
from validate import PROFILE_HANDLE_RE

CARD_WIDTH = 1200
CARD_HEIGHT = 630
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

SERIF_STACK = "Liberation Serif, DejaVu Serif, Georgia, serif"
SANS_STACK = "Liberation Sans, DejaVu Sans, Arial, sans-serif"
MONO_STACK = "Liberation Mono, DejaVu Sans Mono, monospace"


def _collapse(value: Any) -> str:
    return " ".join(str(value or "").split())


def _truncate(text: str, max_chars: int) -> str:
    if len(text) <= max_chars:
        return text
    cut = text[: max_chars - 1].rstrip()
    if " " in cut and len(cut) > max_chars // 2:
        cut = cut.rsplit(" ", 1)[0].rstrip(" ,;:-")
    return cut + "…"


def _wrap_lines(text: str, max_chars: int, max_lines: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = ""
    idx = 0
    while idx < len(words):
        word = words[idx]
        candidate = f"{current} {word}".strip() if current else word
        if len(candidate) <= max_chars:
            current = candidate
            idx += 1
            continue
        if not current:
            lines.append(word[: max_chars - 1] + "…")
            idx += 1
        else:
            lines.append(current)
            current = ""
        if len(lines) == max_lines:
            break
    if len(lines) < max_lines and current:
        lines.append(current)
    if idx < len(words) and lines:
        lines[-1] = _truncate(lines[-1] + " " + " ".join(words[idx:]), max_chars)
    return lines[:max_lines]


def _pick_featured_improvement(paper: dict[str, Any]) -> tuple[dict[str, Any], bool] | None:
    imps = paper.get("verified_improvements") or []
    if not imps:
        return None
    rec_idx = active_record_index(paper)
    if rec_idx is not None:
        return imps[rec_idx], True
    # Literature may hold the overall best; pick the best/latest verified improvement.
    bound = paper.get("bound") or {}
    direction = bound.get("direction", "maximize")
    best_imp = max(
        enumerate(imps),
        key=lambda item: (
            item[1].get("metric_value", 0)
            if direction == "maximize"
            else -item[1].get("metric_value", 0),
            str(item[1].get("date") or ""),
            item[0],
        ),
    )[1]
    return best_imp, False


def _format_delta_badge(base: Any, val: Any) -> str:
    if isinstance(base, bool) or isinstance(val, bool):
        return ""
    if not isinstance(base, (int, float)) or not isinstance(val, (int, float)) or base == val:
        return ""
    diff = val - base
    if isinstance(diff, float) and diff.is_integer():
        diff = int(diff)
    diff_str = f"{diff:+d}" if isinstance(diff, int) else f"{diff:+.4g}"
    if base != 0:
        pct = (diff / abs(base)) * 100.0
        return f"{diff_str} ({pct:+.1f}%)"
    return diff_str


def _metric_font_size(base_str: str, best_str: str) -> int:
    longest = max(len(base_str), len(best_str))
    if longest <= 4:
        return 60
    if longest <= 6:
        return 52
    if longest <= 8:
        return 42
    if longest <= 10:
        return 35
    return 29


def result_card_alt(paper: dict[str, Any]) -> str:
    """Build concise, descriptive `og:image:alt` text for a beaten benchmark card."""
    picked = _pick_featured_improvement(paper)
    bound = paper.get("bound") or {}
    title = _collapse(paper.get("title") or paper.get("id"))
    base = bound.get("paper_baseline")
    best = bound.get("best_verified")
    if picked is not None:
        imp, is_active = picked
        who = _collapse(imp.get("contributor") or imp.get("handle") or "BeatArXiv contributor")
        label = "verified record" if is_active else "verified improvement"
        return f"OneBetter / BeatArXiv {label} on {title}: {base} to {best} by {who}."
    return f"OneBetter / BeatArXiv benchmark: {title}."


def render_result_card_svg(paper: dict[str, Any]) -> str | None:
    """Render a deterministic 1200x630 editorial SVG card for a beaten benchmark."""
    picked = _pick_featured_improvement(paper)
    if picked is None:
        return None
    imp, is_active = picked
    pid = str(paper["id"])
    bound = paper.get("bound") or {}
    title_raw = _collapse(paper.get("title") or pid)
    metric_raw = _collapse(bound.get("metric_name") or "")
    base_val = bound.get("paper_baseline")
    best_val = bound.get("best_verified", imp.get("metric_value"))
    base_str = str(base_val)
    best_str = str(best_val)
    delta_badge = _format_delta_badge(base_val, best_val)

    # Choose title font size and wrap cleanly across at most 2 lines.
    if len(title_raw) <= 44:
        title_size = 38
        title_lines = _wrap_lines(title_raw, 44, 2)
    else:
        title_size = 32
        title_lines = _wrap_lines(title_raw, 54, 2)

    show_metric = bool(metric_raw) and metric_raw.casefold() != title_raw.casefold()
    metric_line = _truncate(metric_raw, 78) if show_metric else ""

    title_y0 = 152 if len(title_lines) == 1 else 142
    line_step = title_size + 10
    title_svg_lines = [
        f'<text x="92" y="{title_y0 + i * line_step}" font-family="{SERIF_STACK}" '
        f'font-size="{title_size}" font-weight="700" fill="#1b1b18">{escape(line)}</text>'
        for i, line in enumerate(title_lines)
    ]
    metric_y = title_y0 + (len(title_lines) - 1) * line_step + 34
    metric_svg = (
        f'<text x="92" y="{metric_y}" font-family="{SANS_STACK}" font-size="19" '
        f'fill="#525866">{escape(metric_line)}</text>'
        if metric_line
        else ""
    )

    badge_text = "VERIFIED RECORD" if is_active else "VERIFIED IMPROVEMENT"
    badge_w = 216 if is_active else 264
    badge_x = 1108 - badge_w

    # Hero bound panel layout (x=92..1108, y=250..412).
    panel_y = 250
    panel_h = 162
    num_size = _metric_font_size(base_str, best_str)
    # Approximate monospace glyph width (~0.62 * font-size) to position columns cleanly without overlap.
    char_w = num_size * 0.62
    base_w = max(145, int(len(base_str) * char_w) + 18)
    best_w = max(155, int(len(best_str) * char_w) + 18)
    base_x = 128
    arrow_x = min(base_x + base_w + 34, 480)
    best_x = arrow_x + 76
    num_y = panel_y + 116

    delta_svg = ""
    if delta_badge:
        pill_w = min(290, max(148, len(delta_badge) * 12 + 36))
        pill_x = 1074 - pill_w
        if pill_x > best_x + best_w + 12:
            delta_svg = (
                f'<rect x="{pill_x}" y="{panel_y + 66}" width="{pill_w}" height="46" rx="23" '
                f'fill="#e6f4ee" stroke="#0f7657" stroke-width="1.5"/>'
                f'<text x="{pill_x + pill_w // 2}" y="{panel_y + 96}" text-anchor="middle" '
                f'font-family="{MONO_STACK}" font-size="20" font-weight="700" fill="#0f7657">'
                f"{escape(delta_badge)}</text>"
            )

    # Contributor, handle, date, and toolchain.
    contrib_name = _collapse(imp.get("contributor") or imp.get("handle") or "BeatArXiv Contributor")
    raw_handle = imp.get("handle")
    handle_str = f"@{raw_handle.lower()}" if isinstance(raw_handle, str) and PROFILE_HANDLE_RE.fullmatch(raw_handle) else ""
    date_str = _collapse(imp.get("date") or "")
    model_str = _truncate(_collapse(imp.get("model") or ""), 84)

    byline_parts = [contrib_name]
    if handle_str and handle_str.casefold() != f"@{contrib_name.casefold()}":
        byline_parts.append(handle_str)
    if date_str:
        byline_parts.append(date_str)
    byline_text = _truncate(" · ".join(byline_parts), 82)

    toolchain_svg = (
        f'<text x="92" y="492" font-family="{SANS_STACK}" font-size="18" fill="#525866">'
        f'<tspan font-weight="600" fill="#1b1b18">Toolchain:</tspan>'
        f'<tspan dx="6">{escape(model_str)}</tspan></text>'
        if model_str
        else ""
    )

    url_text = _truncate(f"onebetter.beatarxiv.org/problems/{pid}/", 76)
    arrow_y = num_y - int(num_size * 0.14)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{CARD_WIDTH}" height="{CARD_HEIGHT}" viewBox="0 0 {CARD_WIDTH} {CARD_HEIGHT}" role="img" aria-label="{escape(result_card_alt(paper), quote=True)}">
  <rect width="{CARD_WIDTH}" height="{CARD_HEIGHT}" fill="#f7f4ec"/>
  <rect width="{CARD_WIDTH}" height="8" fill="#1e468a"/>
  <rect x="48" y="42" width="1104" height="546" rx="16" fill="#ffffff" stroke="#dcd6c8" stroke-width="1.5"/>

  <text x="92" y="96" font-family="{MONO_STACK}" font-size="17" font-weight="700" letter-spacing="2" fill="#1e468a">ONEBETTER · BEATARXIV</text>
  <rect x="{badge_x}" y="70" width="{badge_w}" height="34" rx="17" fill="#e6f4ee" stroke="#0f7657" stroke-width="1.25"/>
  <text x="{badge_x + badge_w // 2}" y="92" text-anchor="middle" font-family="{MONO_STACK}" font-size="14" font-weight="700" letter-spacing="1" fill="#0f7657">{badge_text}</text>

  {''.join(title_svg_lines)}
  {metric_svg}

  <rect x="92" y="{panel_y}" width="1016" height="{panel_h}" rx="12" fill="#f7f4ec" stroke="#dcd6c8" stroke-width="1.25"/>
  <text x="{base_x}" y="{panel_y + 44}" font-family="{MONO_STACK}" font-size="14" font-weight="700" letter-spacing="1.4" fill="#525866">PAPER BASELINE</text>
  <text x="{base_x}" y="{num_y}" font-family="{MONO_STACK}" font-size="{num_size}" font-weight="700" fill="#525866">{escape(base_str)}</text>

  <text x="{arrow_x}" y="{arrow_y}" font-family="{SANS_STACK}" font-size="44" font-weight="700" fill="#1e468a">→</text>

  <text x="{best_x}" y="{panel_y + 44}" font-family="{MONO_STACK}" font-size="14" font-weight="700" letter-spacing="1.4" fill="#0f7657">BEST VERIFIED</text>
  <text x="{best_x}" y="{num_y}" font-family="{MONO_STACK}" font-size="{num_size}" font-weight="700" fill="#0f7657">{escape(best_str)}</text>
  {delta_svg}

  <text x="92" y="458" font-family="{SANS_STACK}" font-size="22" font-weight="700" fill="#1b1b18">{escape(byline_text)}</text>
  {toolchain_svg}

  <line x1="92" y1="522" x2="1108" y2="522" stroke="#dcd6c8" stroke-width="1.25"/>
  <text x="92" y="556" font-family="{MONO_STACK}" font-size="16" font-weight="600" fill="#1e468a">{escape(url_text)}</text>
  <text x="1108" y="556" text-anchor="end" font-family="{SANS_STACK}" font-size="16" fill="#525866">Independently verifiable witness</text>
</svg>
"""


def render_svg_to_png(svg: str) -> bytes | None:
    """Convert an SVG string to a 1200x630 PNG via `rsvg-convert` if installed."""
    rsvg = shutil.which("rsvg-convert")
    if rsvg is None:
        return None
    proc = subprocess.run(
        [rsvg, "-w", str(CARD_WIDTH), "-h", str(CARD_HEIGHT), "-f", "png"],
        input=svg.encode("utf-8"),
        capture_output=True,
        check=False,
        timeout=15,
    )
    if proc.returncode != 0 or not proc.stdout.startswith(PNG_SIGNATURE):
        return None
    return proc.stdout
