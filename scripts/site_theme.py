"""Theme palettes and first-paint initialization for generated BeatArXiv pages."""

import json

THEME_STORAGE_KEY = "beatarxiv-theme"

# Standard developer & academic themes (light and dark), stored as CSS custom-property palettes.
THEMES: list[dict[str, str]] = [
    {
        "id": "paper-light", "scheme": "light",
        "label": "Paper (Light)",
        "bg": "#f8fafc", "bg_grad": "#e2e8f0", "panel": "#ffffff", "panel_alt": "#f1f5f9",
        "border": "#cbd5e1", "text": "#0f172a", "muted": "#475569", "accent": "#1d4ed8",
        "accent_2": "#059669", "warn": "#b45309", "code_bg": "#f1f5f9", "code_fg": "#0f172a",
        "btn_primary": "#1d4ed8", "btn_primary_hover": "#1e40af", "btn_primary_fg": "#ffffff",
    },
    {
        "id": "midnight", "scheme": "dark",
        "label": "Midnight (Dark)",
        "bg": "#0b0f17", "bg_grad": "#141e33", "panel": "#121826", "panel_alt": "#161f32",
        "border": "#24304a", "text": "#e6edf7", "muted": "#98a6c2", "accent": "#60a5fa",
        "accent_2": "#34d399", "warn": "#fbbf24", "code_bg": "#070b12", "code_fg": "#a5f3fc",
        "btn_primary": "#1d4ed8", "btn_primary_hover": "#2563eb", "btn_primary_fg": "#ffffff",
    },
    {
        "id": "catppuccin-mocha", "scheme": "dark",
        "label": "Catppuccin Mocha",
        "bg": "#1e1e2e", "bg_grad": "#313244", "panel": "#181825", "panel_alt": "#242436",
        "border": "#45475a", "text": "#cdd6f4", "muted": "#a6adc8", "accent": "#89b4fa",
        "accent_2": "#a6e3a1", "warn": "#f9e2af", "code_bg": "#11111b", "code_fg": "#94e2d5",
        "btn_primary": "#3b5bdb", "btn_primary_hover": "#4c6ef5", "btn_primary_fg": "#ffffff",
    },
    {
        "id": "tokyo-night", "scheme": "dark",
        "label": "Tokyo Night",
        "bg": "#1a1b26", "bg_grad": "#24283b", "panel": "#16161e", "panel_alt": "#1f2335",
        "border": "#292e42", "text": "#c0caf5", "muted": "#7aa2f7", "accent": "#7dcfff",
        "accent_2": "#9ece6a", "warn": "#e0af68", "code_bg": "#101016", "code_fg": "#73daca",
        "btn_primary": "#3d59a1", "btn_primary_hover": "#5170c4", "btn_primary_fg": "#ffffff",
    },
    {
        "id": "nord", "scheme": "dark",
        "label": "Nord",
        "bg": "#2e3440", "bg_grad": "#3b4252", "panel": "#272c36", "panel_alt": "#343b48",
        "border": "#4c566a", "text": "#eceff4", "muted": "#d8dee9", "accent": "#88c0d0",
        "accent_2": "#a3be8c", "warn": "#ebcb8b", "code_bg": "#21262e", "code_fg": "#8fbcbb",
        "btn_primary": "#5e81ac", "btn_primary_hover": "#4c6d96", "btn_primary_fg": "#ffffff",
    },
    {
        "id": "gruvbox-dark", "scheme": "dark",
        "label": "Gruvbox Dark",
        "bg": "#1d2021", "bg_grad": "#282828", "panel": "#282828", "panel_alt": "#32302f",
        "border": "#504945", "text": "#ebdbb2", "muted": "#bdae93", "accent": "#83a598",
        "accent_2": "#b8bb26", "warn": "#fabd2f", "code_bg": "#141617", "code_fg": "#8ec07c",
        "btn_primary": "#458588", "btn_primary_hover": "#549c9f", "btn_primary_fg": "#ffffff",
    },
    {
        "id": "dracula", "scheme": "dark",
        "label": "Dracula",
        "bg": "#282a36", "bg_grad": "#343746", "panel": "#21222c", "panel_alt": "#2c2e3b",
        "border": "#44475a", "text": "#f8f8f2", "muted": "#bd93f9", "accent": "#8be9fd",
        "accent_2": "#50fa7b", "warn": "#f1fa8c", "code_bg": "#191a21", "code_fg": "#8be9fd",
        "btn_primary": "#6272a4", "btn_primary_hover": "#7486bd", "btn_primary_fg": "#ffffff",
    },
    {
        "id": "solarized-light", "scheme": "light",
        "label": "Solarized Light",
        "bg": "#fdf6e3", "bg_grad": "#eee8d5", "panel": "#fffcf2", "panel_alt": "#eee8d5",
        "border": "#d3cbb7", "text": "#073642", "muted": "#586e75", "accent": "#268bd2",
        "accent_2": "#2aa198", "warn": "#b58900", "code_bg": "#eee8d5", "code_fg": "#073642",
        "btn_primary": "#268bd2", "btn_primary_hover": "#1e73ae", "btn_primary_fg": "#ffffff",
    },
]


def _theme_css() -> str:
    rules = []
    for theme in THEMES:
        selector = f':root[data-theme="{theme["id"]}"]'
        if theme["id"] == "paper-light":
            selector = f":root, {selector}"
        colors = [f"--{key.replace('_', '-')}: {value};" for key, value in theme.items()
                  if key not in {"id", "label", "scheme"}]
        declarations = " ".join([f"color-scheme: {theme['scheme']};", *colors])
        rules.append(f"{selector} {{ {declarations} }}")
        if theme["id"] == "midnight":
            rules.append(f"@media (prefers-color-scheme: dark) {{ :root:not([data-theme]) {{ {declarations} }} }}")
    return "\n".join(rules)


THEME_HEAD = f"""<script>
(() => {{
  let saved;
  try {{ saved = localStorage.getItem('{THEME_STORAGE_KEY}'); }} catch (_) {{}}
  const available = {json.dumps([theme["id"] for theme in THEMES])};
  const systemDefault = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'midnight' : 'paper-light';
  document.documentElement.dataset.theme = available.includes(saved) ? saved : systemDefault;
}})();
</script>
<style>{_theme_css()}</style>"""
