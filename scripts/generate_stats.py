#!/usr/bin/env python3
"""Generates deep-ocean themed, animated SVG stat cards from the GitHub GraphQL API.
Outputs: assets/stats-card.svg, assets/langs-card.svg, assets/activity-graph.svg
Only needs Python 3 stdlib. Reads GH_TOKEN and USERNAME from the environment."""
import os, json, html, math, urllib.request, datetime

USER = os.environ.get("USERNAME", "Rashi-More")
TOKEN = os.environ.get("GH_TOKEN", "")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
NS = 'xmlns="http://www.w3.org/2000/svg"'
FONT = "'Segoe UI','Helvetica Neue',Arial,sans-serif"
PALETTE = ["#00d4ff", "#48cae4", "#7df9ff", "#b794f6", "#ff9de2", "#90e0ef", "#5e60ce", "#4895ef"]

QUERY = """
query($login:String!){ user(login:$login){
  followers{totalCount}
  pullRequests{totalCount} issues{totalCount}
  repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){
    totalCount
    nodes{ stargazerCount languages(first:10,orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name } } } } }
  contributionsCollection{ totalCommitContributions totalPullRequestContributions totalIssueContributions
    contributionCalendar{ totalContributions weeks{ contributionDays{ contributionCount date } } } }
}}"""

def fetch():
    if not TOKEN:
        return None
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json", "User-Agent": "ocean-stats"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)
    if "errors" in d:
        raise SystemExit(d["errors"])
    return d["data"]["user"]

def parse(u):
    if not u:
        return dict(contrib=0, commits=0, prs=0, issues=0, repos=0, stars=0, followers=0, active=0, days=[0]*30, langs=[])
    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days = days[-30:]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return dict(contrib=cc["contributionCalendar"]["totalContributions"], commits=cc["totalCommitContributions"],
        prs=u["pullRequests"]["totalCount"], issues=u["issues"]["totalCount"], repos=u["repositories"]["totalCount"],
        stars=sum(r["stargazerCount"] for r in u["repositories"]["nodes"]), followers=u["followers"]["totalCount"],
        active=sum(1 for d in days if d["contributionCount"] > 0), days=[d["contributionCount"] for d in days],
        dates=[d["date"] for d in days], langs=sorted(langs.items(), key=lambda kv: -kv[1]))

DEFS = """<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#021a3a"/><stop offset="1" stop-color="#010814"/></linearGradient>
<linearGradient id="ttl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#48cae4"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#48cae4" stop-opacity=".7"/><stop offset=".5" stop-color="#0a5c8f" stop-opacity=".25"/><stop offset="1" stop-color="#7df9ff" stop-opacity=".6"/></linearGradient>
<radialGradient id="bub" cx=".35" cy=".35" r=".75"><stop offset="0" stop-color="#fff" stop-opacity=".8"/><stop offset=".5" stop-color="#90e0ef" stop-opacity=".15"/><stop offset="1" stop-color="#00b4d8" stop-opacity=".05"/></radialGradient>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>"""

def bubbles(W, H, n, seed):
    import random; rng = random.Random(seed); s = ""
    for _ in range(n):
        r = rng.uniform(1.5, 4); x = rng.uniform(10, W - 10); d = rng.uniform(7, 14)
        s += (f'<circle r="{r:.1f}" fill="url(#bub)" stroke="#caf0f8" stroke-opacity=".5" stroke-width=".6">'
              f'<animateTransform attributeName="transform" type="translate" dur="{d:.1f}s" begin="-{rng.uniform(0,d):.1f}s" repeatCount="indefinite" '
              f'values="{x:.0f} {H+10};{x+rng.uniform(-12,12):.0f} -10"/></circle>')
    return s

def frame(W, H, body, label, seed):
    return (f'<svg {NS} viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{label}">{DEFS}'
            f'<clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath><g clip-path="url(#c)">'
            f'<rect width="{W}" height="{H}" fill="url(#bg)"/>{bubbles(W,H,9,seed)}{body}</g>'
            f'<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="13.5" fill="none" stroke="url(#edge)" stroke-width="1.5"/></svg>')

def fmt(n): return f"{n:,}" if n else "0"

def stats_card(d, placeholder):
    items = [("Contributions (1 yr)", d["contrib"]), ("Active days (30 d)", d["active"]), ("Commits", d["commits"]), ("Pull requests", d["prs"]),
             ("Issues", d["issues"]), ("Public repos", d["repos"]), ("Stars earned", d["stars"]), ("Followers", d["followers"])]
    s = f'<text x="28" y="38" font-family="{FONT}" font-size="19" font-weight="800" fill="url(#ttl)">Deep-Sea Stats</text>'
    for i, (k, v) in enumerate(items):
        col, row = i % 2, i // 2
        x = 28 + col * 232; y = 78 + row * 31
        s += (f'<circle cx="{x}" cy="{y-4}" r="3" fill="#7df9ff" filter="url(#glow)"><animate attributeName="opacity" dur="{2+i*.3:.1f}s" repeatCount="indefinite" values=".3;1;.3"/></circle>'
              f'<text x="{x+12}" y="{y}" font-family="{FONT}" font-size="12.5" fill="#90e0ef">{k}</text>'
              f'<text x="{x+205}" y="{y}" text-anchor="end" font-family="{FONT}" font-size="14" font-weight="700" fill="#fff">{"—" if placeholder else fmt(v)}</text>')
    return frame(495, 200, s, f"{USER} GitHub stats", 1)

def langs_card(d, placeholder):
    W, H = 495, 200
    langs = d["langs"][:6]; tot = sum(v for _, v in langs) or 1
    s = f'<text x="28" y="38" font-family="{FONT}" font-size="19" font-weight="800" fill="url(#ttl)">Top Languages</text>'
    s += '<clipPath id="bar"><rect x="28" y="56" width="439" height="14" rx="7"/></clipPath><rect x="28" y="56" width="439" height="14" rx="7" fill="#04264a"/><g clip-path="url(#bar)">'
    x = 28
    for i, (n, v) in enumerate(langs):
        w = 439 * v / tot
        s += f'<rect x="{x:.1f}" y="56" width="0" height="14" fill="{PALETTE[i%len(PALETTE)]}"><animate attributeName="width" from="0" to="{w:.1f}" dur="1.2s" begin="{i*.15:.2f}s" fill="freeze"/></rect>'
        x += w
    s += '</g>'
    if placeholder or not langs:
        s += f'<text x="28" y="110" font-family="{FONT}" font-size="13" fill="#8FA8BF">Waiting for the first sync…</text>'
    for i, (n, v) in enumerate(langs):
        cx = 28 + (i % 2) * 232; y = 100 + (i // 2) * 30
        s += (f'<circle cx="{cx+5}" cy="{y-4}" r="5" fill="{PALETTE[i%len(PALETTE)]}" filter="url(#glow)"/>'
              f'<text x="{cx+17}" y="{y}" font-family="{FONT}" font-size="13" fill="#caf0f8">{html.escape(n)}</text>'
              f'<text x="{cx+205}" y="{y}" text-anchor="end" font-family="{FONT}" font-size="13" font-weight="700" fill="#fff">{100*v/tot:.1f}%</text>')
    return frame(W, H, s, f"{USER} top languages", 2)

def activity_graph(d, placeholder):
    W, H = 1000, 250; vals = d["days"]; n = len(vals)
    x0, x1, yb, yt = 55, 955, 190, 62; mx = max(max(vals), 1)
    pts = [(x0 + (x1 - x0) * i / (n - 1), yb - (yb - yt) * v / mx) for i, v in enumerate(vals)]
    path = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        mx_ = (ax + bx) / 2
        path += f" C{mx_:.1f},{ay:.1f} {mx_:.1f},{by:.1f} {bx:.1f},{by:.1f}"
    area = path + f" L{pts[-1][0]:.1f},{yb} L{pts[0][0]:.1f},{yb} Z"
    s = ('<linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#00d4ff" stop-opacity=".45"/><stop offset="1" stop-color="#00d4ff" stop-opacity="0"/></linearGradient>'
         '<linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#48cae4"/><stop offset=".5" stop-color="#7df9ff"/><stop offset="1" stop-color="#b794f6"/></linearGradient>')
    s += f'<text x="28" y="38" font-family="{FONT}" font-size="19" font-weight="800" fill="url(#ttl)">Contribution Currents</text>'
    s += f'<text x="972" y="38" text-anchor="end" font-family="{FONT}" font-size="12.5" fill="#90e0ef">last 30 days · {"—" if placeholder else sum(vals)} contributions</text>'
    for k in range(4):
        y = yb - (yb - yt) * k / 3
        s += f'<line x1="{x0}" x2="{x1}" y1="{y:.1f}" y2="{y:.1f}" stroke="#48cae4" stroke-opacity=".12" stroke-dasharray="3 6"/><text x="{x0-10}" y="{y+4:.1f}" text-anchor="end" font-family="monospace" font-size="10" fill="#5e8fa8">{round(mx*k/3)}</text>'
    s += f'<path d="{area}" fill="url(#ar)" opacity="0"><animate attributeName="opacity" from="0" to="1" dur="1.5s" begin="1s" fill="freeze"/></path>'
    s += f'<path d="{path}" pathLength="1" fill="none" stroke="url(#ln)" stroke-width="3" stroke-linecap="round" stroke-dasharray="1" stroke-dashoffset="1" filter="url(#glow)"><animate attributeName="stroke-dashoffset" from="1" to="0" dur="2.6s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".3 .1 .2 1"/></path>'
    for i, (px, py) in enumerate(pts):
        if vals[i] > 0:
            s += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.2" fill="#fff" opacity="0"><animate attributeName="opacity" from="0" to="1" dur=".3s" begin="{2.6*i/n:.2f}s" fill="freeze"/></circle>'
    dates = d.get("dates") or [""] * n
    for i in range(0, n, 5):
        s += f'<text x="{pts[i][0]:.1f}" y="{yb+22}" text-anchor="middle" font-family="monospace" font-size="10" fill="#5e8fa8">{dates[i][5:]}</text>'
    return frame(W, H, s, f"{USER} contribution graph", 3)

def main():
    placeholder = not TOKEN and not os.environ.get("DEMO")
    if os.environ.get("DEMO"):
        d = parse(None); d.update(contrib=213, commits=142, prs=9, issues=3, repos=14, stars=7, followers=12, active=19,
            days=[0,2,5,1,0,0,3,6,4,2,0,1,7,9,3,0,0,2,4,8,5,1,0,3,6,2,0,4,7,5],
            dates=[(datetime.date.today()-datetime.timedelta(days=29-i)).isoformat() for i in range(30)],
            langs=[("Python",52000),("Java",38000),("JavaScript",14000),("HTML",9000),("CSS",6000),("Kotlin",3000)])
    else:
        d = parse(fetch())
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (("stats-card", stats_card), ("langs-card", langs_card), ("activity-graph", activity_graph)):
        open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8").write(fn(d, placeholder))
    print("generated", "placeholder" if placeholder else "live", "cards for", USER)

if __name__ == "__main__":
    main()
