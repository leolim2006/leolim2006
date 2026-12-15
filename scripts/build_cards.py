"""Builds the animated cards for the profile README.

Writes assets/hero.svg, assets/space.svg, assets/signal.svg, assets/github.svg.
GitHub Actions runs this every day, so the stats and profile picture stay current.

Local test without internet:
    python scripts/build_cards.py leolim2006 --offline path/to/avatar.png
"""
import hashlib, io, json, math, os, random, sys, urllib.request
from datetime import date, timedelta
from PIL import Image

USER = sys.argv[1] if len(sys.argv) > 1 else "leolim2006"
OFFLINE = "--offline" in sys.argv
OUT = "assets"
os.makedirs(OUT, exist_ok=True)
MONO = "font-family=\"'Courier New',Consolas,monospace\""
SANS = "font-family=\"'Segoe UI',Helvetica,Arial,sans-serif\""


# ---------- data ----------
def fetch_data():
    query = """query($login:String!){user(login:$login){
      name avatarUrl followers{totalCount}
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){totalCount
        nodes{name description url stargazerCount forkCount isFork isArchived
          primaryLanguage{name color}
          languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}
      pinnedItems(first:4,types:REPOSITORY){nodes{... on Repository{name description url stargazerCount forkCount
          primaryLanguage{name color}}}}
      contributionsCollection{contributionCalendar{totalContributions
        weeks{contributionDays{contributionCount date weekday}}}}}}"""
    body = json.dumps({"query": query, "variables": {"login": USER}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
        "User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        u = json.load(r)["data"]["user"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    with urllib.request.urlopen(urllib.request.Request(
            u["avatarUrl"] + "&s=200", headers={"User-Agent": "profile-cards"}), timeout=30) as r:
        avatar = Image.open(io.BytesIO(r.read())).convert("RGB")
    repos = u["repositories"]["nodes"]
    langs = {}
    for r in repos:
        if r["isFork"] or r["name"] == USER:
            continue
        for e in r["languages"]["edges"]:
            n = e["node"]["name"]
            langs.setdefault(n, [0, e["node"]["color"] or "#8b949e"])[0] += e["size"]
    pinned = u["pinnedItems"]["nodes"] or [r for r in repos if not r["isFork"] and r["name"] != USER][:4]
    return {
        "langs": langs,
        "pinned": pinned[:4],
        "days": [d for w in cal["weeks"] for d in w["contributionDays"]],
        "repos": u["repositories"]["totalCount"],
        "stars": sum(n["stargazerCount"] for n in u["repositories"]["nodes"]),
        "followers": u["followers"]["totalCount"],
        "contributions": cal["totalContributions"],
        "weeks": [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]],
        "avatar": avatar,
    }


def fake_data():
    random.seed(1)
    weeks = [[random.choice([0] * 8 + [1, 2, 4, 9]) for _ in range(7)] for _ in range(53)]
    path = sys.argv[sys.argv.index("--offline") + 1]
    start = date.today() - timedelta(days=52 * 7 + date.today().isoweekday() % 7)
    days = [{"date": str(start + timedelta(days=i * 7 + j)), "weekday": j, "contributionCount": weeks[i][j]}
            for i in range(53) for j in range(7) if start + timedelta(days=i * 7 + j) <= date.today()]
    return {"langs": {"Python": [52000, "#3572A5"], "C#": [41000, "#178600"], "HTML": [12000, "#e34c26"],
                      "PHP": [9000, "#4F5D95"], "JavaScript": [6000, "#f1e05a"], "CSS": [3000, "#563d7c"]},
            "pinned": [{"name": "web-and-mobile-app-system-", "description": "assignment for dftgroup5y2s1 & a long text to see wrapping works fine", "url": "#",
                        "stargazerCount": 1, "forkCount": 0, "primaryLanguage": {"name": "C#", "color": "#178600"}},
                       {"name": "python-asign", "description": None, "url": "#", "stargazerCount": 1, "forkCount": 0,
                        "primaryLanguage": {"name": "Python", "color": "#3572A5"}}],
            "days": days,
            "repos": 1, "stars": 0, "followers": 0, "contributions": sum(map(sum, weeks)),
            "weeks": weeks, "avatar": Image.open(path).convert("RGB")}


D = fake_data() if OFFLINE else fetch_data()
D["avatar"].save(f"{OUT}/avatar.png")   # used by the 3D hologram page


def stars_bg(n, x0, x1, y0, y1, seed):
    rnd = random.Random(seed)
    return "".join(
        f'<circle class="tw" style="animation-delay:{rnd.uniform(0, 4):.1f}s" cx="{rnd.uniform(x0, x1):.0f}" '
        f'cy="{rnd.uniform(y0, y1):.0f}" r="{rnd.choice([.7, 1, 1.3])}" fill="#fff"/>' for _ in range(n))


TWINKLE = "@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}.tw{animation:tw 3s ease-in-out infinite}"


# ---------- 1. hero card with hologram avatar ----------
def hero():
    W, H = 900, 520
    cx, cy, R = 690, 205, 140
    N = 46
    step = 2 * R / N
    img = D["avatar"].resize((N, N), Image.LANCZOS)
    bands = {}
    for j in range(N):
        for i in range(N):
            x, y = cx - R + (i + .5) * step, cy - R + (j + .5) * step
            if (x - cx) ** 2 + (y - cy) ** 2 > (R - 3) ** 2:
                continue
            r, g, b = img.getpixel((i, j))
            lum = (.299 * r + .587 * g + .114 * b) / 255
            if lum < .12:
                continue
            # pull colours toward a cool hologram tint
            r, g, b = int(r * .7 + 140 * .3), int(g * .7 + 210 * .3), int(b * .7 + 255 * .3)
            size = "a" if lum > .66 else "b" if lum > .33 else "c"
            bands.setdefault(j // 4, []).append(
                f'<use href="#{size}" x="{x:.1f}" y="{y:.1f}" stroke="#{r:02x}{g:02x}{b:02x}"/>')
    holo = "".join(
        f'<g class="fl" style="animation-delay:{k * .37 % 3:.2f}s">{"".join(v)}</g>' for k, v in sorted(bands.items()))

    stats = [("REPOSITORIES", D["repos"]), ("STARS", D["stars"]),
             ("CONTRIBUTIONS", D["contributions"]), ("FOLLOWERS", D["followers"])]
    stat_svg = ""
    for k, (label, val) in enumerate(stats):
        x = 36 + k * 211
        stat_svg += (f'<g class="up" style="animation-delay:{.3 + k * .15:.2f}s">'
                     f'<text x="{x}" y="440" fill="#7d8590" font-size="10" letter-spacing="2">{label}</text>'
                     f'<text x="{x}" y="478" fill="#e6edf3" font-size="26" font-weight="bold">{val}</text>'
                     f'<circle class="pu" cx="{x + 170}" cy="436" r="3" fill="#38bdf8"/></g>')

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {MONO}>
<style>
{TWINKLE}
.fl{{animation:fl 3s steps(1) infinite}}
@keyframes fl{{0%,100%{{opacity:1}}12%{{opacity:.55}}14%{{opacity:1}}60%{{opacity:.8}}62%{{opacity:1}}}}
.g1{{animation:g1 4s steps(1) infinite}}.g2{{animation:g2 4s steps(1) infinite}}
@keyframes g1{{0%,100%{{transform:translate(0,0);opacity:0}}70%{{transform:translate(-5px,0);opacity:.6}}72%{{transform:translate(3px,1px);opacity:.5}}74%{{opacity:0}}}}
@keyframes g2{{0%,100%{{transform:translate(0,0);opacity:0}}70%{{transform:translate(5px,0);opacity:.6}}73%{{transform:translate(-3px,-1px);opacity:.5}}75%{{opacity:0}}}}
.scan{{animation:scan 5s linear infinite}}
@keyframes scan{{from{{transform:translateY(-{R}px)}}to{{transform:translateY({R}px)}}}}
.lines{{animation:lines 1.2s linear infinite}}
@keyframes lines{{to{{transform:translateY(4px)}}}}
.r1{{transform-origin:{cx}px {cy}px;animation:rot 26s linear infinite}}
.r2{{transform-origin:{cx}px {cy}px;animation:rot 44s linear infinite reverse}}
@keyframes rot{{to{{transform:rotate(360deg)}}}}
.coin{{transform-origin:{cx}px {cy}px;animation:coin 10s ease-in-out infinite}}
@keyframes coin{{0%,55%{{transform:translateY(0) scaleX(1)}}60%{{transform:translateY(-22px) scaleX(0)}}65%{{transform:translateY(-10px) scaleX(1)}}68%,85%{{transform:translateY(0) scaleX(1)}}90%{{transform:translateY(-22px) scaleX(0)}}95%,100%{{transform:translateY(0) scaleX(1)}}}}
.front{{animation:fr 10s steps(1) infinite}}@keyframes fr{{0%{{opacity:1}}60%{{opacity:0}}90%{{opacity:1}}}}
.back{{opacity:0;animation:bk 10s steps(1) infinite}}@keyframes bk{{0%{{opacity:0}}60%{{opacity:1}}90%{{opacity:0}}}}
.ping{{transform-origin:{cx}px {cy}px;animation:ping 4s ease-out infinite}}
@keyframes ping{{from{{transform:scale(.6);opacity:.6}}to{{transform:scale(1.35);opacity:0}}}}
.cur{{animation:bl 1s steps(1) infinite}}@keyframes bl{{50%{{opacity:0}}}}
.up{{opacity:0;animation:up .7s ease-out forwards}}
@keyframes up{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
.pu{{animation:pu 2s ease-in-out infinite}}@keyframes pu{{50%{{opacity:.2}}}}
.name{{animation:nm 6s steps(1) infinite}}
@keyframes nm{{0%,100%{{transform:none}}91%{{transform:translateX(3px)}}92%{{transform:translateX(-2px)}}93%{{transform:none}}}}
</style>
<defs>
<path id="a" d="M-2 0H2M0-2V2" stroke-width="1.3"/>
<path id="b" d="M-1.5 0H1.5M0-1.5V1.5" stroke-width="1.1"/>
<path id="c" d="M-1 0H1M0-1V1" stroke-width=".9"/>
<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#14223a"/></pattern>
<pattern id="dot" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="2.5" cy="2.5" r="1.3" fill="#e6edf3"/></pattern>
<pattern id="sl" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#38bdf8" opacity=".09"/></pattern>
<radialGradient id="glow"><stop offset="0" stop-color="#22d3ee" stop-opacity=".22"/><stop offset="1" stop-color="#22d3ee" stop-opacity="0"/></radialGradient>
<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#67e8f9" stop-opacity="0"/><stop offset=".5" stop-color="#67e8f9" stop-opacity=".35"/><stop offset="1" stop-color="#67e8f9" stop-opacity="0"/></linearGradient>
<filter id="cy"><feColorMatrix values="0 0 0 0 0  0 0 0 0 .9  0 0 0 0 1  0 0 0 1 0"/></filter>
<filter id="mg"><feColorMatrix values="0 0 0 0 1  0 0 0 0 .2  0 0 0 0 .8  0 0 0 1 0"/></filter>
<filter id="bloom"><feGaussianBlur stdDeviation="1.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="gc"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath>
<g id="holo" fill="none">{holo}</g>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="#060b16" stroke="#1e3a5f"/>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22" fill="url(#grid)" opacity=".7"/>
<circle cx="52" cy="40" r="15" fill="#0d1b2e" stroke="#1e3a5f"/>
<text x="52" y="45" fill="#67e8f9" font-size="14" font-weight="bold" text-anchor="middle">LL</text>
<text x="80" y="44" fill="#7d8590" font-size="11" letter-spacing="3">PROFILE / LIVING IDENTITY</text>
<text x="{W - 36}" y="44" fill="#7d8590" font-size="11" text-anchor="end">@{USER}</text>
<g class="up">
<text x="36" y="112" fill="#38bdf8" font-size="12" font-weight="bold" letter-spacing="4">HELLO, WORLD. I'M</text>
<g class="name">
<text x="34" y="190" fill="url(#dot)" stroke="#c9d1d9" stroke-width="1.2" font-size="72" font-weight="bold" letter-spacing="2">L30</text>
<text x="34" y="266" fill="url(#dot)" stroke="#c9d1d9" stroke-width="1.2" font-size="72" font-weight="bold" letter-spacing="2">L1M</text>
</g>
<text x="36" y="320" fill="#e6edf3" font-size="15" font-weight="bold">Building in public<tspan class="cur" fill="#38bdf8">_</tspan></text>
<text x="36" y="344" fill="#8b949e" font-size="12">Malaysia</text>
</g>
<circle cx="{cx}" cy="{cy}" r="{R + 70}" fill="url(#glow)"/>
{stars_bg(45, 470, 880, 60, 380, 3)}
<circle class="ping" cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#22d3ee" stroke-width="1"/>
<g class="coin">
<g class="front">
<circle cx="{cx}" cy="{cy}" r="{R}" fill="#081424" stroke="#164e63" stroke-opacity=".6"/>
<g clip-path="url(#gc)">
  <g filter="url(#bloom)"><use href="#holo"/></g>
  <use class="g1" href="#holo" filter="url(#cy)"/>
  <use class="g2" href="#holo" filter="url(#mg)"/>
  <g class="lines"><rect x="{cx - R}" y="{cy - R - 4}" width="{2 * R}" height="{2 * R + 8}" fill="url(#sl)"/></g>
  <g class="scan"><rect x="{cx - R}" y="{cy - 20}" width="{2 * R}" height="40" fill="url(#beam)"/></g>
</g>
</g>
<g class="back">
<g transform="translate({2 * cx} 0) scale(-1 1)">
<circle cx="{cx}" cy="{cy}" r="{R}" fill="#081424" stroke="#164e63" stroke-opacity=".6"/>
<g clip-path="url(#gc)">
  <g filter="url(#bloom)"><use href="#holo"/></g>
  <use class="g1" href="#holo" filter="url(#cy)"/>
  <use class="g2" href="#holo" filter="url(#mg)"/>
  <g class="lines"><rect x="{cx - R}" y="{cy - R - 4}" width="{2 * R}" height="{2 * R + 8}" fill="url(#sl)"/></g>
  <g class="scan"><rect x="{cx - R}" y="{cy - 20}" width="{2 * R}" height="40" fill="url(#beam)"/></g>
</g>
</g>
</g>
</g>
<circle cx="{cx}" cy="{cy}" r="{R + 16}" fill="none" stroke="#1e3a5f"/>
<g class="r1"><circle cx="{cx}" cy="{cy}" r="{R + 26}" fill="none" stroke="#38bdf8" stroke-width="1.5" stroke-dasharray="90 40 20 300" opacity=".8"/></g>
<g class="r2"><circle cx="{cx}" cy="{cy}" r="{R + 38}" fill="none" stroke="#a78bfa" stroke-width="1" stroke-dasharray="40 220" opacity=".7"/></g>
<line x1="36" y1="408" x2="{W - 36}" y2="408" stroke="#1e3a5f"/>
{stat_svg}
<text x="{W - 36}" y="{H - 16}" fill="#484f58" font-size="10" text-anchor="end">updated daily</text>
</svg>'''
    open(f"{OUT}/hero.svg", "w").write(svg)


# ---------- 2. space shooter over the contribution graph ----------
def space():
    weeks = D["weeks"][-53:]
    W, H = 900, 250
    pitch, cell, x0, y0, ship_y = 16, 12, 26, 24, 200
    colors = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]

    def level(c):
        return 0 if c == 0 else 1 if c < 3 else 2 if c < 6 else 3 if c < 10 else 4

    base = ""
    real = []
    for i, wk in enumerate(weeks):
        for j, c in enumerate(wk):
            base += f'<rect x="{x0 + i * pitch}" y="{y0 + j * pitch}" width="{cell}" height="{cell}" rx="2" fill="{colors[0]}"/>'
            if c:
                real.append((i, j, level(c), False))

    # extra squares that spawn in during the loop, so the ship always has work
    rnd = random.Random(42)
    used = {(i, j) for i, j, _, _ in real}
    spawned = []
    while len(spawned) < 60:
        i, j = rnd.randrange(len(weeks)), rnd.randrange(7)
        if (i, j) not in used:
            used.add((i, j))
            spawned.append((i, j, rnd.choice([1, 2, 2, 3, 4]), True))

    # real squares get shot first, left to right, then the spawned ones in a random order
    real.sort(key=lambda t: (t[0], -t[1]))
    targets = real[:40] + spawned
    n = len(targets)
    dt, start, end_pause, warn = .38, .6, 1.2, 1.4
    T = start + n * dt + end_pause
    css, live, shots = [], "", ""

    frames = ["0%{transform:translateX(0px)}"]
    for k, (i, j, _, _) in enumerate(targets):
        tx = f"transform:translateX({x0 + i * pitch + cell / 2 - 450:.1f}px)"
        a, b = (start + k * dt - .15) / T * 100, (start + k * dt + .06) / T * 100
        frames.append(f"{max(a, .1):.3f}%,{b:.3f}%{{{tx}}}")   # hold still while firing
    frames.append("100%{transform:translateX(0px)}")
    css.append(f"@keyframes ship{{{''.join(frames)}}}.ship{{animation:ship {T:.2f}s linear infinite}}")

    fly = .2
    for k, (i, j, lv, is_new) in enumerate(targets):
        t = start + k * dt
        p0, p1 = t / T * 100, (t + fly) / T * 100
        p2 = min(p1 + .4 / T * 100, 99.9)
        cxp, cyp = x0 + i * pitch + cell / 2, y0 + j * pitch + cell / 2
        dy = ship_y - 14 - cyp
        if is_new:
            ps = max(t - warn - (k % 7) * .45, .05) / T * 100   # staggered spawn, several on screen at once
            cell_kf = (f"0%,{ps:.3f}%{{opacity:0;transform:scale(0)}}{ps + .6 / T * 100:.3f}%{{opacity:1;transform:scale(1.25)}}"
                       f"{ps + 1 / T * 100:.3f}%,{p1:.3f}%{{opacity:1;transform:scale(1);fill:{colors[lv]}}}"
                       f"{p1 + .01:.3f}%{{fill:#fff;opacity:1}}{p2:.3f}%,100%{{opacity:0;transform:scale(0)}}")
        else:
            cell_kf = (f"0%,{p1:.3f}%{{opacity:1;fill:{colors[lv]}}}{p1 + .01:.3f}%{{opacity:1;fill:#fff}}"
                       f"{p2:.3f}%,99.5%{{opacity:0}}100%{{opacity:1}}")
        css.append(f"@keyframes b{k}{{0%,{p0:.3f}%{{transform:translateY(0);opacity:0}}{p0 + .01:.3f}%{{opacity:1}}"
                   f"{p1:.3f}%{{transform:translateY(-{dy:.1f}px);opacity:1}}{p1 + .01:.3f}%,100%{{transform:translateY(-{dy:.1f}px);opacity:0}}}}"
                   f".b{k}{{animation:b{k} {T:.2f}s linear infinite}}"
                   f"@keyframes c{k}{{{cell_kf}}}"
                   f".c{k}{{animation:c{k} {T:.2f}s linear infinite;transform-box:fill-box;transform-origin:center}}"
                   f"@keyframes x{k}{{0%,{p1:.3f}%{{transform:scale(0);opacity:0}}{p1 + .01:.3f}%{{transform:scale(.3);opacity:1}}{p2:.3f}%,100%{{transform:scale(1.6);opacity:0}}}}"
                   f".x{k}{{animation:x{k} {T:.2f}s ease-out infinite;transform-box:fill-box;transform-origin:center}}")
        live += f'<rect class="c{k}" x="{cxp - cell / 2}" y="{cyp - cell / 2}" width="{cell}" height="{cell}" rx="2" fill="{colors[lv]}"/>'
        live += f'<circle class="x{k}" cx="{cxp}" cy="{cyp}" r="9" fill="none" stroke="#fde047" stroke-width="2"/>'
        shots += f'<rect class="b{k}" x="{cxp - 1.5}" y="{ship_y - 22}" width="3" height="9" rx="1.5" fill="#67e8f9"/>'

    # contribution data for the playable game page
    json.dump({"weeks": weeks, "user": USER}, open(f"{OUT}/contrib.json", "w"))

    ship = f'''<g class="ship"><g transform="translate(450 {ship_y})">
<path class="fire" d="M-5 14 L0 26 L5 14Z" fill="#f97316"/>
<path d="M0-18 L10 10 L4 7 L0 14 L-4 7 L-10 10Z" fill="#3b82f6" stroke="#93c5fd" stroke-width="1"/>
<path d="M-10 10 L-16 16 L-6 8Z M10 10 L16 16 L6 8Z" fill="#1d4ed8"/>
<circle cy="-4" r="2.6" fill="#e0f2fe"/></g></g>'''

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {SANS}>
<style>
{TWINKLE}
.fire{{animation:fire .15s steps(2) infinite;transform-box:fill-box;transform-origin:top}}
@keyframes fire{{50%{{transform:scaleY(.6)}}}}
{''.join(css)}
</style>
<rect width="{W}" height="{H}" rx="18" fill="#0d1117"/>
{stars_bg(30, 10, 890, 10, 240, 5)}
{base}{live}{shots}{ship}
<text x="{W - 20}" y="{H - 12}" fill="#484f58" font-size="10" text-anchor="end">click to play</text>
</svg>'''
    open(f"{OUT}/space.svg", "w").write(svg)


# ---------- 3. social tiles (one file each, so each can have its own link) ----------
SOCIALS = [
    # file, platform, handle, brand colour, icon text
    ("social-github", "GitHub", "@leolim2006", "#e6edf3", "GH"),
    ("social-linkedin", "LinkedIn", "Leo Lim", "#0a66c2", "in"),
    ("social-discord", "Discord", "leolim2006", "#5865f2", "DC"),
]


def socials():
    W, H = 300, 110
    for k, (name, platform, handle, col, icon) in enumerate(SOCIALS):
        icon_fill = "#0d1117" if col == "#e6edf3" else "#fff"
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {SANS}>
<style>
.glow{{animation:glow 7s ease-in-out infinite;animation-delay:-{k * 2}s}}
@keyframes glow{{50%{{transform:translate(150px,10px)}}}}
.sh{{animation:sh 3.5s linear infinite;animation-delay:{k * .6:.1f}s}}
@keyframes sh{{from{{transform:translateX(-120px)}}to{{transform:translateX({W + 40}px)}}}}
.ic{{animation:fl 3s ease-in-out infinite;animation-delay:{k * .4:.1f}s}}
@keyframes fl{{50%{{transform:translateY(-3px)}}}}
.ar{{animation:ar 1.6s ease-in-out infinite}}
@keyframes ar{{50%{{transform:translate(3px,-3px);opacity:.5}}}}
.ring{{transform-origin:46px 55px;animation:ring 2.4s ease-out infinite;animation-delay:{k * .5:.1f}s}}
@keyframes ring{{from{{transform:scale(1);opacity:.7}}to{{transform:scale(1.6);opacity:0}}}}
</style>
<defs>
<filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter>
<linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="cc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18"/></clipPath>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="#0a0f1a" stroke="#1e3a8a"/>
<g clip-path="url(#cc)">
<ellipse class="glow" cx="40" cy="55" rx="70" ry="40" fill="{col}" opacity=".35" filter="url(#bl)"/>
<rect class="sh" x="0" y="0" width="80" height="{H}" fill="url(#sg)" transform="skewX(-20)"/>
</g>
<circle class="ring" cx="46" cy="55" r="22" fill="none" stroke="{col}" stroke-width="2"/>
<g class="ic"><circle cx="46" cy="55" r="22" fill="{col}"/>
<text x="46" y="61" fill="{icon_fill}" font-size="16" font-weight="800" text-anchor="middle">{icon}</text></g>
<text x="84" y="48" fill="#9ca3af" font-size="12" font-weight="600">{platform}</text>
<text x="84" y="72" fill="#f3f4f6" font-size="18" font-weight="800">{handle}</text>
<g class="ar"><path d="M262 62 L274 50 M266 50 H274 V58" fill="none" stroke="#9ca3af" stroke-width="2" stroke-linecap="round"/></g>
</svg>'''
        open(f"{OUT}/{name}.svg", "w").write(svg)


def esc(t):
    return (t or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def wrap(text, width, lines):
    words, out, cur = (text or "").split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width:
            out.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    out.append(cur)
    out = [l for l in out if l]
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][:width - 1].rstrip() + "…"
    return out


# ---------- 4. contribution calendar ----------
def calendar():
    days = D["days"]
    W, H = 900, 300
    pitch, cell, x0, y0 = 15, 11, 58, 78
    colors = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]

    def level(c):
        return 0 if c == 0 else 1 if c < 3 else 2 if c < 6 else 3 if c < 10 else 4

    # streaks and best day
    counts = [d["contributionCount"] for d in days]
    longest = cur = 0
    for c in counts:
        cur = cur + 1 if c else 0
        longest = max(longest, cur)
    current = 0
    for c in reversed(counts[:-1] if counts and counts[-1] == 0 else counts):
        if not c:
            break
        current += 1
    best = max(days, key=lambda d: d["contributionCount"]) if days else None
    best_txt = f'{best["contributionCount"]} on {date.fromisoformat(best["date"]).strftime("%d %b")}' if best and best["contributionCount"] else "none yet"

    cells, glows, months, last_month = "", "", "", None
    first = date.fromisoformat(days[0]["date"])
    for d in days:
        dt = date.fromisoformat(d["date"])
        col = ((dt - first).days + days[0]["weekday"]) // 7
        row = d["weekday"]
        x, y = x0 + col * pitch, y0 + row * pitch
        lv = level(d["contributionCount"])
        delay = col * .03 + row * .015
        cells += (f'<rect class="cl" style="animation-delay:{delay:.2f}s" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{colors[lv]}">'
                  f'<title>{d["contributionCount"]} contributions on {dt.strftime("%d %b %Y")}</title></rect>')
        if lv:
            glows += f'<rect class="gl" style="animation-delay:{(col * .11) % 3:.2f}s" x="{x - 2}" y="{y - 2}" width="{cell + 4}" height="{cell + 4}" rx="4" fill="{colors[lv]}"/>'
        if row == 0 and dt.month != last_month and dt.day <= 7:
            months += f'<text x="{x}" y="{y0 - 10}" fill="#8b949e" font-size="11">{dt.strftime("%b")}</text>'
            last_month = dt.month
    ncols = ((date.fromisoformat(days[-1]["date"]) - first).days + days[0]["weekday"]) // 7 + 1
    grid_w = ncols * pitch

    chips = [("CURRENT STREAK", f"{current} day{'s' if current != 1 else ''}"), ("LONGEST STREAK", f"{longest} day{'s' if longest != 1 else ''}"), ("BEST DAY", best_txt)]
    chip_svg = ""
    for k, (lab, val) in enumerate(chips):
        x = x0 + k * 200
        chip_svg += (f'<g class="up" style="animation-delay:{1.4 + k * .15:.2f}s"><rect x="{x}" y="215" width="185" height="56" rx="12" fill="#0b1220" stroke="#1e3a5f"/>'
                     f'<text x="{x + 16}" y="236" fill="#7d8590" font-size="10" letter-spacing="1.5">{lab}</text>'
                     f'<text x="{x + 16}" y="259" fill="#39d353" font-size="17" font-weight="800">{esc(val)}</text></g>')
    legend = "".join(f'<rect x="{W - 150 + i * 15}" y="236" width="11" height="11" rx="2.5" fill="{c}"/>' for i, c in enumerate(colors))

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {SANS}>
<style>
.cl{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.3,1.6,.5,1) forwards}}
@keyframes pop{{from{{opacity:0;transform:scale(0)}}to{{opacity:1;transform:scale(1)}}}}
.gl{{opacity:0;filter:url(#blur);animation:gl 3s ease-in-out infinite}}
@keyframes gl{{0%,100%{{opacity:0}}50%{{opacity:.85}}}}
.beam{{animation:beam 6s linear infinite;animation-delay:1.6s;opacity:0}}
@keyframes beam{{0%{{transform:translateX(0);opacity:0}}5%{{opacity:1}}90%{{opacity:1}}100%{{transform:translateX({grid_w}px);opacity:0}}}}
.up{{opacity:0;animation:up .6s ease-out forwards}}
@keyframes up{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
.tt{{animation:tt 4s ease-in-out infinite}}
@keyframes tt{{50%{{fill:#39d353}}}}
</style>
<defs>
<filter id="blur" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3"/></filter>
<linearGradient id="bm" x1="0" x2="1"><stop offset="0" stop-color="#39d353" stop-opacity="0"/><stop offset=".5" stop-color="#39d353" stop-opacity=".28"/><stop offset="1" stop-color="#39d353" stop-opacity="0"/></linearGradient>
<clipPath id="gc"><rect x="{x0 - 4}" y="{y0 - 4}" width="{grid_w + 8}" height="{7 * pitch + 8}"/></clipPath>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20" fill="#0a0f1a" stroke="#1e3a8a"/>
<text x="{x0}" y="40" fill="#f3f4f6" font-size="20" font-weight="800"><tspan class="tt" fill="#e6edf3">{D["contributions"]}</tspan> contributions in the last year</text>
{months}
<text x="20" y="{y0 + 1 * pitch + 9}" fill="#8b949e" font-size="10">Mon</text>
<text x="20" y="{y0 + 3 * pitch + 9}" fill="#8b949e" font-size="10">Wed</text>
<text x="20" y="{y0 + 5 * pitch + 9}" fill="#8b949e" font-size="10">Fri</text>
{glows}{cells}
<g clip-path="url(#gc)"><rect class="beam" x="{x0 - 60}" y="{y0 - 4}" width="60" height="{7 * pitch + 8}" fill="url(#bm)"/></g>
{chip_svg}
<text x="{W - 185}" y="246" fill="#8b949e" font-size="10">Less</text>{legend}<text x="{W - 72}" y="246" fill="#8b949e" font-size="10">More</text>
</svg>'''
    open(f"{OUT}/calendar.svg", "w").write(svg)


# ---------- 5. top languages ----------
def languages():
    items = sorted(D["langs"].items(), key=lambda kv: -kv[1][0])[:6]
    total = sum(v[0] for _, v in items) or 1
    W = 900
    rows = (len(items) + 1) // 2
    H = 120 + rows * 46
    bar_w, x = W - 100, 50
    seg, lst = "", ""
    for k, (name, (size, col)) in enumerate(items):
        w = bar_w * size / total
        seg += f'<rect class="sg" style="animation-delay:{.2 + k * .15:.2f}s" x="{x:.1f}" y="70" width="{max(w - 2, 1):.1f}" height="12" rx="3" fill="{col}"/>'
        x += w
        pct = size / total * 100
        cx, cy = 50 + (k % 2) * 420, 120 + (k // 2) * 46
        lst += (f'<g class="up" style="animation-delay:{.5 + k * .1:.2f}s">'
                f'<circle class="dt" style="animation-delay:{k * .3:.1f}s" cx="{cx + 6}" cy="{cy}" r="6" fill="{col}"/>'
                f'<text x="{cx + 22}" y="{cy + 5}" fill="#e6edf3" font-size="14" font-weight="700">{esc(name)}</text>'
                f'<text x="{cx + 360}" y="{cy + 5}" fill="#9ca3af" font-size="13" text-anchor="end">{pct:.1f}%</text>'
                f'<rect x="{cx + 22}" y="{cy + 13}" width="338" height="4" rx="2" fill="#1f2937"/>'
                f'<rect class="br" style="animation-delay:{.7 + k * .1:.2f}s" x="{cx + 22}" y="{cy + 13}" width="{338 * size / items[0][1][0]:.1f}" height="4" rx="2" fill="{col}"/></g>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {SANS}>
<style>
.sg,.br{{transform:scaleX(0);transform-box:fill-box;transform-origin:left;animation:gr 1s cubic-bezier(.2,.8,.2,1) forwards}}
@keyframes gr{{to{{transform:scaleX(1)}}}}
.up{{opacity:0;animation:up .6s ease-out forwards}}
@keyframes up{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
.dt{{transform-box:fill-box;transform-origin:center;animation:dt 2.4s ease-in-out infinite}}
@keyframes dt{{50%{{transform:scale(1.35)}}}}
.o1{{animation:o1 12s ease-in-out infinite}}@keyframes o1{{50%{{transform:translate(260px,20px)}}}}
.sh{{animation:sh 4s linear infinite;animation-delay:1.5s}}@keyframes sh{{from{{transform:translateX(-100px)}}to{{transform:translateX({W}px)}}}}
</style>
<defs><filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>
<linearGradient id="sw" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="cc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20"/></clipPath>
<clipPath id="bc"><rect x="50" y="70" width="{bar_w}" height="12" rx="3"/></clipPath></defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20" fill="#0a0f1a" stroke="#1e3a8a"/>
<g clip-path="url(#cc)"><ellipse class="o1" cx="200" cy="30" rx="180" ry="60" fill="#7c3aed" opacity=".25" filter="url(#bl)"/></g>
<text x="50" y="46" fill="#f3f4f6" font-size="20" font-weight="800">Top languages</text>
<text x="{W - 50}" y="46" fill="#7d8590" font-size="11" text-anchor="end">across my public repos</text>
{seg}
<g clip-path="url(#bc)"><rect class="sh" x="0" y="70" width="60" height="12" fill="url(#sw)" opacity=".5"/></g>
{lst}
</svg>'''
    open(f"{OUT}/languages.svg", "w").write(svg)


# ---------- 6. pinned project cards + README section ----------
def pinned():
    links, keep = [], set()
    for k, r in enumerate(D["pinned"]):
        W, H = 440, 160
        lang = r.get("primaryLanguage") or {}
        col = lang.get("color") or "#8b949e"
        desc = wrap(r.get("description") or "No description yet.", 52, 2)
        desc_svg = "".join(f'<text x="24" y="{82 + i * 20}" fill="#9ca3af" font-size="13">{esc(l)}</text>' for i, l in enumerate(desc))
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {SANS}>
<style>
.glow{{animation:glow 9s ease-in-out infinite;animation-delay:-{k * 3}s}}@keyframes glow{{50%{{transform:translate(220px,30px)}}}}
.sh{{animation:sh 4s linear infinite;animation-delay:{k * .8:.1f}s}}@keyframes sh{{from{{transform:translateX(-140px)}}to{{transform:translateX({W + 60}px)}}}}
.ar{{animation:ar 1.6s ease-in-out infinite}}@keyframes ar{{50%{{transform:translate(3px,-3px);opacity:.5}}}}
.bd{{stroke-dasharray:120 1200;animation:bd 6s linear infinite;animation-delay:-{k * 2}s}}@keyframes bd{{to{{stroke-dashoffset:-1320}}}}
.up{{opacity:0;animation:up .6s ease-out forwards}}@keyframes up{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
</style>
<defs><filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="30"/></filter>
<linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="cc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18"/></clipPath></defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="#0a0f1a" stroke="#1e3a8a"/>
<rect class="bd" x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{col}" stroke-width="2"/>
<g clip-path="url(#cc)">
<ellipse class="glow" cx="80" cy="40" rx="120" ry="50" fill="{col}" opacity=".3" filter="url(#bl)"/>
<rect class="sh" x="0" y="0" width="90" height="{H}" fill="url(#sg)" transform="skewX(-20)"/>
</g>
<g class="up" style="animation-delay:{k * .15:.2f}s">
<path d="M24 34h14v18H24z M27 34v18" fill="none" stroke="#7d8590" stroke-width="1.6"/>
<text x="48" y="49" fill="#58a6ff" font-size="17" font-weight="800">{esc(r["name"])}</text>
{desc_svg}
<circle cx="30" cy="134" r="6" fill="{col}"/>
<text x="42" y="139" fill="#9ca3af" font-size="12">{esc(lang.get("name") or "")}</text>
<text x="160" y="139" fill="#9ca3af" font-size="12">★ {r.get("stargazerCount", 0)}</text>
<text x="210" y="139" fill="#9ca3af" font-size="12">⑂ {r.get("forkCount", 0)}</text>
</g>
<g class="ar"><path d="M398 40 L410 28 M402 28 H410 V36" fill="none" stroke="#9ca3af" stroke-width="2" stroke-linecap="round"/></g>
</svg>'''
        # file name carries a hash of the card, so a changed card gets a brand-new URL and GitHub's image cache can't show the old one
        ver = hashlib.sha1(svg.encode()).hexdigest()[:8]
        name = f"pin-{k + 1}-{ver}.svg"
        keep.add(name)
        open(f"{OUT}/{name}", "w").write(svg)
        links.append(f'  <a href="{esc(r["url"])}"><img src="./assets/{name}" width="49%" alt="{esc(r["name"])}"></a>')
    for f in os.listdir(OUT):                     # drop old card files nobody links to any more
        if f.startswith("pin-") and f.endswith(".svg") and f not in keep:
            os.remove(f"{OUT}/{f}")
    # rewrite the pinned section of the README so links follow your GitHub pins
    if os.path.exists("README.md"):
        md = open("README.md").read()
        a, b = "<!-- PINNED:START -->", "<!-- PINNED:END -->"
        if a in md and b in md:
            block = f'{a}\n<p align="center">\n' + "\n".join(links) + f'\n</p>\n{b}'
            md = md[:md.index(a)] + block + md[md.index(b) + len(b):]
            open("README.md", "w").write(md)


hero(); space(); socials(); calendar(); languages(); pinned()
print("cards written to", OUT)
