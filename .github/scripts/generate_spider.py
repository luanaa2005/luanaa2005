#!/usr/bin/env python3
"""Gera o gráfico de contribuições com uma aranha tecendo teia sobre os commits."""
import json
import math
import os
import sys
from datetime import date

USERNAME = os.environ.get("GITHUB_USER", "luanaa2005")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks {
          contributionDays { contributionCount date }
        }
      }
    }
  }
}
"""

# nome do arquivo -> paleta (os nomes são usados no README)
THEMES = {
    "github-contribution-grid-spider.svg": {
        "bg": "#F6F7FB", "border": "#0B0D17", "text": "#3A4160", "web": "#0B0D17",
        "halo": "#F6F7FB", "ink": "#0B0D17", "outline": "#F6F7FB",
        "levels": ["#E1E5F0", "#B4C8EC", "#6F97DC", "#1F4FA3", "#E23636"],
    },
    "github-contribution-grid-spider-dark.svg": {
        "bg": "#0B0D17", "border": "#2A3350", "text": "#AEB8D6", "web": "#F4F1E8",
        "halo": "#0B0D17", "ink": "#05070F", "outline": "#F4F1E8",
        "levels": ["#181C2E", "#1B3566", "#1F4FA3", "#5C8FE8", "#E23636"],
    },
}

MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

CELL, GAP = 11, 3
STEP = CELL + GAP
PX, PY = 24, 34
STOPS = 16                    # quantos dias a aranha visita
WALK, CYCLE = 20.0, 26.0      # segundos andando / duração do ciclo


def fetch_weeks():
    import requests

    r = requests.post(
        "https://api.github.com/graphql",
        json={"query": QUERY, "variables": {"login": USERNAME}},
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
        timeout=15,
    )
    r.raise_for_status()
    body = r.json()
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def level(count: int) -> int:
    if count == 0:
        return 0
    if count <= 2:
        return 1
    if count <= 5:
        return 2
    if count <= 10:
        return 3
    return 4


def layout(weeks: list) -> list:
    """Lista de (x, y, contagem, data) com o canto de cada célula."""
    cells = []
    for wi, week in enumerate(weeks):
        for day in week["contributionDays"]:
            d = date.fromisoformat(day["date"])
            row = d.isoweekday() % 7  # domingo = 0, como no GitHub
            cells.append((PX + wi * STEP, PY + row * STEP, day["contributionCount"], d))
    return cells


def pick_stops(cells: list) -> list:
    """Dias mais ativos, um por faixa de semanas, em ordem cronológica."""
    active = sorted((c for c in cells if c[2] > 0), key=lambda c: (-c[2], c[3]))
    chosen = []
    for c in active:
        if all(abs(c[0] - o[0]) >= 2 * STEP for o in chosen):
            chosen.append(c)
        if len(chosen) == STOPS:
            break
    return sorted(chosen, key=lambda c: c[3])


def orb(cx: float, cy: float, r: float) -> str:
    """Teia orbicular pequena centrada em um commit."""
    n = 8
    pt = lambda rad, i: (cx + rad * math.cos(math.tau * i / n + .2),
                         cy + rad * math.sin(math.tau * i / n + .2))
    d = "".join("M%.1f %.1fL%.1f %.1f" % (cx, cy, *pt(r, i)) for i in range(n))
    for ring in (.45, .72, .95):
        d += "M%.1f %.1f" % pt(r * ring, 0)
        for i in range(n):
            d += "Q%.1f %.1f %.1f %.1f" % (*pt(r * ring * .8, i + .5), *pt(r * ring, i + 1))
    return d


def spider(t: dict) -> str:
    """Aranha virada para a direita, centrada na origem."""
    legs = "M3 -3L8 -11L15 -12M1 -4L2 -13L7 -18M-1 -4L-5 -13L-11 -16M-3 -3L-11 -8L-17 -7"
    pair = f'<path d="{legs}"/><path d="{legs}" transform="scale(1 -1)"/>'
    return (
        '<g stroke-linecap="round" stroke-linejoin="round">'
        f'<g fill="none" stroke="{t["outline"]}" stroke-width="4.6">{pair}</g>'
        f'<g fill="none" stroke="{t["ink"]}" stroke-width="2.4">{pair}</g>'
        f'<ellipse cx="-8" cy="0" rx="10.5" ry="8.5" fill="#E23636" stroke="{t["ink"]}" stroke-width="2"/>'
        f'<circle cx="6" cy="0" r="6" fill="#1F4FA3" stroke="{t["ink"]}" stroke-width="2"/>'
        '<circle cx="8.5" cy="-2.4" r="1.7" fill="#fff"/><circle cx="8.5" cy="2.4" r="1.7" fill="#fff"/>'
        # número 42, desenhado em traços para não depender de fonte
        '<path d="M-12.500 -3.500V.5H-8.500M-9.500 -3.500V3.500M-6.500 -3.500H-3V0H-6.500V3.500H-3" '
        'fill="none" stroke="#fff" stroke-width="1.3"/></g>'
    )


def generate_svg(weeks: list, theme: dict) -> str:
    t = theme
    w = PX * 2 + len(weeks) * STEP - GAP
    h = PY + 7 * STEP + 30
    cells = layout(weeks)
    stops = pick_stops(cells)

    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Gráfico de contribuições: uma aranha tece teia sobre os dias com mais commits">')
    # quem prefere menos movimento vê a teia já pronta
    a('<style>.still{display:none}@media (prefers-reduced-motion:reduce){.move{display:none}.still{display:inline}}</style>')
    a(f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="8" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="2"/>')

    # meses
    a(f'<g fill="{t["text"]}" font-family="Verdana,DejaVu Sans,sans-serif" font-size="10">')
    last_x, prev = -99, None
    for wi, week in enumerate(weeks):
        m = date.fromisoformat(week["contributionDays"][0]["date"]).month
        x = PX + wi * STEP
        if m != prev and x - last_x >= 2 * STEP and x < w - PX - STEP:
            a(f'<text x="{x}" y="23">{MONTHS[m - 1]}</text>')
            last_x = x
        prev = m
    ly = PY + 7 * STEP + 17
    a(f'<text x="{w - PX - 5 * STEP - 42}" y="{ly}" text-anchor="end">menos</text><text x="{w - PX}" y="{ly}" text-anchor="end">mais</text></g>')
    for i, color in enumerate(t["levels"]):
        a(f'<rect x="{w - PX - 5 * STEP - 34 + i * STEP}" y="{ly - 9}" width="{CELL}" height="{CELL}" rx="2" fill="{color}"/>')

    # dias
    for x, y, count, _ in cells:
        a(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2" fill="{t["levels"][level(count)]}"/>')

    if len(stops) >= 2:
        pts = [(x + CELL / 2, y + CELL / 2) for x, y, _, _ in stops]
        top = max(c[2] for c in stops)
        radii = [13 + 11 * math.sqrt(c[2] / top) for c in stops]
        seg = [math.dist(p, q) for p, q in zip(pts, pts[1:])]
        total = sum(seg)
        frac = [sum(seg[:i]) / total for i in range(len(pts))]
        end = WALK / CYCLE
        thread = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        loop = f'dur="{CYCLE}s" repeatCount="indefinite"'

        def web(extra=""):
            return (f'<path d="{thread}" pathLength="1" fill="none" stroke="{t["halo"]}" stroke-width="4.5" opacity=".7"{extra}',
                    f'<path d="{thread}" pathLength="1" fill="none" stroke="{t["web"]}" stroke-width="1.8" stroke-linejoin="round"{extra}')

        # versão animada
        a('<g class="move">')
        fade = (f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.94;.985;1" {loop}/>')
        draw = (f'<animate attributeName="stroke-dashoffset" values="1;0;0" keyTimes="0;{end:.4f};1" {loop}/>')
        a(f'<g>{fade}')
        for p in web(' stroke-dasharray="1" stroke-dashoffset="1"'):
            a(f'{p}>{draw}</path>')
        for (cx, cy), r, f in zip(pts, radii, frac):
            k0 = min(max(f * end, .0005), .92)
            k1 = k0 + .012
            a(f'<path d="{orb(cx, cy, r)}" fill="none" stroke="{t["web"]}" stroke-width="1.1" opacity="0">'
              f'<animate attributeName="opacity" values="0;0;.95;.95" keyTimes="0;{k0:.4f};{k1:.4f};1" {loop}/></path>')
        a('</g>')
        a(f'<g>{spider(t)}<animateMotion path="{thread}" rotate="auto" calcMode="linear" '
          f'keyPoints="0;1;1" keyTimes="0;{end:.4f};1" {loop}/></g>')
        a('</g>')

        # versão parada
        a('<g class="still">')
        for p in web():
            a(p + '/>')
        for (cx, cy), r in zip(pts, radii):
            a(f'<path d="{orb(cx, cy, r)}" fill="none" stroke="{t["web"]}" stroke-width="1.1" opacity=".95"/>')
        a(f'<g transform="translate({pts[-1][0]:.1f} {pts[-1][1]:.1f})">{spider(t)}</g></g>')

    a('</svg>')
    return "\n".join(out)


if __name__ == "__main__":
    # com um arquivo JSON de semanas como argumento, roda sem acessar a API
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as fh:
            weeks = json.load(fh)
    else:
        weeks = fetch_weeks()
    print(f"{len(weeks)} semanas de {USERNAME}")

    os.makedirs("dist", exist_ok=True)
    for name, theme in THEMES.items():
        path = os.path.join("dist", name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(generate_svg(weeks, theme))
        print(f"gerado: {path}")
