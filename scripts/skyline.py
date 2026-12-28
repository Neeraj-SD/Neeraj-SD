"""Draws the profile header: a year of GitHub contributions as a Bengaluru skyline.

Each tower is a week and each lit window is one contribution. Writes a night
version for dark mode and a day version for light mode. Standard library only.

    GH_TOKEN=... python scripts/skyline.py <login>
"""
import json
import math
import os
import random
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GLYPHS = json.loads((ROOT / "scripts/glyphs.json").read_text(encoding="utf-8"))
W, H, GROUND = 880, 450, 366
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

NIGHT = dict(
    sky=("#06202b", "#17555f", "#ff9d66"), stars=True, disc="#fff3d6", mark="#0b2a35",
    cloud="#ffb98c", cloud_opacity=.22, far="#2f6468", mid="#1c464e",
    tower=("#0d2b35", "#113540", "#0a242d"), shade="#04141a", rim="#3d7a80", tank="#0a1f27",
    dark="#1b4450", lit="#ffd873", lit2="#ffeebd", ground="#07181e", deck="#35545a",
    pillar="#1d3a41", sign="#ffe9c9", train="#ffd873", trunk="#04141a", ink="#ffffff", caption="#ffd873",
    pink=("#e85d92", "#a9376a", "#ff9fc0"), green=("#1d5a4a", "#0f3b32", "#2f7a63"))
DAY = dict(
    sky=("#8fd6f2", "#d3f0f7", "#fff1cf"), stars=False, disc="#ffffff", mark="#0f3a4a",
    cloud="#ffffff", cloud_opacity=.85, far="#bfe0e2", mid="#9ccdd2",
    tower=("#fff7ea", "#ffe3cd", "#f7cdb4"), shade="#c98f78", rim="#ffffff", tank="#3d5a66",
    dark="#f0d5c2", lit="#0c7fa3", lit2="#ff7a45", ground="#cfe6d2", deck="#8fa5ab",
    pillar="#6d858c", sign="#123540", train="#3b5561", trunk="#6b4a3a", ink="#0d2f3d", caption="#0b5f7c",
    pink=("#ff86ae", "#dd5a8a", "#ffc0d5"), green=("#4fa77c", "#35835f", "#83cba4"))

CSS = """
.w{animation:on .7s backwards}@keyframes on{0%{opacity:0}40%{opacity:.9}55%{opacity:.25}100%{opacity:1}}
.tw{animation:tw 5s infinite}@keyframes tw{0%,60%,100%{opacity:1}68%,86%{opacity:.12}}
.tr{animation:tr 15s linear infinite}@keyframes tr{from{transform:translateX(-240px)}to{transform:translateX(960px)}}
.pl{animation:pl 48s linear infinite}@keyframes pl{from{transform:translate(-40px,-38px)}to{transform:translate(940px,-46px)}}
.cl{animation:cl 70s linear infinite alternate}@keyframes cl{to{transform:translateX(90px)}}
.bk{animation:bk 1.6s steps(2) infinite}@keyframes bk{to{opacity:0}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
""".replace("\n", "")

# The N monogram on a 100-unit disc.
RIBBON = "M15 23.5C28 19.5 38 21 45 32L62 60C68 70 74 77.5 85 77C72 81 62 79.5 55 68.5L38 41C32 31 26 23 15 23.5Z"
STEMS = "M31.7 34.5L38 44.5V70H31.7ZM62 30.5H68.7V68L62 57.5Z"


def fetch_weeks(login, token):
    """Returns [(first day, contributions that week)] for the past year."""
    query = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
        weeks{firstDay contributionDays{contributionCount}}}}}}"""
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-skyline"})
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get("errors"):
        sys.exit(f"GitHub API error: {reply['errors']}")
    calendar = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [(date.fromisoformat(week["firstDay"]), sum(d["contributionCount"] for d in week["contributionDays"]))
            for week in calendar["weeks"]]


def f(value):
    return f"{value:.1f}".removesuffix(".0")


def text(words, x, y, size, fill, font="bold", anchor="start", tracking=0.0):
    """Text as outlines, because GitHub does not load web fonts inside an SVG."""
    glyphs, scale = GLYPHS[font], size / 1000
    if anchor == "middle":
        x -= sum(glyphs[c][0] * scale + tracking * size for c in words) / 2
    path = ""
    for char in words:
        advance, outline = glyphs[char]
        path += re.sub(r"(-?\d+) (-?\d+)", lambda m: f"{f(x + int(m[1]) * scale)} {f(y + int(m[2]) * scale)}", outline)
        x += advance * scale + tracking * size
    return f'<path fill="{fill}" d="{path}"/>'


def sky(c, rng):
    out = [f'<rect width="{W}" height="{H}" fill="url(#sky)"/>']
    if c["stars"]:
        for _ in range(70):
            out.append(f'<circle cx="{f(rng.uniform(0, W))}" cy="{f(rng.uniform(0, 190))}" '
                       f'r="{rng.choice([.6, .8, 1.2])}" fill="#fff" opacity="{rng.choice([.35, .6, .9])}"/>')
    for x, y, w in [(430, 72, 150), (664, 150, 190), (470, 222, 170), (720, 58, 130)]:
        out.append(f'<path class="cl" d="M{x} {y}h{w}a7 7 0 0 0 0-14h-{w * .28:.0f}a12 12 0 0 0-{w * .3:.0f}-6'
                   f'a9 9 0 0 0-{w * .2:.0f} 6h-{w * .22:.0f}a7 7 0 0 0 0 14z" fill="{c["cloud"]}" opacity="{c["cloud_opacity"]}"/>')
    out.append(f'<circle cx="596" cy="104" r="74" fill="{c["disc"]}" opacity=".16"/><circle cx="596" cy="104" r="56" fill="{c["disc"]}"/>'
               f'<g transform="translate(546 54)" fill="{c["mark"]}"><path d="{RIBBON}"/><path d="{STEMS}"/></g>')
    out.append(f'<g class="pl"><path d="M0 60l16-3 6-6h3l-2 6 7 0a2 2 0 0 1 0 4l-7 1-6 6h-3l2-6z" fill="{c["far"]}"/>'
               '<circle class="bk" cx="30" cy="60" r="1.8" fill="#ff5a4f"/></g>')
    for colour, low, high, step in [(c["far"], 40, 120, 30), (c["mid"], 26, 86, 22)]:
        x, path = -6, f"M-6 {GROUND + 10}"
        while x < W:
            w, h = rng.randint(step - 10, step + 12), rng.randint(low, high) * (.62 + .5 * x / W)
            path += f"V{f(GROUND - h)}H{f(x + w)}"
            x += w
        out.append(f'<path d="{path}V{GROUND + 10}Z" fill="{colour}"/>')
    return out


def tower(c, x, width, start, count, delay, pitch):
    """One week. Seeded by its date, so a tower keeps its shape as the year moves on."""
    rng = random.Random(start.toordinal())
    rows = math.ceil(count * 1.22 / 3) + (2 if count else 1)
    h, wall = rows * pitch + 13, rng.choice(c["tower"])
    y, gap = GROUND - h, width / 4.06
    out = [f'<rect x="{f(x)}" y="{f(y)}" width="{f(width)}" height="{f(h + 8)}" fill="{wall}"/>'
           f'<rect x="{f(x + width - 2.4)}" y="{f(y)}" width="2.4" height="{f(h + 8)}" fill="{c["shade"]}" opacity=".45"/>'
           f'<rect x="{f(x)}" y="{f(y)}" width="1" height="{f(h)}" fill="{c["rim"]}" opacity=".7"/>']
    roof = rng.randrange(5)
    if count > 18 and roof == 0:
        out.append(f'<path d="M{f(x + 6)} {f(y)}v-16h1.4v16z" fill="{wall}"/>'
                   f'<circle class="bk" cx="{f(x + 6.7)}" cy="{f(y - 17)}" r="1.6" fill="#ff5a4f"/>')
    elif count > 18:
        out.append(f'<path d="M{f(x + 3)} {f(y)}v-6h6v6z" fill="{c["tank"] if roof < 3 else wall}"/>')
    cells = [(row, col) for row in range(rows) for col in range(3)]
    lit = sorted(rng.sample(cells, min(count, len(cells))))
    flicker = [cell for cell in lit if rng.random() < .16]

    def windows(which):
        return "".join(f"M{f(x + 1.7 + col * gap)} {f(y + 4 + row * pitch)}h2.2v{f(pitch * .61)}h-2.2z" for row, col in which)
    out.append(f'<path d="{windows([k for k in cells if k not in lit])}" fill="{c["dark"]}"/>')
    if lit:
        out.append(f'<g class="w" style="animation-delay:{delay:.2f}s"><path d="{windows([k for k in lit if k not in flicker])}" fill="{c["lit"]}"/>'
                   f'<path class="tw" style="animation-delay:{rng.uniform(3, 9):.1f}s" d="{windows(flicker)}" fill="{c["lit2"]}"/></g>')
    return out


def street(c, weeks, left, step, rng):
    deck, out = GROUND + 8, [f'<rect y="{GROUND + 8}" width="{W}" height="{H}" fill="{c["ground"]}"/>']
    cars = "".join(
        f'<g transform="translate({i * 52} 0)"><path d="{"M0 0H50V17H0Z" if i else "M6 0H50V17H0V7Q0 0 6 0Z"}" fill="#eef1f4"/>'
        f'<path d="M0 11.5H50V15H0Z" fill="#7d2a90"/><path d="M5 3h9v6H5zM17 3h9v6h-9zM29 3h9v6h-9zM41 3h6v6h-6z" fill="{c["train"]}"/></g>'
        for i in range(4))
    out.append(f'<g class="tr"><g transform="translate(0 {deck - 17})">{cars}</g></g><rect y="{deck}" width="{W}" height="9" fill="{c["deck"]}"/>'
               f'<rect y="{deck + 9}" width="{W}" height="4" fill="{c["pillar"]}"/>')
    # A pillar where each month starts, and the month's name between pillars.
    # A week belongs to the month its Sunday falls in.
    starts = [i for i, (day, _) in enumerate(weeks) if i == 0 or day.month != weeks[i - 1][0].month]
    for i, end in zip(starts, starts[1:] + [len(weeks)]):
        if i:
            out.append(f'<path d="M{f(left + i * step - 6)} {deck + 13}h10l-2 8v{H - deck - 21}h-6v-{H - deck - 21}z" fill="{c["pillar"]}"/>')
        if end - i >= 3:
            out.append(text(MONTHS[weeks[i][0].month - 1], left + (i + end) / 2 * step, deck + 32, 13.5, c["sign"], "medium", "middle"))
    for x in [28, 112, 176, 268, 330, 424, 506, 560, 652, 742, 800, 866]:
        r, y = rng.uniform(13, 20), H - 6 - rng.uniform(0, 8)
        leaf, under, light = c["pink"] if rng.random() < .62 else c["green"]
        out.append(f'<path d="M{f(x - 1.5)} {H}v-{f(r)}h3v{f(r)}z" fill="{c["trunk"]}"/>'
                   f'<g fill="{under}"><circle cx="{f(x - r * .7)}" cy="{f(y)}" r="{f(r * .68)}"/><circle cx="{f(x + r * .75)}" cy="{f(y)}" r="{f(r * .7)}"/></g>'
                   f'<g fill="{leaf}"><circle cx="{f(x - r * .55)}" cy="{f(y - r * .35)}" r="{f(r * .62)}"/><circle cx="{f(x + r * .4)}" cy="{f(y - r * .4)}" r="{f(r * .7)}"/></g>'
                   f'<circle cx="{f(x - r * .2)}" cy="{f(y - r * .75)}" r="{f(r * .42)}" fill="{light}"/>')
    return out


def draw(weeks, c):
    total, busiest = sum(n for _, n in weeks), max(n for _, n in weeks)
    rng, left = random.Random(7), 10
    step = (W - 2 * left) / len(weeks)
    pitch = min(5.75, 190 / (math.ceil(busiest * 1.22 / 3) + 2))  # keeps a huge week below the sky text
    parts = sky(c, rng)
    for i, (start, count) in enumerate(weeks):
        parts += tower(c, left + i * step, step * .85, start, count, .3 + i * .055, pitch)
    parts += street(c, weeks, left, step, rng)
    parts += [text("Neeraj S D", 34, 92, 66, c["ink"], tracking=-.03),
              text("Cofounder at Hireprise. Backend, distributed", 37, 126, 18.5, c["ink"], "medium"),
              text("systems and AI agents, from Bengaluru.", 37, 150, 18.5, c["ink"], "medium"),
              text(f"{total:,} windows, one for each contribution in the past year", 37, 186, 15, c["caption"], "medium")]
    top, middle, horizon = c["sky"]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
            f'<title>Bengaluru skyline with {total:,} lit windows, one for each contribution in the past year</title><style>{CSS}</style>'
            f'<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{top}"/><stop offset=".55" stop-color="{middle}"/>'
            f'<stop offset=".84" stop-color="{horizon}"/></linearGradient><clipPath id="frame"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>'
            f'<g clip-path="url(#frame)">{"".join(parts)}</g></svg>\n')


if __name__ == "__main__":
    weeks = fetch_weeks(sys.argv[1], os.environ["GH_TOKEN"])
    print(f"{sum(n for _, n in weeks)} contributions over {len(weeks)} weeks")
    for name, colours in [("dark", NIGHT), ("light", DAY)]:
        (ROOT / f"assets/skyline-{name}.svg").write_text(draw(weeks, colours), encoding="utf-8", newline="\n")
