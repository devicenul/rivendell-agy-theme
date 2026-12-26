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
        "comment": "#63584c",
        "punctuation": "#63574b",
        "property": "#176378",
        "deleted": "#a32c22",
        "inserted": "#286942",
        "tag": "#804914",
        "constant": "#8f4d0e",
        "number": "#854c05",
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
            "opacity": 0.62,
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
    ]
    for token, color in syntax.items():
        for surface_key in ("background", "card", "cardStrong"):
            checks.append((f"syntax.{token} / {surface_key}", color, seeds[surface_key], 4.5))
    print(f"WCAG 2.1 Contrast Check ({theme['id']}):")
    ok = True
    failed = 0
    for name, fg, bg, req in checks:
        ratio = contrast_ratio(fg, bg)
        status = "PASS" if ratio >= req else "LOW"
        if status == "LOW":
            ok = False
            failed += 1
            print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
        elif not name.startswith("syntax."):
            print(f"  {status:4s}  {ratio:5.2f}:1 (req >= {req:.1f}:1)  {name} ({fg} on {bg})")
    if ok:
        print(f"  PASS  all {len(syntax)} syntax tokens >= 4.5:1 on background, card, cardStrong")
    else:
        print(f"  FAIL  {failed} contrast check(s) below threshold")
    return ok


def build_waterfalls(is_dark: bool, is_home: bool) -> str:
    """Silky dual-layer counter-phased foam streaks + independent rising mist at all 4 Rivendell cascades."""
    col_outer = "#c8e0f5" if is_dark else "#ffffff"
    col_inner = "#e2f1ff" if is_dark else "#fffdf7"
    if is_home:
        op_outer = "0.26" if is_dark else "0.38"
        op_inner = "0.22" if is_dark else "0.34"
    else:
        op_outer = "0.18" if is_dark else "0.28"
        op_inner = "0.15" if is_dark else "0.24"
    falls = [
        # (path_d, width, dur_a, delay_a, dur_b, delay_b, mx, my, rx, ry, mist_dur, mist_delay)
        ("M 278 88 Q 294 175 310 278", 4.2, 4.1, -0.5, 2.9, -1.7, 312, 276, 36, 18, 9.7, -2.3),
        ("M 488 446 Q 512 535 536 632", 4.6, 4.7, -2.1, 3.1, -0.8, 538, 634, 48, 22, 11.3, -5.9),
        ("M 1150 88 Q 1134 190 1120 296", 3.8, 4.3, -1.3, 3.3, -2.4, 1120, 294, 34, 16, 10.1, -3.7),
        ("M 1002 504 Q 974 615 944 734", 4.8, 5.3, -3.4, 3.7, -1.1, 938, 728, 52, 24, 13.1, -7.4),
    ]
    outer_paths = []
    inner_paths = []
    mists = []
    for d, sw, dur_a, del_a, dur_b, del_b, mx, my, rx, ry, m_dur, m_del in falls:
        outer_paths.append(
            f'<path d="{d}" fill="none" stroke="{col_outer}" stroke-width="{sw}" stroke-linecap="round" '
            f'opacity="{op_outer}" class="fall-flow-a" style="animation-duration:{dur_a:.1f}s;animation-delay:{del_a:.1f}s"/>'
        )
        inner_paths.append(
            f'<path d="{d}" fill="none" stroke="{col_inner}" stroke-width="{sw * 0.48:.1f}" stroke-linecap="round" '
            f'opacity="{op_inner}" class="fall-flow-b" style="animation-duration:{dur_b:.1f}s;animation-delay:{del_b:.1f}s"/>'
        )
        mists.append(
            f'<ellipse cx="{mx}" cy="{my}" rx="{rx}" ry="{ry}" fill="url(#mistGrad)" '
            f'class="fall-mist" style="animation-duration:{m_dur:.1f}s;animation-delay:{m_del:.1f}s"/>'
        )
    return (
        '<g filter="url(#blurGlow)">\n        '
        + "\n        ".join(outer_paths)
        + '\n      </g>\n      <g filter="url(#blurTight)">\n        '
        + "\n        ".join(inner_paths)
        + "\n      </g>\n      "
        + "\n      ".join(mists)
    )


def build_river_shimmer(is_dark: bool, is_home: bool) -> str:
    """Subtle sunlit turquoise (Light) or moonlit silver (Dark) river shimmer glints below the stone bridge."""
    col_a = "#9ec8ed" if is_dark else "#a8ece6"
    col_b = "#dceeff" if is_dark else "#fff7d6"
    op = ("0.34" if is_home else "0.22") if is_dark else ("0.46" if is_home else "0.30")
    glints = [
        # (x1, y1, x2, y2, sw, dur, delay, color)
        (650, 548, 706, 546, 1.5, 4.3, -0.7, col_a),
        (694, 574, 762, 571, 1.8, 5.9, -2.4, col_b),
        (634, 602, 712, 598, 1.6, 6.7, -4.1, col_a),
        (724, 628, 798, 625, 1.9, 5.3, -1.6, col_b),
        (666, 656, 754, 652, 2.0, 7.1, -3.8, col_a),
        (612, 684, 702, 680, 1.8, 4.7, -2.9, col_b),
        (742, 696, 824, 693, 1.6, 7.9, -5.2, col_a),
    ]
    active = glints if is_home else glints[::2]
    out = [
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{sw}" '
        f'stroke-linecap="round" class="river-glint" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for x1, y1, x2, y2, sw, dur, delay, c in active
    ]
    return f'<g id="river-shimmer" opacity="{op}" filter="url(#blurTight)" style="mix-blend-mode:screen">\n      ' + "\n      ".join(out) + "\n    </g>"


def build_autumn_leaves(is_dark: bool, is_home: bool) -> str:
    """Slow-drifting golden autumn leaves with 3D tumble and varied sizes drifting through the valley."""
    colors = ["#c98d44", "#b87a38", "#d9a75c"] if is_dark else ["#e8a838", "#d97b29", "#f0c254"]
    op = "0.48" if is_dark else "0.86"
    leaves = [
        # (x, y, dur, delay, cls, scale)
        (165, 110, 16.7, -2.3, "leaf-a", 1.10),
        (395, 145, 21.1, -9.4, "leaf-b", 0.85),
        (610, 95, 19.3, -14.2, "leaf-a", 1.25),
        (820, 130, 23.9, -5.8, "leaf-b", 0.75),
        (1045, 105, 17.9, -11.5, "leaf-a", 1.00),
        (1210, 160, 22.7, -3.6, "leaf-b", 1.18),
        (290, 290, 20.3, -16.1, "leaf-b", 0.90),
        (940, 260, 18.1, -7.3, "leaf-a", 0.80),
    ]
    active = leaves if is_home else leaves[::2]
    out = []
    for idx, (x, y, dur, delay, cls, sc) in enumerate(active):
        c = colors[idx % len(colors)]
        rx = 3.2 * sc
        ry = 1.5 * sc
        out.append(
            f'<g transform="translate({x},{y})" opacity="{op}">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<ellipse cx="0" cy="0" rx="{rx:.2f}" ry="{ry:.2f}" fill="{c}" transform="rotate(-24)"/>'
            f"</g></g>"
        )
    return "\n      ".join(out)


def build_mist_leaves(is_dark: bool, is_home: bool) -> str:
    """Occasional golden autumn leaves drifting into the lower gorge mist and catching a warm highlight."""
    col = "#e8b45c" if is_dark else "#f5c962"
    op = ("0.78" if is_dark else "0.94") if is_home else ("0.68" if is_dark else "0.86")
    calm_cls = "" if is_home else ' class="calm-hide"'
    leaves = [
        # (x, y, dur, delay, cls)
        (486, 442, 31.7, -9.4, "mist-leaf-a"),
        (972, 468, 43.3, -24.1, "mist-leaf-b"),
    ]
    out = []
    for x, y, dur, delay, cls in leaves:
        out.append(
            f'<g transform="translate({x},{y})" opacity="{op}">'
            f'<g class="{cls}" style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s">'
            f'<circle cx="0" cy="0" r="10.5" fill="url(#mistLeafGlow)" class="mist-leaf-glow" '
            f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
            f'<ellipse cx="0" cy="0" rx="3.4" ry="1.6" fill="{col}" transform="rotate(-22)"/>'
            f"</g></g>"
        )
    return f'<g id="mist-leaves"{calm_cls}>\n        ' + "\n        ".join(out) + "\n      </g>"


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
            f'<circle cx="{cx}" cy="{cy}" r="{rh}" fill="url(#lanternHalo)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{rc:.1f}" fill="url(#lanternCore)" filter="url(#blurTight)"/>'
            f"</g>"
        )
    return "\n      ".join(out)


def build_stars(is_home: bool) -> str:
    stars = [
        (495, 28, 1.1, 4.5, -0.8), (620, 42, 1.3, 6.1, -2.4), (685, 22, 1.0, 5.3, -1.5),
        (745, 58, 1.2, 7.0, -4.2), (810, 32, 1.1, 4.9, -3.1), (875, 66, 1.3, 5.8, -0.5),
        (945, 26, 1.0, 6.7, -2.9), (1015, 52, 1.2, 4.7, -1.8), (1085, 24, 1.1, 6.3, -4.6),
        (652, 92, 0.9, 5.5, -2.1), (780, 108, 1.0, 6.9, -3.7), (912, 98, 0.9, 5.1, -1.1),
    ]
    active = stars if is_home else stars[::2]
    return "\n      ".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="#edf3ff" class="star-twinkle" '
        f'style="animation-duration:{dur:.1f}s;animation-delay:{delay:.1f}s"/>'
        for x, y, r, dur, delay in active
    )


def render_svg(b64_img: str, variant: str, surface: str) -> str:
    is_dark = variant == "dark"
    is_home = surface == "home"
    y_shift = -46 if is_home else 0

    falls_xml = build_waterfalls(is_dark, is_home)
    river_xml = build_river_shimmer(is_dark, is_home)
    leaves_xml = build_autumn_leaves(is_dark, is_home)
    mist_leaves_xml = build_mist_leaves(is_dark, is_home)
    lanterns_xml = build_elven_lanterns() if is_dark else ""
    stars_xml = build_stars(is_home) if is_dark else ""

    base_bg = "#0e1019" if is_dark else "#f0e9dd"
    rider_col = "#1b2234" if is_dark else "#2b231d"
    cloak_col = "#7e9ac2" if is_dark else "#4a3c30"
    img_filter = "" if is_dark else ' filter="url(#dayRichness)"'

    if is_home:
        extra_fade = '<rect x="0" y="595" width="1344" height="161" fill="url(#homeBottomFade)"/>'
    else:
        extra_fade = '<rect x="0" y="0" width="1344" height="756" fill="url(#chatVignette)"/>'

    # Conditional <defs> per (variant, surface)
    defs_parts = [
        """    <filter id="blurGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="5.5"/>
    </filter>
    <filter id="blurTight" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.5"/>
    </filter>"""
    ]
    if not is_dark:
        defs_parts.append(
            """    <filter id="blurSoft" x="-25%" y="-25%" width="150%" height="150%">
      <feGaussianBlur stdDeviation="7"/>
    </filter>
    <filter id="dayRichness" color-interpolation-filters="sRGB">
      <feColorMatrix type="saturate" values="1.12" result="sat"/>
      <feComponentTransfer in="sat">
        <feFuncR type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncG type="linear" slope="0.92" intercept="-0.01"/>
        <feFuncB type="linear" slope="0.91" intercept="-0.01"/>
      </feComponentTransfer>
    </filter>
    <linearGradient id="sunbeamGrad" x1="50%" y1="0%" x2="30%" y2="100%">
      <stop offset="0%" stop-color="#ffefc7" stop-opacity="0.22"/>
      <stop offset="55%" stop-color="#ffd996" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#ffd996" stop-opacity="0"/>
    </linearGradient>"""
        )
    else:
        defs_parts.append(
            """    <!-- Night Twilight & Lantern Gradients -->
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
      <stop offset="0%" stop-color="#ffda85" stop-opacity="0.74"/>
      <stop offset="45%" stop-color="#eba038" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#a85c10" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lanternCore" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff8d6" stop-opacity="0.96"/>
      <stop offset="60%" stop-color="#ffd070" stop-opacity="0.82"/>
      <stop offset="100%" stop-color="#e89428" stop-opacity="0.2"/>
    </radialGradient>
    <radialGradient id="nightCloudGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#0b1020" stop-opacity="0.92"/>
      <stop offset="55%" stop-color="#131c33" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="#1a2540" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="riderLanternHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff4cf" stop-opacity="0.88"/>
      <stop offset="45%" stop-color="#f6dc9b" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#d99830" stop-opacity="0"/>
    </radialGradient>"""
        )

    defs_parts.append(
        f"""    <!-- Waterfall Mist & Mist Leaf Highlight -->
    <radialGradient id="mistGrad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{"#b8d2ea" if is_dark else "#fffaf0"}" stop-opacity="{"0.26" if is_dark else "0.40"}"/>
      <stop offset="62%" stop-color="{"#7a98b8" if is_dark else "#e6eff5"}" stop-opacity="0.11"/>
      <stop offset="100%" stop-color="{"#3a4e68" if is_dark else "#d6e4ed"}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="mistLeafGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{"#ffeeb8" if is_dark else "#fff5cc"}" stop-opacity="{"0.72" if is_dark else "0.86"}"/>
      <stop offset="48%" stop-color="{"#e8a848" if is_dark else "#f5c156"}" stop-opacity="{"0.28" if is_dark else "0.36"}"/>
      <stop offset="100%" stop-color="{"#b86c1c" if is_dark else "#e89c28"}" stop-opacity="0"/>
    </radialGradient>"""
    )

    if is_home:
        defs_parts.append(
            f"""    <linearGradient id="homeBottomFade" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="0"/>
      <stop offset="52%" stop-color="{base_bg}" stop-opacity="0.58"/>
      <stop offset="86%" stop-color="{base_bg}" stop-opacity="0.94"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="1"/>
    </linearGradient>"""
        )
    else:
        defs_parts.append(
            f"""    <radialGradient id="chatVignette" cx="50%" cy="48%" r="74%">
      <stop offset="0%" stop-color="{base_bg}" stop-opacity="{0.28 if is_dark else 0.04}"/>
      <stop offset="72%" stop-color="{base_bg}" stop-opacity="{0.36 if is_dark else 0.10}"/>
      <stop offset="100%" stop-color="{base_bg}" stop-opacity="{0.58 if is_dark else 0.22}"/>
    </radialGradient>"""
        )
    defs_xml = "\n".join(defs_parts)

    # Conditional <style> per (variant, surface)
    style_parts = [
        """    /* Dual-Layer Shimmering Waterfalls, Rising Gorge Mist and River Glints */
    @keyframes fallFlowA {
      from { stroke-dashoffset: 97; }
      to { stroke-dashoffset: 0; }
    }
    @keyframes fallFlowB {
      from { stroke-dashoffset: 73; }
      to { stroke-dashoffset: 0; }
    }
    @keyframes fallMist {
      0%, 100% { transform: translateY(4px) scale(0.92); opacity: 0.46; }
      50% { transform: translateY(-6px) scale(1.08); opacity: 0.82; }
    }
    @keyframes riverGlint {
      0%, 100% { opacity: 0.14; transform: translateX(-3px); }
      38% { opacity: 0.92; transform: translateX(2px); }
      72% { opacity: 0.28; transform: translateX(4px); }
    }
    .fall-flow-a { stroke-dasharray: 18 14 9 16 14 26; animation: fallFlowA 4.3s linear infinite; }
    .fall-flow-b { stroke-dasharray: 11 13 7 17 9 16; animation: fallFlowB 3.1s linear infinite; }
    .fall-mist { transform-box: fill-box; transform-origin: center; animation: fallMist 10.1s ease-in-out infinite; }
    .river-glint { animation: riverGlint 5.3s ease-in-out infinite; }

    /* Drifting Autumn Leaves with 3D scaleY Tumble + Intermediate Flutter Stops */
    @keyframes leafDriftA {
      0% { transform: translate(0px, 0px) rotate(0deg) scaleY(1); opacity: 0; }
      12% { transform: translate(18px, 34px) rotate(42deg) scaleY(0.42); opacity: 0.95; }
      36% { transform: translate(46px, 108px) rotate(112deg) scaleY(-0.85); opacity: 0.88; }
      62% { transform: translate(32px, 184px) rotate(176deg) scaleY(0.38); opacity: 0.78; }
      86% { transform: translate(22px, 248px) rotate(228deg) scaleY(0.92); opacity: 0.56; }
      100% { transform: translate(14px, 288px) rotate(264deg) scaleY(0.65); opacity: 0; }
    }
    @keyframes leafDriftB {
      0% { transform: translate(0px, 0px) rotate(0deg) scaleY(1); opacity: 0; }
      14% { transform: translate(-16px, 38px) rotate(-38deg) scaleY(0.45); opacity: 0.90; }
      38% { transform: translate(-38px, 106px) rotate(-102deg) scaleY(-0.80); opacity: 0.82; }
      66% { transform: translate(-12px, 182px) rotate(-168deg) scaleY(0.35); opacity: 0.72; }
      88% { transform: translate(16px, 240px) rotate(-210deg) scaleY(0.90); opacity: 0.50; }
      100% { transform: translate(26px, 274px) rotate(-238deg) scaleY(0.60); opacity: 0; }
    }
    .leaf-a { transform-box: fill-box; transform-origin: center; animation: leafDriftA 18.1s ease-in-out infinite; }
    .leaf-b { transform-box: fill-box; transform-origin: center; animation: leafDriftB 21.1s ease-in-out infinite; }"""
    ]
    reduced_parts = ["      * { animation: none !important; }"]

    if not is_dark:
        style_parts.append(
            """    /* Coprime Golden-Hour Valley Sunbeams */
    @keyframes beamShimmer {
      0%, 100% { opacity: 0.54; transform: translateX(0px); }
      50% { opacity: 0.90; transform: translateX(12px); }
    }
    .beam-shimmer-a { animation: beamShimmer 19.7s ease-in-out infinite -5.3s; }
    .beam-shimmer-b { animation: beamShimmer 29.3s ease-in-out infinite -16.1s; }"""
        )
    else:
        style_parts.append(
            """    /* Night Moon Halo, Twinkling Stars and Asymmetric Elven Lanterns */
    @keyframes moonBreathe {
      0%, 100% { opacity: 0.72; transform: scale(0.96); }
      50% { opacity: 1; transform: scale(1.06); }
    }
    @keyframes starTwinkle {
      0%, 100% { opacity: 0.28; transform: scale(0.82); }
      50% { opacity: 1; transform: scale(1.2); }
    }
    @keyframes lanternA {
      0%, 100% { opacity: 0.72; }
      17% { opacity: 0.98; }
      39% { opacity: 0.68; }
      64% { opacity: 0.94; }
      83% { opacity: 0.76; }
    }
    @keyframes lanternB {
      0%, 100% { opacity: 0.88; }
      13% { opacity: 0.66; }
      44% { opacity: 1.00; }
      69% { opacity: 0.74; }
      88% { opacity: 0.92; }
    }
    @keyframes lanternC {
      0%, 100% { opacity: 0.76; }
      21% { opacity: 0.64; }
      47% { opacity: 0.96; }
      73% { opacity: 0.70; }
      91% { opacity: 0.88; }
    }
    .moon-halo { transform-origin: 550px 52px; animation: moonBreathe 14.9s ease-in-out infinite -5.7s; }
    .star-twinkle { transform-box: fill-box; transform-origin: center; animation: starTwinkle 5.5s ease-in-out infinite; }
    .lantern-a { animation: lanternA 5.1s ease-in-out infinite; }
    .lantern-b { animation: lanternB 6.3s ease-in-out infinite; }
    .lantern-c { animation: lanternC 5.7s ease-in-out infinite; }

    /* Nocturnal Occluding Cloud Wisps Drifting Past the Moonlit Valley Sky (normal blend) */
    @keyframes nightCloudDriftA {
      0% { transform: translateX(-180px); opacity: 0; }
      18% { opacity: 0.40; }
      82% { opacity: 0.40; }
      100% { transform: translateX(1260px); opacity: 0; }
    }
    @keyframes nightCloudDriftB {
      0% { transform: translateX(-220px); opacity: 0; }
      20% { opacity: 0.32; }
      80% { opacity: 0.32; }
      100% { transform: translateX(1300px); opacity: 0; }
    }
    .night-cloud-a { animation: nightCloudDriftA 61s linear infinite -17s; }
    .night-cloud-b { animation: nightCloudDriftB 89s linear infinite -53s; }"""
        )
        reduced_parts.extend([
            "      .lantern-a, .lantern-b, .lantern-c { opacity: 0.88; }",
            "      .star-twinkle { opacity: 0.8; }",
            "      .night-cloud-a, .night-cloud-b { opacity: 0; }",
        ])

    style_parts.append(
        """    /* Distant Elven Rider Crossing the High Curved Stone Bridge (prime 43s, enters ~2.5s after load) */
    @keyframes bridgeRider {
      0%, 22% { transform: translate(626px, 376px); opacity: 0; }
      26% { transform: translate(638px, 373px); opacity: 0.92; }
      58% { transform: translate(745px, 361px); opacity: 0.96; }
      90% { transform: translate(854px, 373px); opacity: 0.92; }
      94%, 100% { transform: translate(868px, 376px); opacity: 0; }
    }
    @keyframes riderTrot {
      0%, 100% { transform: translateY(0px); }
      50% { transform: translateY(-1.2px); }
    }
    @keyframes cloakSway {
      0%, 100% { transform: rotate(-4deg); }
      50% { transform: rotate(5deg); }
    }
    @keyframes legStrideA {
      0%, 100% { transform: rotate(-16deg); }
      50% { transform: rotate(18deg); }
    }
    @keyframes legStrideB {
      0%, 100% { transform: rotate(18deg); }
      50% { transform: rotate(-16deg); }
    }
    .bridge-rider { animation: bridgeRider 43s linear infinite -7s; }
    .rider-trot { animation: riderTrot 0.63s ease-in-out infinite; }
    .rider-cloak { transform-origin: 0.4px -8.2px; animation: cloakSway 1.37s ease-in-out infinite; }
    .horse-leg-a { transform-origin: -2.5px -1px; animation: legStrideA 0.63s ease-in-out infinite; }
    .horse-leg-b { transform-origin: 2.5px -1px; animation: legStrideB 0.63s ease-in-out infinite; }

    /* Gorge-Mist Highlighted Golden Leaves (coprime 31.7s / 43.3s) */
    @keyframes mistLeafDriftA {
      0%, 26% { transform: translate(0px, 0px) rotate(0deg) scaleY(1); opacity: 0; }
      34% { transform: translate(12px, 28px) rotate(36deg) scaleY(0.48); opacity: 0.92; }
      52% { transform: translate(32px, 84px) rotate(104deg) scaleY(-0.82); opacity: 0.88; }
      72% { transform: translate(44px, 140px) rotate(172deg) scaleY(0.42); opacity: 0.96; }
      84% { transform: translate(50px, 168px) rotate(214deg) scaleY(0.88); opacity: 0.72; }
      92%, 100% { transform: translate(54px, 184px) rotate(246deg) scaleY(0.65); opacity: 0; }
    }
    @keyframes mistLeafDriftB {
      0%, 34% { transform: translate(0px, 0px) rotate(0deg) scaleY(1); opacity: 0; }
      42% { transform: translate(-10px, 26px) rotate(-34deg) scaleY(0.46); opacity: 0.90; }
      58% { transform: translate(-24px, 82px) rotate(-98deg) scaleY(-0.78); opacity: 0.86; }
      76% { transform: translate(-28px, 138px) rotate(-164deg) scaleY(0.40); opacity: 0.95; }
      87% { transform: translate(-32px, 164px) rotate(-204deg) scaleY(0.86); opacity: 0.68; }
      95%, 100% { transform: translate(-34px, 180px) rotate(-234deg) scaleY(0.60); opacity: 0; }
    }
    @keyframes mistLeafHighlight {
      0%, 62% { transform: scale(0.45); opacity: 0; }
      76% { transform: scale(1.18); opacity: 0.95; }
      86% { transform: scale(1.05); opacity: 0.65; }
      94%, 100% { transform: scale(0.75); opacity: 0; }
    }
    .mist-leaf-a { transform-box: fill-box; transform-origin: center; animation: mistLeafDriftA 31.7s ease-in-out infinite; }
    .mist-leaf-b { transform-box: fill-box; transform-origin: center; animation: mistLeafDriftB 43.3s ease-in-out infinite; }
    .mist-leaf-glow { transform-box: fill-box; transform-origin: center; animation: mistLeafHighlight 31.7s ease-in-out infinite; }"""
    )
    reduced_parts.extend([
        "      .bridge-rider { transform: translate(745px, 361px); opacity: 0.85; }",
        "      .mist-leaf-a, .mist-leaf-b, .mist-leaf-glow { opacity: 0; }",
    ])

    style_xml = "\n\n".join(style_parts) + "\n\n    @media (prefers-reduced-motion: reduce) {\n" + "\n".join(reduced_parts) + "\n    }"

    if is_dark:
        lantern_op = "1" if is_home else "0.76"
        night_cloud_op = "1" if is_home else "0.75"
        mode_fx = f"""
    <!-- 2. Cool Moonlit Twilight Glaze on cliffs/foliage -->
    <rect x="0" y="0" width="1344" height="756" fill="url(#nightCliffGlaze)" style="mix-blend-mode:multiply"/>

    <!-- 3. Crescent Moon Halo & Twinkling Stars -->
    <g id="night-sky-fx" style="mix-blend-mode:screen">
      <circle cx="550" cy="52" r="78" fill="url(#moonHaloGrad)" class="moon-halo"/>
      {stars_xml}
    </g>

    <!-- 3b. Nocturnal Occluding Cloud Wisps (normal blend outside screen group) -->
    <g id="night-clouds" opacity="{night_cloud_op}">
      <g class="night-cloud-a">
        <ellipse cx="95" cy="64" rx="115" ry="18" fill="url(#nightCloudGrad)"/>
        <ellipse cx="155" cy="56" rx="76" ry="14" fill="url(#nightCloudGrad)"/>
      </g>
      <g class="night-cloud-b">
        <ellipse cx="110" cy="102" rx="132" ry="19" fill="url(#nightCloudGrad)"/>
        <ellipse cx="178" cy="96" rx="84" ry="14" fill="url(#nightCloudGrad)"/>
      </g>
    </g>

    <!-- 6. Asynchronously Glowing Elven Crystal Lanterns -->
    <g id="elven-lanterns" opacity="{lantern_op}" style="mix-blend-mode:screen">
      {lanterns_xml}
    </g>"""
    else:
        mode_fx = """
    <!-- 2. Soft Coprime Golden-Hour Valley Sunbeams -->
    <g id="day-sunbeams" style="mix-blend-mode:screen" filter="url(#blurSoft)">
      <polygon points="820,0 1040,0 760,520 560,520" fill="url(#sunbeamGrad)" class="beam-shimmer-a"/>
      <g opacity="0.72">
        <polygon points="620,0 790,0 620,480 460,480" fill="url(#sunbeamGrad)" class="beam-shimmer-b"/>
      </g>
    </g>"""

    rider_calm_cls = "bridge-rider" if is_home else "bridge-rider calm-hide"
    if is_dark:
        rider_dark_extras = (
            '\n          <!-- Moonlight rim highlight & warm glowing travel lantern (Dark mode visibility) -->\n'
            '          <path d="M -3.8 -3.0 Q 0.4 -4.3 3.4 -2.9 L 5.2 -5.0" fill="none" stroke="#c8dff7" stroke-width="0.65" stroke-linecap="round" opacity="0.92"/>\n'
            '          <circle cx="3.6" cy="-5.8" r="7.5" fill="url(#riderLanternHalo)" style="mix-blend-mode:screen"/>\n'
            '          <circle cx="3.6" cy="-5.8" r="1.25" fill="#f6dc9b"/>'
        )
        cloak_rim = ' stroke="#c8dff7" stroke-width="0.55"'
        head_rim = ' stroke="#c8dff7" stroke-width="0.45"'
    else:
        rider_dark_extras = ""
        cloak_rim = ""
        head_rim = ""

    rider_fx = f"""
    <!-- 5. Distant Elven Rider Crossing the High Curved Stone Bridge -->
    <g class="{rider_calm_cls}">
      <g class="rider-trot">
        <g transform="scale(1.35)">
          <!-- Horse silhouette with subtle counter-phase leg stride -->
          <ellipse cx="0" cy="-2" rx="4.2" ry="1.8" fill="{rider_col}"/>
          <line x1="-2.5" y1="-1" x2="-3.2" y2="2" stroke="{rider_col}" stroke-width="1" class="horse-leg-a"/>
          <line x1="2.5" y1="-1" x2="3.2" y2="2" stroke="{rider_col}" stroke-width="1" class="horse-leg-b"/>
          <path d="M 3.2 -2.6 L 5.2 -5.0 L 6.4 -4.2 L 4.4 -1.6 Z" fill="{rider_col}"/>
          <!-- Cloaked rider with subtle cloak sway -->
          <path d="M -1.5 -3.4 L 0.4 -8.2 L 2.2 -3.4 Z" fill="{cloak_col}"{cloak_rim} class="rider-cloak"/>
          <circle cx="0.6" cy="-9.2" r="1.15" fill="{rider_col}"{head_rim}/>{rider_dark_extras}
        </g>
      </g>
    </g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1344 756" preserveAspectRatio="xMidYMid slice">
  <defs>
{defs_xml}
  </defs>

  <style>
{style_xml}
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

    <!-- 4b. Sunlit / Moonlit River Shimmer Below the Bridge -->
    {river_xml}{rider_fx}

    <!-- 7. Drifting Golden Autumn Leaves -->
    <g id="autumn-leaves">
      {leaves_xml}
      {mist_leaves_xml}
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
