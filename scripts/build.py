"""Build both profile themes offline from the public snapshot and editorial copy."""
import json
from html import escape
from pathlib import Path
import re
import textwrap
from xml.etree import ElementTree

import animation
from animation import INK, SNOW, ICE

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
DATA = json.loads((ROOT / "data/github.json").read_text(encoding="utf-8"))
COPY = json.loads((ROOT / "data/projects.json").read_text(encoding="utf-8"))
USER = DATA["profile"]
NAME = USER["name"] or USER["login"]
REDUCE = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
ICONS = {
    "hostel": "M2 21h20M5 21V4q0-2 2-2h10q2 0 2 2v17M9 7h1m4 0h1M9 11h1m4 0h1M10 21v-6h4v6",
    "Dart": "M2 9l7-7h6l7 7v10l-3 3H9l-7-7ZM2 9h10l10 10M9 2v7l10 13M9 9v8l5 5",
    "star": "M12 2l3 6.5 7 1-5 5 1.2 7L12 18l-6.2 3.5 1.2-7-5-5 7-1Z",
    "repo": "M5 18V5q0-2 2-2h12v18H7a2 2 0 1 1 0-4h12M9 3v6l2-1.5L13 9V3",
    "people": "M3 20v-2a5 5 0 0 1 5-5h3a5 5 0 0 1 5 5v2M13 7a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0M16 4q5 3 0 6m2 4q4 1 3.5 6",
    "pulse": "M2 12h5l3-9 4 18 3-9h5",
    "cube": "M12 1.8 21 7v10l-9 5.2L3 17V7ZM3 7l9 5 9-5M12 12v10M8 4.2l9 5v3.3",
    "scan": "M14 21H5V3h10l4 4v4M14 3v5h5M9 8h1m-1 4h3m-3 4h1M20 16.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0m-1 2.5 3 3",
    "mountain": "M2 20 10 5l5 9 3-5 5 11ZM7 11l3 2 3-2M21 5a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
    "lock": "M7 10V7a5 5 0 0 1 10 0v3M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2M12 14v3",
    "arrow": "M5 19 19 5M6 5h13v13",
    "GitHub": "M9 22v-3q-6 1-7-3m7 3q0-2 1-2.5C4 16 1 12 4.5 6q-.5-2 0-4l4 2q3.5-1 7 0l4-2q.5 2 0 4C23 12 20 16 14 16.5q1 1 1 3V22",
    "Email": "M2 5h20v14H2ZM2 6l10 7L22 6",
    "LinkedIn": "M4 9v11M4 4v.2M10 20V9m0 5a5 5 0 0 1 10 0v6",
    "Shell": "M3 5l7 7-7 7m9 0h9",
    "HTML": "M3 2h18l-2 18-7 2-7-2ZM16 7H8l.5 5h7l-.5 4-3 1-3-1",
    "CSS": "M3 2h18l-2 18-7 2-7-2ZM8 7h8l-1 9-3 1-3-1m1-5h5",
    "JavaScript": "M2 2h20v20H2ZM10 10v6q0 4-4 1m12-6q-4-3-4 1c0 2 5 1 4 5q-2 2-5 0",
    "Rust": "M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M9 16V8h4a2 2 0 0 1 0 4H9m4 0 3 4",
    "C": "M21 7 12 2 3 7v10l9 5 9-5M16 9a5 5 0 1 0 0 6",
    "Python": "M12 3H9Q6 3 6 6v1h6M6 9H4q-3 0-3 4t4 4m1 0v-2q0-3 3-3h6q3 0 3-3V6q0-3-3-3h-3M10 5h.1M12 21h3q3 0 3-3v-1h-6m6-2h2q3 0 3-4t-4-4M6 17q0 4 3 4h3m2-2h.1",
}


def icon(key, x, y, size, color):
    extra = ""
    if key == "Rust":
        extra = "".join(f'<path transform="rotate({n*22.5} 12 12)" d="M12 2v2"/>'
                        for n in range(16))
    return (f'<g transform="translate({x} {y}) scale({size/24:.4f})" stroke="{color}" '
            f'fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{ICONS[key]}"/>{extra}</g>')


def label(x, y, value, size, color, weight=500, extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" {extra}>{escape(str(value))}</text>')


def gradient(key, stops, vertical=False, slope=.35):
    vector = 'x2="0" y2="1"' if vertical else f'x2="1" y2="{slope}"'
    parts = "".join(f'<stop offset="{pos}" stop-color="{color}" stop-opacity="{alpha}"/>'
                    for pos, color, alpha in stops)
    return f'<linearGradient id="{key}" {vector}>{parts}</linearGradient>'


class Theme:
    def __init__(self, mode):
        self.mode = mode
        self.dark = mode == "dark"
        self.bg, self.fg = (INK, SNOW) if self.dark else (SNOW, INK)
        self.accent = ICE if self.dark else "#255d8e"
        self.muted = "#c2d3e4" if self.dark else "#384f66"

    def write(self, key, w, h, title, body, css="", defs=""):
        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<title>{escape(title)}</title>
<defs>
{gradient('shine', [(0,SNOW,.12),(.48,SNOW,.055),(1,SNOW,.09)], True)}
{gradient('rim', [(0,SNOW,.65),(.4,self.fg,.15),(1,ICE,.55)])}
{gradient('ice', [(0,self.accent,1),(1,ICE,.72)])}
<filter id="blur" x="-150%" y="-150%" width="400%" height="400%"><feGaussianBlur stdDeviation="{max(6,h/7):.2f}"/></filter>
<filter id="shadow" x="-20%" y="-30%" width="140%" height="160%"><feDropShadow dx="0" dy="2" stdDeviation="2" flood-color="{INK}" flood-opacity=".14"/></filter>
{defs}
</defs>
<style>text{{font-family:{FONT}}}
{css}
{REDUCE}</style>
{body}
</svg>
"""
        save(key, self.mode, svg)

    def panel(self, w, h, radius=18, glow=True, art=""):
        rect = f'width="{w-8}" height="{h-10}" x="4" y="4" rx="{radius}"'
        orb = (f'<ellipse cx="{w*.94:.1f}" cy="4" rx="{w*.25:.1f}" ry="{h*.46:.1f}" '
               f'fill="{ICE}" opacity="{.19 if self.dark else .4}" filter="url(#blur)"/>') if glow else ""
        return f"""<clipPath id="frame"><rect {rect}/></clipPath>
<rect {rect} fill="{self.bg}" filter="url(#shadow)"/>
<g clip-path="url(#frame)">{orb}{art}
<rect {rect} fill="url(#shine)"/>
<rect {rect} fill="none" stroke="{self.fg}" stroke-opacity=".18" stroke-width="2"/>
</g>
<rect {rect} fill="none" stroke="url(#rim)"/>"""

    def hero(self):
        # A cut-glass V suspended in an inclined orbit above a field of contour lines.
        defs = gradient("facet", [(0,SNOW,1),(.42,ICE,.8),(.7,self.accent,.4),(1,SNOW,.95)])
        defs += gradient("depth", [(0,INK,.96),(.42,self.accent,.94),(.87,INK,.86),(1,ICE,1)])
        defs += gradient("silk", [(0,ICE,0),(.45,self.accent,.48),(.8,SNOW,.96),(1,ICE,.7)])
        defs += f"""<linearGradient id="sweep" gradientUnits="userSpaceOnUse" x1="-400" x2="-184.5" y2="86.2">
<stop stop-color="{SNOW}" stop-opacity="0"/><stop offset=".5" stop-color="{SNOW}" stop-opacity=".21"/>
<stop offset="1" stop-color="{SNOW}" stop-opacity="0"/></linearGradient>"""
        art = f"""<g fill="{ICE}" filter="url(#blur)">
<ellipse class="drift" cx="990" cy="116" rx="195" ry="140" opacity="{.42 if self.dark else .8}"/>
<ellipse class="return" cx="550" cy="310" rx="174" ry="75" opacity=".28"/>
<ellipse cx="70" cy="0" rx="166" ry="60" opacity=".14"/></g>"""
        sky, sky_css = animation.sky(self.accent, self.fg)
        art += sky
        art += '<path class="sweep" fill="url(#sweep)" d="M-400 0h250l-120 300h-250Z"/>'
        body = self.panel(1200, 300, 24, False, art)
        body += f'<path stroke="{self.accent}" stroke-width="4" d="M72 65h42"/>'
        body += label(131, 74, "@"+USER["login"], 28, self.accent, 600, 'letter-spacing="1"')
        body += label(68, 175, NAME, min(102, 980//len(NAME)), self.fg, 700, 'letter-spacing="-4"')
        body += label(72, 241, "Web & desktop developer", 41, self.muted)
        css = """
.drift{animation:drift 8s ease-in-out infinite}.return{animation:drift 8s ease-in-out -4s infinite}
.sweep{animation:sweep 6s ease-in-out infinite}
@keyframes drift{50%{transform:translate(-75px,30px)}}
@keyframes sweep{0%,40%{transform:translateX(0)}100%{transform:translateX(1800px)}}"""
        self.write("hero", 1200, 300, NAME + " · Web & desktop developer", body, css + sky_css, defs)

    def tagline(self):
        lines = ["Student engineer", "Frontend developer", "I build web apps and tools"]
        body, css = animation.typewriter(lines, self.fg, self.accent)
        self.write("tagline", 324, 44, " · ".join(lines), body, css)

    def stats(self, index, items):
        css = """
.float{animation:float 7s ease-in-out var(--phase) infinite}
.reel{animation:roll 1.4s cubic-bezier(.22,.75,.25,1) var(--delay) backwards}
@keyframes float{50%{transform:translateY(-3px)}}
@keyframes roll{from{transform:translateY(var(--distance));opacity:.3}
  75%{transform:translateY(-2px);opacity:1}to{transform:none}}"""
        fade = gradient("fade", [(0, SNOW, 0), (.2, SNOW, 1), (.8, SNOW, 1), (1, SNOW, 0)], True)
        body = ('<mask id="number" maskUnits="userSpaceOnUse" x="57" y="19" width="121" height="44">'
                '<rect x="57" y="19" width="121" height="44" fill="url(#fade)"/></mask>')
        for j, (key, title, n) in enumerate(items):
            glass = self.panel(186, 114).replace("frame", f"frame{j}")
            offset = 2*(index-1) + j
            steps = min(6, n)
            body += (f'<g transform="translate({j*190} 4)"><g class="float" '
                     f'style="--phase:-{offset*1.75}s;--delay:{offset*.1:.1f}s;'
                     f'--distance:{steps*44}px">{glass}')
            body += icon(key, 24, 27, 25, self.accent)
            body += '<g mask="url(#number)"><g class="reel">'
            body += label(62, 54, f"{n:,}", 33, self.fg, 650)
            body += '<g aria-hidden="true">'
            for step in range(1, steps+1):
                value = round(n * (steps-step) / steps)
                body += label(62, 54-44*step, f"{value:,}", 33, self.fg, 650)
            body += "</g></g></g>" + label(24, 85, title, 15, self.muted) + "</g></g>"
        self.write(f"stats-{index}", 376, 120, stats_alt(items), body, css, fade)

    def gleam(self):
        return gradient("gleam", [(0, SNOW, 0), (.5, SNOW, .29 if self.dark else .82),
                                  (1, SNOW, 0)], slope=0)

    def stack(self, index, tools):
        body = ""
        for j, tool in enumerate(tools):
            shine = animation.reflection(3*(index-1)+j)
            glass = self.panel(124, 54, 21, art=shine).replace("frame", f"frame{j}")
            x = round(62 - (27 + len(tool)*7.1)/2)
            body += f'<g transform="translate({126*j} 0)">{glass}'
            body += icon(tool, x, 15, 21, self.fg)
            body += label(x+28, 31, tool, 14, self.fg, 600) + "</g>"
        self.write(f"stack-{index}", 376, 54, ", ".join(tools), body, animation.GLIDE, self.gleam())

    def project(self, index, repo, title, summary, symbol):
        body = self.panel(376, 190)
        rim = 'rect x="4" y="4" width="368" height="180" rx="18"'
        body += animation.light_trail(rim, self.accent, 9, -(index-1)*1.8, .8)
        body += f'<rect x="24" y="23" width="38" height="38" rx="12" fill="{ICE}" fill-opacity=".18"/>'
        badge, css = animation.badge(symbol, self.accent, ICONS[symbol])
        body += badge + icon("arrow", 328, 31, 20, self.muted)
        body += label(74, 49, title, min(19, 453//len(title)), self.fg, 650, 'letter-spacing="-.45"')
        for j, line in enumerate(textwrap.wrap(summary, 43)):
            body += label(25, 87+j*20, line, 15, self.muted)
        body += f'<path d="M25 138H351" stroke="{self.fg}" opacity=".11"/>'
        if repo["language"]:
            body += f'<circle cx="31" cy="161" r="5" fill="{self.accent}"/>'
            body += label(44, 166, repo["language"], 14, self.fg, 600)
        stars = str(repo["stargazers_count"])
        body += icon("star", 323-9*len(stars), 152, 17, self.accent)
        body += label(349, 166, stars, 14, self.fg, 600, 'text-anchor="end"')
        self.write(f"work-{index}", 376, 190, title, body, css + animation.TRACE)

    def bars(self, index, langs):
        body = self.panel(376, 180)
        for j, lang in enumerate(langs):
            y = 36 + j*48
            body += label(24, y, lang["name"], 15, self.fg, 600)
            body += label(350, y, percent(lang), 14, self.muted, 500, 'text-anchor="end"')
            body += f'<rect x="25" y="{y+12}" width="325" height="6" rx="3" fill="{self.fg}" opacity=".12"/>'
            width = 325 * lang["percent"] / 100
            bar = f'<rect rx="3" height="6" width="{width:.4f}"'
            body += (f'<g transform="translate(25 {y+12})"><g class="fill" style="animation-delay:{j*.15}s">'
                     f'{bar} fill="url(#ice)" stroke="{self.accent}" stroke-width="{1 if width < 2 else 0}"/>')
            if width >= 6:
                body += (f'<clipPath id="bar{j}">{bar}/></clipPath><g clip-path="url(#bar{j})">'
                         f'<rect x="-55" width="55" height="6" fill="url(#gleam)" '
                         f'style="animation:skim 6s ease-in-out {1.65+j*.5}s infinite"/></g>')
            body += '</g></g>'
        css = """.fill{animation:grow 1.3s ease-out backwards}
@keyframes grow{from{transform:scaleX(0)}}
@keyframes skim{0%{transform:none}42%,100%{transform:translateX(390px)}}"""
        self.write(f"languages-{index}", 376, 180, langs_alt(langs), body, css, self.gleam())

    def contact(self, title):
        body = self.panel(156, 58, 24, art=animation.reflection(0))
        body += icon(title, 24, 17, 22, self.fg) + label(56, 34, title, 16, self.fg, 600)
        body += '<g class="arrow">' + icon("arrow", 121, 21, 14, self.accent) + "</g>"
        css = animation.GLIDE + """.arrow{animation:point 8s ease-in-out infinite}
@keyframes point{0%,12%,30%{transform:none}20%{transform:translate(3px,-3px)}}"""
        self.write("contact-"+title.lower(), 156, 58, title, body, css, self.gleam())


def save(key, mode, svg):
    ElementTree.fromstring(svg)
    if len(svg.encode()) >= 100_000 or re.search(r'<script|href=|@import|url\((?!#)', svg):
        raise ValueError(f"Unexpected SVG size or external resource in {key}")
    name = f"{key}-{mode}.svg"
    (ASSETS / name).write_text(svg, encoding="utf-8", newline="\n")

    # An SVG loaded as an image may not inherit the page's motion preference.
    # Keep base shapes and typography but omit keyframes from the still image.
    still = animation.still_image(svg, REDUCE)
    ElementTree.fromstring(still)
    (ASSETS / "still" / name).write_text(still, encoding="utf-8", newline="\n")


def snake(mode):
    svg = (ASSETS / f"snake-{mode}.svg").read_text(encoding="utf-8")
    svg = re.sub(r"\d+ms linear infinite|linear \d+ms infinite", "linear 10000ms infinite", svg)
    if REDUCE not in svg:
        svg = svg.replace("</style>", REDUCE + "@media (prefers-reduced-motion: reduce){.s,.u{display:none}}</style>")
    save("snake", mode, svg)


def stats_alt(items):
    return ", ".join(f"{n} {name.lower()}" for _, name, n in items)


def percent(lang):
    return f"{lang['percent']:.2f}%"


def langs_alt(langs):
    return ", ".join(f"{lang['name']} {percent(lang)}" for lang in langs)


def picture(key, alt, width=376, href=None):
    base = "./assets/" + key
    tag = f"""<picture>
    <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="./assets/still/{key}-dark.svg">
    <source media="(prefers-reduced-motion: reduce)" srcset="./assets/still/{key}-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="{base}-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="{base}-light.svg">
    <img src="{base}-light.svg" width="{width}" alt="{escape(alt)}">
  </picture>"""
    return f'<a href="{escape(href)}">{tag}</a>' if href else tag


def featured():
    pins = DATA["pinned"]
    repos = [r for r in DATA["repositories"] if r["name"] != USER["login"]]

    def score(r):
        full = USER["login"] + "/" + r["name"]
        return (len(pins)-pins.index(full) if full in pins else 0, r["name"] in COPY,
                bool(COPY.get(r["name"], {}).get("summary") or r["description"]),
                r["stargazers_count"], r["pushed_at"])

    for r in sorted(repos, key=score, reverse=True)[:6]:
        custom = COPY.get(r["name"], {})
        title = custom.get("title", r["name"].replace("-", " "))
        summary = custom.get("summary", r["description"] or "")
        yield (r, textwrap.shorten(title, 28, placeholder="…") if len(title)>28 else title,
               textwrap.shorten(summary, 103, placeholder="…"), custom.get("icon", "repo"))


def main():
    (ASSETS / "still").mkdir(exist_ok=True)
    stats = [("star", "Stars", DATA["stars"]), ("repo", "Public repos", USER["public_repos"]),
             ("people", "Followers", USER["followers"]),
             ("pulse", "Contributions · 1 yr", DATA["contributionCalendar"]["totalContributions"])]
    found = {k for repo in DATA["repositories"] for k in repo["languages"]}
    tools = [k for k in ["Rust", "Dart", "JavaScript", "HTML", "CSS", "C", "Python", "Shell"] if k in found][:6]
    projects = list(featured())
    contacts = {"GitHub": USER["html_url"]}
    for account in USER["social_accounts"]:
        if re.fullmatch(r"https://(?:www\.)?linkedin\.com/in/[\w%.-]+/?", account["url"]):
            contacts["LinkedIn"] = account["url"]
    if USER["email"]:
        contacts["Email"] = "mailto:" + USER["email"]

    def groups(items, size):
        return enumerate((items[i:i+size] for i in range(0, len(items), size)), 1)

    for mode in ("dark", "light"):
        t = Theme(mode)
        t.hero()
        t.tagline()
        for i, pair in groups(stats, 2):
            t.stats(i, pair)
        for i, row in groups(tools, 3):
            t.stack(i, row)
        for i, args in enumerate(projects, 1):
            t.project(i, *args)
        for i, row in groups(DATA["languages"], 3):
            t.bars(i, row)
        for title in contacts:
            t.contact(title)
        snake(mode)

    def center(*items):
        return '<p align="center">' + "\n  ".join(["", *items]) + "\n</p>"

    def heading(title):
        return f'<h3 align="center">{title}</h3>'

    about = escape(USER["bio"]) if USER["bio"] else (
        "I’m Visagan, a student engineer building web, mobile and desktop apps.<br>\n  "
        "I’m rebuilding Prism Launcher in Rust for Windows, macOS and Linux.")
    cards = [picture(f"work-{i}", f"{title} — {summary} {r['language'] or ''} · "
                     f"{r['stargazers_count']} {'star' if r['stargazers_count'] == 1 else 'stars'}",
                     href=r["html_url"])
             for i, (r, title, summary, _) in enumerate(projects, 1)]
    sections = [
        center(picture("hero", NAME + " — Web & desktop developer", 756)),
        heading("About"), center(about),
        center('<a href="https://github.com/rustyardorg/rustyard/pulls?q=is%3Apr+is%3Amerged+author%3AVisagan2007"><img src="https://rustyard.store/crew/deckhand.svg" alt="Rustyard crew: Deckhand"></a>'),
        center(picture("tagline", "Student engineer · Frontend developer · I build web apps and tools", 324)),
        center(*(picture(f"stats-{i}", stats_alt(p)) for i, p in groups(stats, 2))),
        heading("Tech stack"),
        center(*(picture(f"stack-{i}", ", ".join(p)) for i, p in groups(tools, 3))),
        heading("Featured projects"), *(center(*pair) for _, pair in groups(cards, 2)),
        heading("Languages by code size"),
        center(*(picture(f"languages-{i}", langs_alt(p)) for i, p in groups(DATA["languages"], 3))),
        heading("A year of contributions"),
        center(picture("snake", "A snake traces my GitHub contributions over the last year", 756)),
        heading("Contact"),
        center(*(picture("contact-"+k.lower(), k, 156, url) for k, url in contacts.items())),
        center(f'<sub>{escape(NAME)} · On GitHub since {USER["created_year"]}</sub>'),
    ]
    (ROOT / "README.md").write_text("\n\n".join(sections)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
