"""Generate the SVG cards used in the profile README.

Run:  python scripts/build.py            (all assets, fetches live GitHub data)
      python scripts/build.py --offline  (skip network; KPI/activity use fallback data)

Theme: "browser + business dashboard". Every SVG follows the viewer's
light/dark preference through a prefers-color-scheme media query.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import ssl
import sys
import urllib.request
from pathlib import Path

USER = "disyyy"
NAME = "Syafiq Albari"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

SANS = "'Segoe UI', Inter, -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'Cascadia Code', Consolas, 'SF Mono', Menlo, monospace"

THEME = f"""
:root{{--bg:#fffdf8;--panel:#ffffff;--soft:#f6f1e9;--line:#e9e2d6;--ink:#1f1b16;--muted:#7a7166;
--acc:#f2612d;--acc2:#1f9e8f;--acc3:#6d5dfc;--ok:#22a55a;--chip:#fbf3ea}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0d1117;--panel:#151b23;--soft:#1b222c;--line:#2b3440;
--ink:#e8edf2;--muted:#8d97a3;--acc:#ff8456;--acc2:#3cc9b8;--acc3:#9a8dff;--ok:#3fd07a;--chip:#1e2630}}}}
text{{font-family:{SANS};fill:var(--ink)}}
.mono{{font-family:{MONO}}}
.muted{{fill:var(--muted)}}
.bg{{fill:var(--bg)}} .panel{{fill:var(--panel)}} .soft{{fill:var(--soft)}}
.stroke{{stroke:var(--line);fill:none}} .line{{fill:var(--line)}}
.acc{{fill:var(--acc)}} .acc2{{fill:var(--acc2)}} .acc3{{fill:var(--acc3)}} .ok{{fill:var(--ok)}}
.chip{{fill:var(--chip);stroke:var(--line)}}
.fade{{opacity:0;animation:fade .6s ease-out forwards}}
@keyframes fade{{from{{opacity:0;transform:translateY(6px)}}to{{opacity:1;transform:none}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.fade{{opacity:1}}.bar,.fill{{transform:none}}.draw,.trend{{stroke-dashoffset:0}}.rot:first-of-type{{opacity:1}}}}
"""


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def svg(w: int, h: int, label: str, body: str, extra_css: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>'
        f"<style>{THEME}{extra_css}</style>{body}</svg>"
    )


def chrome(x: float, y: float, w: float, h: float, tab: str, url: str, r: int = 14) -> str:
    """A browser window frame. Content area starts at y + 44."""
    return f"""
<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" class="panel" stroke="var(--line)"/>
<path d="M{x} {y+44}H{x+w}" class="stroke"/>
<circle cx="{x+20}" cy="{y+22}" r="5.5" fill="#ff5f57"/><circle cx="{x+38}" cy="{y+22}" r="5.5" fill="#febc2e"/>
<circle cx="{x+56}" cy="{y+22}" r="5.5" fill="#28c840"/>
<rect x="{x+76}" y="{y+11}" width="{min(170, w*0.3):.0f}" height="24" rx="7" class="soft"/>
<text x="{x+88}" y="{y+27}" font-size="11.5" class="muted">{esc(tab)}</text>
<rect x="{x + 76 + min(170, w*0.3) + 10:.0f}" y="{y+11}" width="{w - (76 + min(170, w*0.3) + 10) - 16:.0f}" height="24" rx="12" class="soft"/>
<text x="{x + 76 + min(170, w*0.3) + 26:.0f}" y="{y+27}" font-size="11.5" class="mono muted">🔒 {esc(url)}</text>
"""


def chip(x: float, y: float, label: str, size: float = 12, color: str = "var(--acc)") -> tuple[str, float]:
    w = len(label) * size * 0.58 + 26
    s = (
        f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{size+14}" rx="{(size+14)/2}" class="chip"/>'
        f'<circle cx="{x+12}" cy="{y+(size+14)/2}" r="3.5" fill="{color}"/>'
        f'<text x="{x+20}" y="{y+size+3.5}" font-size="{size}">{esc(label)}</text>'
    )
    return s, w


# --------------------------------------------------------------------------- hero
def hero() -> str:
    words = [
        "digitize small businesses.",
        "turn data into decisions.",
        "save teams hours of work.",
    ]
    n = len(words)
    rot = "".join(
        f'<text x="56" y="250" font-size="24" font-weight="600" class="rot" '
        f'style="animation-delay:{i*3}s" fill="var(--acc)"><tspan fill="var(--acc)">{esc(w)}</tspan></text>'
        for i, w in enumerate(words)
    )
    chips, cx = "", 56.0
    for lab, col in [("React", "#61dafb"), ("Node.js", "#3c873a"), ("Express", "var(--muted)"),
                     ("MongoDB", "#47a248"), ("Tailwind", "#06b6d4")]:
        s, w = chip(cx, 300, lab, 12.5, col)
        chips += s
        cx += w + 8

    # mini dashboard illustration (no fake numbers, purely decorative)
    pts = [(0, 70), (40, 58), (80, 64), (120, 40), (160, 46), (200, 22), (240, 28), (280, 8)]
    ox, oy = 640, 150
    path = "M" + " L".join(f"{ox+x},{oy+y}" for x, y in pts)
    area = path + f" L{ox+280},{oy+90} L{ox},{oy+90} Z"
    bars = "".join(
        f'<rect x="{652+i*46}" y="{330-h}" width="26" height="{h}" rx="5" class="bar" '
        f'style="animation-delay:{.8+i*.12:.2f}s" fill="{c}"/>'
        for i, (h, c) in enumerate([(30, "var(--acc2)"), (46, "var(--acc2)"), (38, "var(--acc2)"),
                                     (58, "var(--acc)"), (44, "var(--acc2)"), (66, "var(--acc)")])
    )
    css = f"""
.rot{{opacity:0;animation:rot {n*3}s infinite}}
@keyframes rot{{0%{{opacity:0;transform:translateY(10px)}}4%,30%{{opacity:1;transform:none}}
34%,100%{{opacity:0;transform:translateY(-10px)}}}}
.pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-out infinite}}
@keyframes pulse{{0%{{transform:scale(1);opacity:.6}}100%{{transform:scale(3);opacity:0}}}}
.draw{{stroke-dasharray:420;stroke-dashoffset:420;animation:draw 1.8s .3s ease-out forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.bar{{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .7s ease-out forwards}}
@keyframes grow{{to{{transform:scaleY(1)}}}}
.toast{{opacity:0;animation:toast 6s 1.6s infinite}}
@keyframes toast{{0%{{opacity:0;transform:translateY(8px)}}8%,60%{{opacity:1;transform:none}}70%,100%{{opacity:0}}}}
.cursor{{animation:blink 1s steps(1) infinite}} @keyframes blink{{50%{{opacity:0}}}}
"""
    body = f"""
<defs><pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse">
<circle cx="2" cy="2" r="1" fill="var(--line)"/></pattern>
<linearGradient id="ar" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="var(--acc)" stop-opacity=".28"/>
<stop offset="1" stop-color="var(--acc)" stop-opacity="0"/></linearGradient></defs>
<rect width="1000" height="420" rx="18" class="bg"/>
{chrome(8, 8, 984, 404, "syafiq — portfolio", f"github.com/{USER}", 16)}
<rect x="9" y="53" width="982" height="358" fill="url(#dots)" opacity=".7"/>

<g class="fade" style="animation-delay:.1s">
<rect x="56" y="90" width="178" height="30" rx="15" class="chip"/>
<circle cx="74" cy="105" r="5" class="ok pulse"/><circle cx="74" cy="105" r="5" class="ok"/>
<text x="88" y="110" font-size="13" font-weight="600">Open to internship</text></g>

<g class="fade" style="animation-delay:.25s">
<text x="56" y="160" font-size="18" class="muted">Hi there, I'm</text>
<text x="54" y="212" font-size="52" font-weight="800" letter-spacing="-1">{esc(NAME)}<tspan fill="var(--acc)">.</tspan></text></g>

<text x="56" y="250" font-size="24" font-weight="600" class="fade" style="animation-delay:.4s"><tspan class="muted">I build web apps that</tspan></text>
<g transform="translate(0 30)">{rot}</g>
{chips}
<text x="56" y="372" font-size="13" class="muted fade" style="animation-delay:.7s">Informatics student · Web Developer · Indonesia</text>

<g class="fade" style="animation-delay:.5s">
<rect x="612" y="84" width="350" height="290" rx="14" class="panel" stroke="var(--line)"/>
<text x="634" y="114" font-size="13" font-weight="700">Business dashboard</text>
<text x="940" y="114" font-size="11" class="muted" text-anchor="end">live</text>
<circle cx="946" cy="110" r="3.5" class="ok"/>
<path d="{area}" fill="url(#ar)" class="fade" style="animation-delay:1.4s"/>
<path d="{path}" fill="none" stroke="var(--acc)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" class="draw"/>
<circle cx="{ox+280}" cy="{oy+8}" r="5" class="acc fade" style="animation-delay:2s"/>
<path d="M634 336H940" class="stroke"/>
{bars}
</g>
<g class="toast"><rect x="760" y="160" width="182" height="40" rx="10" class="panel" stroke="var(--line)"/>
<rect x="772" y="170" width="20" height="20" rx="6" class="acc2"/>
<path d="M777 180l4 4 7-8" stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round"/>
<text x="802" y="185" font-size="12.5" font-weight="600">Order saved ✔</text></g>
"""
    return svg(1000, 420, f"{NAME}: Web Developer and informatics student from Indonesia. "
               "I build web apps that digitize small businesses. Open to internship.", body, css)


# --------------------------------------------------------------------------- KPI
def kpi(stats: dict) -> str:
    cards = [
        ("Public repositories", str(stats["repos"]), "on GitHub", "var(--acc)"),
        ("Contributions", str(stats["total"]), "in the last 12 months", "var(--acc2)"),
        ("Main stack", "MERN", "React · Express · MongoDB", "var(--acc3)"),
        ("Focus", "Web × Biz", "tools that grow businesses", "var(--ok)"),
    ]
    body = '<rect width="1000" height="128" rx="16" class="bg"/>'
    for i, (t, v, sub, col) in enumerate(cards):
        x = 8 + i * 248
        body += f"""<g class="fade" style="animation-delay:{.1+i*.12:.2f}s">
<rect x="{x}" y="8" width="236" height="112" rx="14" class="panel" stroke="var(--line)"/>
<rect x="{x}" y="28" width="4" height="30" rx="2" fill="{col}"/>
<text x="{x+22}" y="42" font-size="12.5" class="muted" font-weight="600">{esc(t.upper())}</text>
<text x="{x+22}" y="84" font-size="32" font-weight="800" letter-spacing="-.5">{esc(v)}</text>
<text x="{x+22}" y="106" font-size="12" class="muted">{esc(sub)}</text></g>"""
    label = (f"{stats['repos']} public repositories, {stats['total']} contributions in the last year, "
             "main stack MERN, focus on web for business.")
    return svg(1000, 128, label, body)


# --------------------------------------------------------------------------- projects
def illo_pos() -> str:
    tiles = "".join(
        f'<rect x="{22+(i%3)*46}" y="{70+(i//3)*40}" width="40" height="34" rx="6" '
        f'class="{"acc" if i==4 else "soft"}" stroke="var(--line)"/>'
        for i in range(9)
    )
    rows = "".join(
        f'<rect x="176" y="{80+i*16}" width="{50-(i%2)*14}" height="6" rx="3" class="line fade" '
        f'style="animation-delay:{.4+i*.35:.2f}s"/>'
        for i in range(5)
    )
    return f"""{tiles}<rect x="164" y="66" width="72" height="128" rx="6" class="soft" stroke="var(--line)"/>
<text x="176" y="76" font-size="8" class="mono muted" dy="-1">receipt</text>{rows}
<rect x="172" y="170" width="56" height="16" rx="5" class="acc2"/>
<text x="200" y="181.5" font-size="9" fill="#fff" text-anchor="middle" font-weight="700" style="fill:#fff">PAY</text>"""


def illo_article() -> str:
    return """<rect x="22" y="66" width="140" height="128" rx="8" class="soft" stroke="var(--line)"/>
<rect x="32" y="76" width="120" height="48" rx="5" class="acc2" opacity=".85"/>
<rect x="32" y="134" width="100" height="7" rx="3" class="line"/><rect x="32" y="148" width="116" height="6" rx="3" class="line"/>
<rect x="32" y="160" width="84" height="6" rx="3" class="line"/><rect x="32" y="176" width="44" height="10" rx="5" class="acc"/>
<circle cx="203" cy="110" r="30" class="soft" stroke="var(--line)"/>
<path d="M203 110V90" stroke="var(--ink)" stroke-width="3" stroke-linecap="round"/>
<path d="M203 110h14" stroke="var(--acc)" stroke-width="3" stroke-linecap="round" class="spin"/>
<circle cx="203" cy="110" r="3" class="acc"/>
<rect x="176" y="156" width="54" height="22" rx="11" class="chip"/><text x="203" y="171" font-size="9.5" text-anchor="middle">07:00</text>"""


def illo_phone() -> str:
    items = "".join(
        f'<rect x="96" y="{92+i*24}" width="60" height="18" rx="5" class="soft fade" stroke="var(--line)" '
        f'style="animation-delay:{.3+i*.25:.2f}s"/><circle cx="106" cy="{101+i*24}" r="4" class="{["acc","acc2","acc3","ok"][i]}"/>'
        for i in range(4)
    )
    return f"""<rect x="84" y="64" width="84" height="134" rx="14" class="panel" stroke="var(--ink)" stroke-width="2"/>
<rect x="112" y="70" width="28" height="5" rx="2.5" class="line"/>{items}
<rect x="96" y="188" width="60" height="4" rx="2" class="line"/>"""


def illo_ml() -> str:
    cells = "".join(
        f'<rect x="{22+(i%3)*44}" y="{66+(i//3)*44}" width="38" height="38" rx="7" class="soft" stroke="var(--line)"/>'
        f'<circle cx="{41+(i%3)*44}" cy="{85+(i//3)*44}" r="10" fill="{["#f4a261","#e76f51","#f4a261","#e9967a","#f4a261","#e76f51","#e9967a","#f4a261","#e76f51"][i]}"/>'
        for i in range(9)
    )
    bars = "".join(
        f'<text x="160" y="{90+i*30}" font-size="9" class="muted">{lab}</text>'
        f'<rect x="160" y="{95+i*30}" width="70" height="7" rx="3.5" class="line"/>'
        f'<rect x="160" y="{95+i*30}" width="{w}" height="7" rx="3.5" fill="{c}" class="fill" style="animation-delay:{.4+i*.25:.2f}s"/>'
        for i, (lab, w, c) in enumerate([("tree 94%", 66, "var(--acc)"), ("svm 94%", 65, "var(--acc2)"), ("bayes 92%", 64, "var(--acc3)")])
    )
    return cells + bars


def illo_scale() -> str:
    return """<path d="M129 76v104" stroke="var(--ink)" stroke-width="3"/><rect x="105" y="180" width="48" height="8" rx="3" style="fill:var(--ink)"/>
<g class="tilt"><path d="M59 96h140" stroke="var(--ink)" stroke-width="3" stroke-linecap="round"/>
<path d="M59 96l-22 44h44zM199 96l-22 44h44z" fill="none" stroke="var(--muted)" stroke-width="1.5"/>
<path d="M33 140a26 10 0 0 0 52 0z" class="acc2"/><path d="M173 140a26 10 0 0 0 52 0z" class="acc"/>
<text x="59" y="128" font-size="13" font-weight="800" text-anchor="middle">1/2</text>
<text x="199" y="128" font-size="13" font-weight="800" text-anchor="middle">1/6</text></g>
<circle cx="129" cy="76" r="6" class="acc"/>"""


def illo_trophy() -> str:
    rows = "".join(
        f'<rect x="24" y="{70+i*30}" width="128" height="22" rx="5" class="panel fade" stroke="var(--line)" '
        f'style="animation-delay:{.3+i*.25:.2f}s"/><rect x="32" y="{78+i*30}" width="{60-(i%2)*18}" height="6" rx="3" class="line"/>'
        f'<rect x="{112}" y="{75+i*30}" width="32" height="12" rx="6" class="{"ok" if i < 3 else "acc"}"/>'
        for i in range(4)
    )
    return rows + """<path d="M178 92h44v14c0 18-10 30-22 30s-22-12-22-30z" class="acc"/>
<path d="M178 98h-10c0 12 6 18 14 18M222 98h10c0 12-6 18-14 18" stroke="var(--acc)" stroke-width="3" fill="none"/>
<rect x="194" y="136" width="12" height="20" class="acc"/><rect x="182" y="156" width="36" height="10" rx="3" class="acc"/>
<text x="200" y="118" font-size="16" font-weight="800" text-anchor="middle" fill="#fff" style="fill:#fff">1</text>
<text x="200" y="190" font-size="10" text-anchor="middle" class="muted">SGD-RC</text>"""


def illo_landscape() -> str:
    return """<rect x="22" y="66" width="214" height="152" rx="8" class="soft" stroke="var(--line)"/>
<circle cx="190" cy="100" r="16" class="acc fade" style="animation-delay:.3s"/>
<path d="M22 170 Q70 120 120 160 T236 140 V218 H22Z" class="acc2" opacity=".55"/>
<path d="M22 190 Q90 160 150 186 T236 176 V218 H22Z" class="acc2" opacity=".9"/>
<path d="M40 205h40M95 200h50M160 207h50" stroke="#fff" stroke-width="2" opacity=".5"/>
<rect x="34" y="78" width="70" height="8" rx="4" class="panel"/><rect x="34" y="92" width="48" height="6" rx="3" class="panel" opacity=".7"/>"""


def illo_checklist() -> str:
    items = "".join(
        f'<g class="fade" style="animation-delay:{.3+i*.25:.2f}s"><rect x="96" y="{92+i*24}" width="60" height="18" rx="5" class="soft" stroke="var(--line)"/>'
        f'<rect x="101" y="{97+i*24}" width="8" height="8" rx="2" class="{"ok" if i < 3 else "line"}"/>'
        f'<rect x="114" y="{99+i*24}" width="{34-(i%2)*10}" height="4" rx="2" class="line"/></g>'
        for i in range(4)
    )
    return f"""<rect x="84" y="64" width="84" height="134" rx="14" class="panel" stroke="var(--ink)" stroke-width="2"/>
<rect x="112" y="70" width="28" height="5" rx="2.5" class="line"/>{items}
<rect x="96" y="188" width="60" height="4" rx="2" class="line"/>
<circle cx="196" cy="96" r="14" class="acc3 fade" style="animation-delay:1.3s"/>
<path d="M190 96l4 4 8-8" stroke="#fff" stroke-width="2.4" fill="none" stroke-linecap="round" class="fade" style="animation-delay:1.3s"/>"""


PROJECTS = [
    ("sgdrc", "Website SGDRC", "Robotics competition site",
     ["Registration with email verification,", "payment checks, admin dashboard", "and PDF certificates."],
     ["Next.js", "MySQL", "JWT"], illo_trophy, "sgdrc/admin/dashboard"),
    ("webkasir", "WebKasir", "Cafe point-of-sale system",
     ["Take orders, track their status,", "manage the menu and see daily", "sales, all in one dashboard."],
     ["React", "Express", "MongoDB"], illo_pos, "localhost:3000/dashboard"),
    ("kkn-web", "KKN 235 Website", "Village program site",
     ["Live site for a 40-day village", "program: work plans, gallery and", "news. Auto-deployed on Vercel."],
     ["HTML", "CSS", "JavaScript"], illo_landscape, "kkn-cikancana-235.vercel.app"),
    ("kkn-app", "KKN 235 App", "KKN team app",
     ["Attendance, duty roster, logbook", "with photo proof, work-plan", "progress and PDF export."],
     ["Kotlin", "Compose", "Firebase"], illo_checklist, "app/KKN-235-Cikancana"),
    ("siwaris", "Si-Waris", "Faraid calculator",
     ["Team project (System Analyst).", "Rewrote the faraid engine with", "19 automated tests: 'aul, radd."],
     ["JavaScript", "Node test", "CI"], illo_scale, "disyyy.github.io/SiWaris"),
    ("gerdmate-android", "GERDMate Android", "Mobile companion app",
     ["GERD education, meal-time", "reminders and daily logs in a", "native Android app."],
     ["Kotlin", "Android"], illo_phone, "app/GERDMateAPPV2"),
]


def project(p) -> str:
    slug, title, kind, lines, tags, illo, url = p
    css = """.tilt{transform-origin:129px 96px;animation:tilt 4s ease-in-out infinite}@keyframes tilt{0%,100%{transform:rotate(-4deg)}50%{transform:rotate(4deg)}}
.spin{transform-origin:203px 110px;animation:spin 6s linear infinite}@keyframes spin{to{transform:rotate(360deg)}}
.fill{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:fx .9s ease-out forwards}
@keyframes fx{to{transform:scaleX(1)}}"""
    desc = "".join(f'<text x="268" y="{132+i*19}" font-size="13" class="muted">{esc(l)}</text>' for i, l in enumerate(lines))
    tg, tx = "", 268.0
    for t in tags:
        w = len(t) * 6.6 + 18
        tg += (f'<rect x="{tx}" y="200" width="{w:.0f}" height="22" rx="6" class="chip"/>'
               f'<text x="{tx+9}" y="215" font-size="11" class="mono">{esc(t)}</text>')
        tx += w + 6
    body = f"""<rect width="490" height="240" rx="16" class="bg"/>
{chrome(4, 4, 482, 232, title.lower(), url, 14)}
<rect x="14" y="58" width="230" height="168" rx="10" class="soft" opacity=".55"/>
{illo()}
<text x="268" y="84" font-size="11" class="muted" font-weight="700" letter-spacing="1">{esc(kind.upper())}</text>
<text x="268" y="110" font-size="19" font-weight="800">{esc(title)}<tspan fill="var(--acc)"> ↗</tspan></text>
{desc}{tg}"""
    return slug, svg(490, 240, f"{title}: {kind}. {' '.join(lines)} Built with {', '.join(tags)}.", body, css)


# --------------------------------------------------------------------------- stack (kanban)
STACK = [
    ("Frontend", "var(--acc)", ["HTML & CSS", "JavaScript", "TypeScript", "React", "Next.js", "Tailwind CSS", "Bootstrap", "jQuery"]),
    ("Backend & Data", "var(--acc2)", ["Node.js", "Express", "PHP", "MySQL", "PostgreSQL", "MongoDB", "Firebase", "REST API · JWT"]),
    ("Mobile & ML", "var(--acc3)", ["Kotlin", "Jetpack Compose", "Android Studio", "Python", "scikit-learn", "OpenCV", "Jupyter"]),
    ("Tools", "var(--ok)", ["Git & GitHub", "Docker", "Vercel", "Postman", "Figma", "VS Code"]),
]


def stack() -> str:
    colw, gap = 236, 12
    rows = max(len(s[2]) for s in STACK)
    h = 70 + rows * 40 + 20
    body = f'<rect width="1000" height="{h}" rx="16" class="bg"/>'
    for c, (title, col, items) in enumerate(STACK):
        x = 8 + c * (colw + gap)
        body += f"""<rect x="{x}" y="8" width="{colw}" height="{h-16}" rx="14" class="soft" stroke="var(--line)"/>
<circle cx="{x+20}" cy="36" r="5" fill="{col}"/>
<text x="{x+32}" y="41" font-size="14" font-weight="700">{esc(title)}</text>
<rect x="{x+colw-40}" y="26" width="26" height="20" rx="10" class="panel" stroke="var(--line)"/>
<text x="{x+colw-27}" y="40" font-size="11" text-anchor="middle" class="muted">{len(items)}</text>"""
        for i, it in enumerate(items):
            y = 60 + i * 40
            body += f"""<g class="fade" style="animation-delay:{.1+c*.15+i*.07:.2f}s">
<rect x="{x+12}" y="{y}" width="{colw-24}" height="32" rx="8" class="panel" stroke="var(--line)"/>
<rect x="{x+12}" y="{y+8}" width="3" height="16" rx="1.5" fill="{col}"/>
<text x="{x+26}" y="{y+21}" font-size="13">{esc(it)}</text></g>"""
    label = "Tech stack. " + " ".join(f"{t}: {', '.join(i)}." for t, _, i in STACK)
    return svg(1000, h, label, body)


# --------------------------------------------------------------------------- activity chart
def fetch(url: str) -> str:
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-builder"})
    with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
        return r.read().decode("utf-8")


def contributions() -> list[tuple[dt.date, int]]:
    page = fetch(f"https://github.com/users/{USER}/contributions")
    dates = dict(re.findall(r'data-date="([\d-]+)"[^>]*?id="([^"]+)"', page))
    dates = {v: k for k, v in dates.items()}  # id -> date
    days = []
    for cid, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)', page):
        if cid not in dates:
            continue
        m = re.match(r"(\d+) contribution", text)
        days.append((dt.date.fromisoformat(dates[cid]), int(m.group(1)) if m else 0))
    return sorted(days)


def activity(days: list[tuple[dt.date, int]]) -> str:
    weeks: list[tuple[dt.date, int]] = []
    for d, n in days:
        start = d - dt.timedelta(days=(d.weekday() + 1) % 7)
        if weeks and weeks[-1][0] == start:
            weeks[-1] = (start, weeks[-1][1] + n)
        else:
            weeks.append((start, n))
    weeks = weeks[-53:]
    total = sum(n for _, n in weeks)
    peak = max(weeks, key=lambda w: w[1]) if weeks else (dt.date.today(), 0)
    active = sum(1 for _, n in days if n)
    top = max(1, peak[1])
    W, H = 1000, 300
    x0, x1, y0, y1 = 56, 976, 250, 110
    bw = (x1 - x0) / max(1, len(weeks))
    bars, months, last_m, last_x = "", "", None, -99.0
    for i, (d, n) in enumerate(weeks):
        bh = max(2, (y0 - y1) * n / top) if n else 2
        x = x0 + i * bw
        cls = "acc" if (d, n) == peak and n else ("acc2" if n else "line")
        bars += (f'<rect x="{x+1.5:.1f}" y="{y0-bh:.1f}" width="{bw-3:.1f}" height="{bh:.1f}" rx="2.5" class="{cls} bar" '
                 f'style="animation-delay:{i*0.015:.3f}s"><title>Week of {d:%d %b %Y}: {n}</title></rect>')
        if d.month != last_m and x - last_x > 34:
            last_x = x
            months += f'<text x="{x+1:.0f}" y="272" font-size="11" class="muted">{d:%b}</text>'
            last_m = d.month
    # 4-week moving average line
    avg = []
    for i in range(len(weeks)):
        win = [n for _, n in weeks[max(0, i - 3): i + 1]]
        avg.append(sum(win) / len(win))
    line = " L".join(f"{x0 + i*bw + bw/2:.1f},{y0 - (y0-y1)*a/top:.1f}" for i, a in enumerate(avg))
    grid = "".join(f'<path d="M{x0} {y0-(y0-y1)*f:.0f}H{x1}" class="stroke" stroke-dasharray="3 5"/>' for f in (0.5, 1))
    stats = [("Total", f"{total}", "contributions"), ("Active days", f"{active}", "of the last year"),
             ("Best week", f"{peak[1]}", f"week of {peak[0]:%d %b}")]
    st = ""
    for i, (a, b, c) in enumerate(stats):
        x = 56 + i * 190
        st += (f'<text x="{x}" y="54" font-size="11.5" class="muted" font-weight="600">{esc(a.upper())}</text>'
               f'<text x="{x}" y="86" font-size="26" font-weight="800">{esc(b)}'
               f'<tspan font-size="12" font-weight="400" class="muted" dx="6">{esc(c)}</tspan></text>')
    css = """.bar{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .6s ease-out forwards}
@keyframes grow{to{transform:scaleY(1)}}
.trend{stroke-dasharray:2000;stroke-dashoffset:2000;animation:draw 2.4s 1s ease-out forwards}@keyframes draw{to{stroke-dashoffset:0}}"""
    legend = ('<rect x="760" y="44" width="10" height="10" rx="2" class="acc2"/><text x="776" y="53" font-size="11.5" class="muted">weekly commits</text>'
              '<path d="M870 49h18" stroke="var(--acc3)" stroke-width="2.5"/><text x="894" y="53" font-size="11.5" class="muted">4-wk trend</text>')
    body = f"""<rect width="{W}" height="{H}" rx="16" class="bg"/>
<rect x="8" y="8" width="{W-16}" height="{H-16}" rx="14" class="panel" stroke="var(--line)"/>
{st}{legend}{grid}<path d="M{x0} {y0}H{x1}" class="stroke"/>{bars}
<path d="M{line}" fill="none" stroke="var(--acc3)" stroke-width="2.5" stroke-linejoin="round" class="trend"/>
{months}<text x="{x1}" y="288" font-size="10" class="muted" text-anchor="end">updated {dt.date.today():%d %b %Y}</text>"""
    return svg(W, H, f"Weekly GitHub contributions over the last year: {total} in total, "
               f"{active} active days, best week {peak[1]} contributions.", body, css)


# --------------------------------------------------------------------------- main
def main() -> None:
    offline = "--offline" in sys.argv
    OUT.mkdir(exist_ok=True)
    stats = {"repos": 24, "total": 0}
    days: list[tuple[dt.date, int]] = []
    if not offline:
        try:
            stats["repos"] = json.loads(fetch(f"https://api.github.com/users/{USER}"))["public_repos"]
        except Exception as e:  # keep fallback
            print("repo count fallback:", e)
        try:
            days = contributions()
        except Exception as e:
            print("contributions fallback:", e)
    if not days:
        today = dt.date.today()
        days = [(today - dt.timedelta(days=i), 0) for i in range(364, -1, -1)]
    stats["total"] = sum(n for _, n in days)

    files = {"hero.svg": hero(), "kpi.svg": kpi(stats), "stack.svg": stack(), "activity.svg": activity(days)}
    for p in PROJECTS:
        slug, content = project(p)
        files[f"project-{slug}.svg"] = content
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
        print(f"wrote assets/{name}")


if __name__ == "__main__":
    main()
