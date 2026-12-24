#!/usr/bin/env python3
"""
Deterministic stdlib-only generator for the Rivendell (rivendell-agy-theme) Antigravity theme plugin.

Outputs:
  - themes/rivendell-light.json
  - themes/rivendell-dark.json
  - assets/rivendell-light-home.svg
  - assets/rivendell-light-chat.svg
  - assets/rivendell-dark-home.svg
  - assets/rivendell-dark-chat.svg

Also validates WCAG 2.1 contrast ratios, XML well-formedness, forbidden tokens,
and the <= 400 KiB SVG byte budget.
"""
import base64
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DAY = ROOT / "tools" / "source" / "rivendell-day-base.jpg"
SRC_NIGHT = ROOT / "tools" / "source" / "rivendell-night-base.jpg"
THEMES_DIR = ROOT / "themes"
ASSETS_DIR = ROOT / "assets"
SVG_BUDGET_BYTES = 400 * 1024  # 400 KiB soft budget (512 KiB hard cap)

THEME_LIGHT = {
    "id": "rivendell-light",
    "label": "Rivendell",
    "mode": "light",
    "seeds": {
        "background": "#f0e9dd",
        "foreground": "#211a14",
        "primary": "#804914",
        "primaryForeground": "#fbf8f2",
        "codeForeground": "#693b0d",
        "sidebar": "#e7dfd1",
        "card": "#ebe3d6",
        "homeGlow": "#c98b3426",
        "border": "#42322024",
        "cardBorder": "#4232202e",
        "link": "#14596e",
        "success": "#235e3a",
        "warning": "#874e05",
        "error": "#a32c22",
        "sidebarStrong": "#dcd2c2",
        "cardStrong": "#e2d8c8",
        "borderStrong": "#3626174a",
        "cardBorderStrong": "#36261759",
    },
    "syntax": {
        "comment": "#6e6256",
        "punctuation": "#63574b",
        "property": "#176378",
        "deleted": "#b03228",
        "inserted": "#286942",
        "tag": "#8c5218",
        "constant": "#8f4d0e",
        "number": "#945708",
        "string": "#2b6b45",
        "attrName": "#784814",
        "builtin": "#1a6670",
        "operator": "#7a4e26",
        "variable": "#241d17",
        "attrValue": "#2b6b45",
        "keyword": "#6e3e82",
        "function": "#1d5d82",
        "className": "#784814",
        "regex": "#9e3656",
    },
    "wallpapers": {
        "home": {
            "src": "assets/rivendell-light-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/rivendell-light-chat.svg",
            "rendering": "auto",
            "opacity": 0.36,
        },
    },
}

THEME_DARK = {
    "id": "rivendell-dark",
    "label": "Rivendell",
    "mode": "dark",
    "seeds": {
        "background": "#0e1019",
        "foreground": "#e7eaf2",
        "primary": "#e6b45c",
        "primaryForeground": "#141008",
        "codeForeground": "#f0cf89",
        "sidebar": "#121521",
        "card": "#171b29",
        "homeGlow": "#e6b45c26",
        "border": "#a8b4d41f",
        "cardBorder": "#a8b4d429",
        "link": "#84c2e6",
        "success": "#78cc9a",
        "warning": "#f0be5e",
        "error": "#f07570",
        "sidebarStrong": "#0a0c14",
        "cardStrong": "#1d2233",
        "borderStrong": "#b8c6e845",
        "cardBorderStrong": "#c4d2f254",
    },
    "syntax": {
        "comment": "#848ea6",
        "punctuation": "#9ea7bd",
        "property": "#84c2e6",
        "deleted": "#f07570",
        "inserted": "#78cc9a",
        "tag": "#e6b45c",
        "constant": "#f0be5e",
        "number": "#f2a866",
        "string": "#8fd4a8",
        "attrName": "#ebd088",
        "builtin": "#7acbd4",
        "operator": "#d4a874",
        "variable": "#e7eaf2",
        "attrValue": "#8fd4a8",
        "keyword": "#c7a4ed",
        "function": "#f0b468",
        "className": "#f0cf89",
        "regex": "#e38ca6",
    },
    "wallpapers": {
        "home": {
            "src": "assets/rivendell-dark-home.svg",
            "rendering": "auto",
            "opacity": 1,
        },
        "chat": {
            "src": "assets/rivendell-dark-chat.svg",
            "rendering": "auto",
            "opacity": 0.74,
        },
    },
}


def rel_luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1, l2 = rel_luminance(fg), rel_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_wcag(theme: dict) -> bool:
    seeds = theme["seeds"]
    syntax = theme["syntax"]
    checks = [
        ("foreground / background", seeds["foreground"], seeds["background"], 4.5),
        ("foreground / card", seeds["foreground"], seeds["card"], 4.5),
        ("primaryForeground / primary", seeds["primaryForeground"], seeds["primary"], 4.5),
        ("codeForeground / background", seeds["codeForeground"], seeds["background"], 3.0),
        ("codeForeground / card", seeds["codeForeground"], seeds["card"], 3.0),
        ("link / background", seeds["link"], seeds["background"], 3.0),
        ("link / card", seeds["link"], seeds["card"], 3.0),
        ("success / background", seeds["success"], seeds["background"], 3.0),
        ("success / card", seeds["success"], seeds["card"], 3.0),
        ("warning / background", seeds["warning"], seeds["background"], 3.0),
        ("warning / card", seeds["warning"], seeds["card"], 3.0),
        ("error / background", seeds["error"], seeds["background"], 3.0),
        ("error / card", seeds["error"], seeds["card"], 3.0),
        ("syntax.comment / background", syntax["comment"], seeds["background"], 3.0),
        ("syntax.comment / card", syntax["comment"], seeds["card"], 3.0),
    ]
    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        status = "PASS" if ratio >= req else "LOW"
        if status == "LOW":
            ok = False
        print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    return ok


def build_waterfalls(is_dark: bool) -> str:
    """Silky downward shimmer streaks + soft rising mist at all 4 Rivendell cascades."""
    col = "#c8e0f5" if is_dark else "#ffffff"
    op_flow = "0.26" if is_dark else "0.38"
    falls = [
        # (path_d, width, dur, delay, mist_x, mist_y, mist_rx, mist_ry)
        ("M 278 88 Q 294 175 310 278", 4.2, 4.2, -0.5, 312, 276, 36, 18),
        ("M 488 446 Q 512 535 536 632", 4.6, 4.9, -2.1, 538, 634, 48, 22),
        ("M 1150 88 Q 1134 190 1120 296", 3.8, 4.6, -1.3, 1120, 294, 34, 16),
        ("M 1002 504 Q 974 615 944 734", 4.8, 5.3, -3.4, 938, 728, 52, 24),
    ]
    parts = []
    for d, sw, dur, delay, mx, my, rx, ry in falls:
        parts.append(
            f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" '
            f'opacity="{op_flow}" class="fall-flow" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s" '
            f'filter="url(#blurGlow)"/>'
        )
        parts.append(
            f'<ellipse cx="{mx}" cy="{my}" rx="{rx}" ry="{ry}" fill="url(#mistGrad)" '
            f'class="fall-mist" style="animation-duration:{dur * 2.4:.1f}s;animation-delay:{delay:.1f}s" '
            f'filter="url(#blurSoft)"/>'
        )
    return "\n      ".join(parts)


def build_autumn_leaves(is_dark: bool) -> str:
    """Slow-drifting golden autumn leaves tumbling gently down through the valley."""
    colors = ["#c98d44", "#b87a38", "#d9a75c"] if is_dark else ["#e8a838", "#d97b29", "#f0c254"]
    op = "0.48" if is_dark else "0.86"
    leaves = [
        (165, 110, 16.5, -2.0, "leaf-a"),
        (395, 145, 21.0, -9.4, "leaf-b"),
        (610, 95, 19.3, -14.2, "leaf-a"),
        (820, 130, 23.7, -5.8, "leaf-b"),
        (1045, 105, 18.1, -11.5, "leaf-a"),
        (1210, 160, 22.4, -3.6, "leaf-b"),
        (290, 290, 20.2, -16.1, "leaf-b"),
        (940, 260, 17.6, -7.3, "leaf-a"),
    ]
    out = []
    for idx, (x, y, dur, delay, cls) in enumerate(leaves):
        c = colors[idx % len(colors)]
        out.append(
            f'<g transform="translate({x},{y})" opacity="{op}">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<ellipse cx="0" cy="0" rx="3.2" ry="1.5" fill="{c}" transform="rotate(-24)"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_elven_lanterns() -> str:
    """Asynchronously glowing golden crystal lanterns tucked into Rivendell's pavilions (Dark mode)."""
    lanterns = [
        # (cx, cy, r_core, r_halo, dur, delay, cls)
        (142, 434, 4.5, 20, 4.7, -0.6, "lantern-a"),
        (238, 444, 5.2, 24, 6.3, -3.8, "lantern-b"),
        (294, 488, 4.8, 22, 5.3, -1.9, "lantern-c"),
        (376, 488, 4.6, 20, 7.1, -5.2, "lantern-a"),
        (416, 440, 4.4, 19, 5.9, -2.4, "lantern-b"),
        (348, 326, 4.2, 18, 6.7, -4.1, "lantern-c"),
        (460, 322, 4.6, 20, 4.3, -1.2, "lantern-a"),
        (532, 372, 3.8, 16, 7.9, -6.0, "lantern-b"),
        (616, 360, 4.0, 17, 5.1, -0.9, "lantern-c"),
        (882, 360, 4.0, 17, 6.1, -3.3, "lantern-a"),
        (956, 362, 4.2, 18, 7.3, -2.1, "lantern-b"),
        (1046, 392, 4.0, 17, 4.9, -4.5, "lantern-c"),
        (1156, 398, 5.5, 26, 5.7, -1.7, "lantern-a"),
        (1102, 456, 4.8, 22, 6.9, -5.4, "lantern-b"),
        (1184, 464, 5.0, 24, 4.5, -2.8, "lantern-c"),
        (1250, 458, 4.6, 20, 7.7, -0.4, "lantern-a"),
    ]
    out = []
    for cx, cy, rc, rh, dur, delay, cls in lanterns:
        out.append(
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#lanternHalo)" filter="url(#blurGlow)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{rc:.1f}" fill="url(#lanternCore)" filter="url(#blurTight)"/>'
            f"</g>"
        )
    return "\n      ".join(out)


def build_stars() -> str:
    stars = [
        (495, 28, 1.1, 4.5, -0.8), (620, 42, 1.3, 6.1, -2.4), (685, 22, 1.0, 5.3, -1.5),
        (745, 58, 1.2, 7.0, -4.2), (810, 32, 1.1, 4.9, -3.1), (875, 66, 1.3, 5.8, -0.5),
        (945, 26, 1.0, 6.7, -2.9), (1015, 52, 1.2, 4.7, -1.8), (1085, 24, 1.1, 6.3, -4.6),
        (652, 92, 0.9, 5.5, -2.1), (780, 108, 1.0, 6.9, -3.7), (912, 98, 0.9, 5.1, -1.1),
    ]
    return "\n      ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#edf3ff" class="star-twinkle" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for x, y, r, dur, delay in stars
    )


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    y_shift = -46 if surface == "home" else 0

    falls_xml = build_waterfalls(is_dark)
    leaves_xml = build_autumn_leaves(is_dark)
    lanterns_xml = build_elven_lanterns() if is_dark else ""
    stars_xml = build_stars() if is_dark else ""

    base_bg = "#0e1019" if is_dark else "#f0e9dd"
    rider_col = "#161a26" if is_dark else "#2b231d"
    cloak_col = "#2b3347" if is_dark else "#4a3c30"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    if surface == "home":
        extra_fade = '<rect x="0" y="545" width="1344" height="211" fill="url(#homeBottomFade)"/>'
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'

    if is_dark:
        mode_fx = f"""
    <!-- 2. Cool Moonlit Twilight Glaze on cliffs/foliage -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightCliffGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 3. Crescent Moon Halo & Twinkling Stars -->
    <g id="night-sky-fx" style="mix-blend-mode:screen">
      <circle cx="550" cy="52" r="78" fill="url(#moonHaloGrad)" class="moon-halo" filter="url(#blurSoft)"/>
      {stars_xml}
    </g>

    <!-- 6. Asynchronously Glowing Elven Crystal Lanterns -->
    <g id="elven-lanterns" style="mix-blend-mode:screen">
      {lanterns_xml}
    </g>"""
    else:
        mode_fx = """
    <!-- 2. Soft Golden-Hour Valley Sunbeams -->
    <g id="day-sunbeams" style="mix-blend-mode:screen" filter="url(#blurSoft)">
      <polygon points="820,0 1040,0 760,520 560,520" fill="url(#sunbeamGrad)" class="beam-shimmer"/>
      <polygon points="620,0 790,0 620,480 460,480" fill="url(#sunbeamGrad)" class="beam-shimmer" style="animation-delay:-9s" opacity="0.72"/>
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
    <filter id="blurSoft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="16"/>
    </filter>
    <filter id="blurGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.5"/>
    </filter>
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.12" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncG type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncB type="linear" slope="0.91" intercept="-0.01"/>
      </feComponentTransfer>
    </filter>

    <!-- Waterfall Mist & Valley Shimmer -->
    <radialGradient id="mistGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{"#b8d2ea" if is_dark else "#fffaf0"}" stop-opacity="{"0.28" if is_dark else "0.42"}"/>
      <stop offset="62%" stop-color="{"#7a98b8" if is_dark else "#e6eff5"}" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="{"#3a4e68" if is_dark else "#d6e4ed"}" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="sunbeamGrad" x1="50%" y1="0%" x2="30%" y2="100%">
      <stop offset="0%" stop-color="#ffefc7" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="#ffd996" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#ffd996" stop-opacity="0"/>
    </linearGradient>

    <!-- Night Twilight & Lantern Gradients -->
    <linearGradient id="nightCliffGlaze" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#4c6082" stop-opacity="0.52"/>
      <stop offset="48%" stop-color="#3c4d6e" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#2c3b58" stop-opacity="0.48"/>
    </linearGradient>
    <radialGradient id="moonHaloGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#e8f0ff" stop-opacity="0.34"/>
      <stop offset="45%" stop-color="#9cb4dc" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#607aa8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lanternHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffda85" stop-opacity="0.78"/>
      <stop offset="45%" stop-color="#eba038" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#a85c10" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lanternCore" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff8d6" stop-opacity="0.96"/>
      <stop offset="60%" stop-color="#ffd070" stop-opacity="0.82"/>
      <stop offset="100%" stop-color="#e89428" stop-opacity="0.2"/>
    </radialGradient>

    <!-- Surface Fades -->
    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="48%" stop-color="{base_bg}" stop-opacity="0.72"/>
      <stop offset="84%" stop-color="{base_bg}" stop-opacity="0.98"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>
    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.14 if is_dark else 0.04}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.24 if is_dark else 0.10}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.52 if is_dark else 0.22}"/>
    </radialGradient>
  </defs>

  <style>
    /* Shimmering Waterfalls and Rising Gorge Mist */
    @keyframes fallFlow {{
      from {{ stroke-dashoffset: 96; }}
      to {{ stroke-dashoffset: 0; }}
    }}
    @keyframes fallMist {{
      0%, 100% {{ transform: translateY(4px) scale(0.92); opacity: 0.48; }}
      50% {{ transform: translateY(-6px) scale(1.08); opacity: 0.85; }}
    }}
    @keyframes beamShimmer {{
      0%, 100% {{ opacity: 0.55; transform: translateX(0px); }}
      50% {{ opacity: 0.92; transform: translateX(12px); }}
    }}
    .fall-flow {{ stroke-dasharray: 18 14 8 16 14 26; animation: fallFlow 4.5s linear infinite; }}
    .fall-mist {{ transform-box: fill-box; transform-origin: center; animation: fallMist 10s ease-in-out infinite; }}
    .beam-shimmer {{ animation: beamShimmer 22s ease-in-out infinite; }}

    /* Drifting Autumn Leaves */
    @keyframes leafDriftA {{
      0% {{ transform: translate(0px, 0px) rotate(0deg); opacity: 0; }}
      12% {{ opacity: 0.95; }}
      50% {{ transform: translate(48px, 145px) rotate(130deg); opacity: 0.85; }}
      88% {{ opacity: 0.65; }}
      100% {{ transform: translate(18px, 285px) rotate(260deg); opacity: 0; }}
    }}
    @keyframes leafDriftB {{
      0% {{ transform: translate(0px, 0px) rotate(0deg); opacity: 0; }}
      14% {{ opacity: 0.9; }}
      48% {{ transform: translate(-36px, 130px) rotate(-110deg); opacity: 0.8; }}
      86% {{ opacity: 0.55; }}
      100% {{ transform: translate(26px, 270px) rotate(-230deg); opacity: 0; }}
    }}
    .leaf-a {{ animation: leafDriftA 18s ease-in-out infinite; }}
    .leaf-b {{ animation: leafDriftB 21s ease-in-out infinite; }}

    /* Tiny Distant Elven Rider Crossing the High Curved Stone Bridge */
    @keyframes bridgeRider {{
      0%, 58% {{ transform: translate(626px, 376px); opacity: 0; }}
      61% {{ transform: translate(638px, 373px); opacity: 0.88; }}
      72% {{ transform: translate(745px, 361px); opacity: 0.92; }}
      84% {{ transform: translate(854px, 373px); opacity: 0.88; }}
      87%, 100% {{ transform: translate(868px, 376px); opacity: 0; }}
    }}
    @keyframes riderTrot {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(-1.2px); }}
    }}
    .bridge-rider {{ animation: bridgeRider 72s linear infinite -32s; }}
    .rider-trot {{ animation: riderTrot 0.65s ease-in-out infinite; }}

    /* Night Moon Halo, Twinkling Stars and Asynchronous Elven Lanterns */
    @keyframes moonBreathe {{
      0%, 100% {{ opacity: 0.72; transform: scale(0.96); }}
      50% {{ opacity: 1; transform: scale(1.06); }}
    }}
    @keyframes starTwinkle {{
      0%, 100% {{ opacity: 0.28; transform: scale(0.82); }}
      50% {{ opacity: 1; transform: scale(1.2); }}
    }}
    @keyframes lanternA {{
      0%, 100% {{ opacity: 0.72; }}
      26% {{ opacity: 0.98; }}
      52% {{ opacity: 0.68; }}
      78% {{ opacity: 0.94; }}
    }}
    @keyframes lanternB {{
      0%, 100% {{ opacity: 0.88; }}
      22% {{ opacity: 0.66; }}
      48% {{ opacity: 1.0; }}
      74% {{ opacity: 0.74; }}
    }}
    @keyframes lanternC {{
      0%, 100% {{ opacity: 0.76; }}
      30% {{ opacity: 0.64; }}
      62% {{ opacity: 0.96; }}
      84% {{ opacity: 0.70; }}
    }}
    .moon-halo {{ transform-origin: 550px 52px; animation: moonBreathe 15s ease-in-out infinite; }}
    .star-twinkle {{ transform-box: fill-box; transform-origin: center; animation: starTwinkle 5.5s ease-in-out infinite; }}
    .lantern-a {{ animation: lanternA 5.1s ease-in-out infinite; }}
    .lantern-b {{ animation: lanternB 6.3s ease-in-out infinite; }}
    .lantern-c {{ animation: lanternC 5.7s ease-in-out infinite; }}

    @media (prefers-reduced-motion: reduce) {{
      * {{ animation: none !important; }}
      .bridge-rider {{ transform: translate(745px, 361px); opacity: 0.85; }}
      .lantern-a, .lantern-b, .lantern-c {{ opacity: 0.88; }}
      .star-twinkle {{ opacity: 0.8; }}
    }}
  </style>

  <!-- Base theme fill -->
  <rect width="1344" height="756" fill="{base_bg}"/>

  <g transform="translate(0, {y_shift})">
    <!-- 1. Photorealistic Rivendell Matte Painting Base -->
    <image href="data:image/jpeg;base64,{b64_img}" x="0" y="0" width="1344" height="756" preserveAspectRatio="none"{img_filter}/>
    {mode_fx}

    <!-- 4. Shimmering Waterfalls and Rising Gorge Mist -->
    <g id="waterfalls-fx" style="mix-blend-mode:screen">
      {falls_xml}
    </g>

    <!-- 5. Tiny Distant Elven Rider Crossing the High Curved Stone Bridge -->
    <g class="bridge-rider">
      <g class="rider-trot">
        <!-- Horse silhouette -->
        <ellipse cx="0" cy="-2" rx="4.2" ry="1.8" fill="{rider_col}"/>
        <line x1="-2.5" y1="-1" x2="-3.2" y2="2" stroke="{rider_col}" stroke-width="1"/>
        <line x1="2.5" y1="-1" x2="3.2" y2="2" stroke="{rider_col}" stroke-width="1"/>
        <path d="M 3.2 -2.6 L 5.2 -5.0 L 6.4 -4.2 L 4.4 -1.6 Z" fill="{rider_col}"/>
        <!-- Cloaked rider -->
        <path d="M -1.5 -3.4 L 0.4 -8.2 L 2.2 -3.4 Z" fill="{cloak_col}"/>
        <circle cx="0.6" cy="-9.2" r="1.15" fill="{rider_col}"/>
      </g>
    </g>

    <!-- 7. Drifting Golden Autumn Leaves -->
    <g id="autumn-leaves">
      {leaves_xml}
    </g>
  </g>

  <!-- 8. Surface-specific edge glaze / Home bottom fade -->
  {extra_fade}
</svg>
"""


def main() -> int:
    for src in (SRC_DAY, SRC_NIGHT):
        if not src.is_file():
            print(f"ERROR: Missing source matte painting: {src}", file=sys.stderr)
            return 1

    for theme in (THEME_LIGHT, THEME_DARK):
        if not check_wcag(theme):
            print(f"ERROR: WCAG contrast check failed for {theme['id']}!", file=sys.stderr)
            return 1

    THEMES_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in (THEME_LIGHT, THEME_DARK):
        theme_path = THEMES_DIR / f"{theme['id']}.json"
        theme_json = json.dumps(theme, indent=2) + "\n"
        theme_path.write_text(theme_json, encoding="utf-8")
        assert len(theme_json.encode("utf-8")) <= 64 * 1024
        print(f"Wrote {theme_path.relative_to(ROOT)} ({len(theme_json.encode('utf-8')):,} bytes)")

    b64_day = base64.b64encode(SRC_DAY.read_bytes()).decode("ascii")
    b64_night = base64.b64encode(SRC_NIGHT.read_bytes()).decode("ascii")

    jobs = [
        (b64_day, "light", "home", "rivendell-light-home.svg"),
        (b64_day, "light", "chat", "rivendell-light-chat.svg"),
        (b64_night, "dark", "home", "rivendell-dark-home.svg"),
        (b64_night, "dark", "chat", "rivendell-dark-chat.svg"),
    ]
    for b64_img, variant, surface, fname in jobs:
        svg = render_svg(b64_img, variant, surface)
        out_path = ASSETS_DIR / fname
        out_path.write_text(svg, encoding="utf-8")
        sz = out_path.stat().st_size
        assert sz <= SVG_BUDGET_BYTES, f"{fname} exceeds {SVG_BUDGET_BYTES} bytes: {sz}"
        assert "<!DOCTYPE" not in svg and "<script" not in svg.lower()
        assert "prefers-reduced-motion" in svg
        root = ET.fromstring(svg)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        print(f"Wrote {out_path.relative_to(ROOT)} ({sz:,} bytes / {sz / 1024:.1f} KiB) - XML OK")

    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
