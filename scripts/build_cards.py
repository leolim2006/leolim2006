"""Builds the animated cards for the profile README.

Writes assets/hero.svg, assets/space.svg, assets/signal.svg, assets/github.svg.
GitHub Actions runs this every day, so the stats and profile picture stay current.

Local test without internet:
    python scripts/build_cards.py leolim2006 --offline path/to/avatar.png
"""
import io, json, math, os, random, sys, urllib.request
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
      repositories(ownerAffiliations:OWNER,privacy:PUBLIC,first:100){totalCount nodes{stargazerCount}}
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
    return {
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
    return {"repos": 1, "stars": 0, "followers": 0, "contributions": sum(map(sum, weeks)),
            "weeks": weeks, "avatar": Image.open(path).convert("RGB")}


D = fake_data() if OFFLINE else fetch_data()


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
<text x="36" y="344" fill="#8b949e" font-size="12">George Town, Penang</text>
</g>
<circle cx="{cx}" cy="{cy}" r="{R + 70}" fill="url(#glow)"/>
{stars_bg(45, 470, 880, 60, 380, 3)}
<circle cx="{cx}" cy="{cy}" r="{R}" fill="#081424" stroke="#164e63" stroke-opacity=".6"/>
<circle class="ping" cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#22d3ee" stroke-width="1"/>
<g clip-path="url(#gc)">
  <g filter="url(#bloom)"><use href="#holo"/></g>
  <use class="g1" href="#holo" filter="url(#cy)"/>
  <use class="g2" href="#holo" filter="url(#mg)"/>
  <g class="lines"><rect x="{cx - R}" y="{cy - R - 4}" width="{2 * R}" height="{2 * R + 8}" fill="url(#sl)"/></g>
  <g class="scan"><rect x="{cx - R}" y="{cy - 20}" width="{2 * R}" height="40" fill="url(#beam)"/></g>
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


# ---------- 3. profile signal stats ----------
def signal():
    W, H = 900, 270
    tiles = [("Stars", D["stars"], "#60a5fa", 50), ("Contributions", D["contributions"], "#22d3ee", 500),
             ("Repos", D["repos"], "#a78bfa", 30), ("Followers", D["followers"], "#4ade80", 50)]
    body = ""
    for k, (label, val, col, cap) in enumerate(tiles):
        x = 50 + k * 205
        frac = max(.06, min(1, val / cap))
        body += f'''<g class="up" style="animation-delay:{.2 + k * .12:.2f}s">
<rect x="{x}" y="100" width="190" height="120" rx="16" fill="#0b1220" stroke="#1e40af" stroke-opacity=".6"/>
<text x="{x + 20}" y="130" fill="#9ca3af" font-size="13" font-weight="600">{label}</text>
<text x="{x + 20}" y="174" fill="{col}" font-size="34" font-weight="800">{val}</text>
<rect x="{x + 20}" y="194" width="150" height="5" rx="2.5" fill="#1f2937"/>
<rect class="bar" style="animation-delay:{.5 + k * .12:.2f}s" x="{x + 20}" y="194" width="{150 * frac:.1f}" height="5" rx="2.5" fill="{col}"/>
</g>'''
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {SANS}>
<style>
.up{{opacity:0;animation:up .7s ease-out forwards}}
@keyframes up{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
.bar{{transform:scaleX(0);transform-box:fill-box;transform-origin:left;animation:bar 1.4s cubic-bezier(.2,.8,.2,1) forwards}}
@keyframes bar{{to{{transform:scaleX(1)}}}}
.o1{{animation:o1 12s ease-in-out infinite}}.o2{{animation:o2 14s ease-in-out infinite}}
@keyframes o1{{50%{{transform:translate(120px,40px)}}}}
@keyframes o2{{50%{{transform:translate(-140px,-30px)}}}}
.pu{{animation:pu 2.4s ease-in-out infinite}}@keyframes pu{{50%{{opacity:.15}}}}
</style>
<defs><filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>
<clipPath id="cc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20"/></clipPath></defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20" fill="#0a0f1a" stroke="#1e3a8a"/>
<g clip-path="url(#cc)">
<ellipse class="o1" cx="220" cy="40" rx="160" ry="60" fill="#2563eb" opacity=".35" filter="url(#bl)"/>
<ellipse class="o2" cx="700" cy="230" rx="180" ry="60" fill="#7c3aed" opacity=".3" filter="url(#bl)"/>
<ellipse class="o1" cx="620" cy="60" rx="120" ry="50" fill="#16a34a" opacity=".18" filter="url(#bl)"/>
</g>
<rect x="24" y="22" width="{W - 48}" height="{H - 44}" rx="16" fill="none" stroke="#1e40af" stroke-opacity=".5"/>
<text x="50" y="62" fill="#f3f4f6" font-size="26" font-weight="800">Profile Signal</text>
<text x="50" y="84" fill="#9ca3af" font-size="12" font-weight="600">Live GitHub stats, updated daily</text>
<circle class="pu" cx="{W - 60}" cy="52" r="5" fill="#60a5fa"/>
{body}
</svg>'''
    open(f"{OUT}/signal.svg", "w").write(svg)


# ---------- 4. github pill ----------
def pill():
    W, H = 900, 110
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" {SANS}>
<style>
.sh{{animation:sh 3s linear infinite}}@keyframes sh{{from{{transform:translateX(-200px)}}to{{transform:translateX(200px)}}}}
.fl{{animation:fl 3s ease-in-out infinite}}@keyframes fl{{50%{{transform:translateY(-3px)}}}}
</style>
<defs>
<linearGradient id="sg" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="pc"><rect x="335" y="34" width="230" height="42" rx="21"/></clipPath>
</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20" fill="#0a0f1a" stroke="#1e3a8a"/>
<g class="fl">
<rect x="335" y="34" width="230" height="42" rx="21" fill="#0d1117" stroke="#9ca3af"/>
<g clip-path="url(#pc)"><rect class="sh" x="400" y="34" width="100" height="42" fill="url(#sg)"/></g>
<circle cx="362" cy="55" r="13" fill="#21262d"/>
<text x="362" y="60" fill="#fff" font-size="13" font-weight="800" text-anchor="middle">G</text>
<text x="386" y="50" fill="#9ca3af" font-size="10" font-weight="600">GitHub</text>
<text x="386" y="66" fill="#fff" font-size="13" font-weight="800">@{USER}</text>
</g>
</svg>'''
    open(f"{OUT}/github.svg", "w").write(svg)


hero(); space(); signal(); pill()
print("cards written to", OUT)
