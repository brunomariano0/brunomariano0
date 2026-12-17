"""Atualiza o SVG a partir do calendário de contribuições visível ao GitHub Actions."""
import datetime as dt
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

def buscar():
    query = """query($login:String!) {
      user(login:$login) {
        contributionsCollection {
          contributionCalendar {
            weeks { contributionDays { date contributionCount } }
          }
        }
      }
    }"""
    payload = {"query": query, "variables": {"login": os.environ['GITHUB_REPOSITORY_OWNER']}}
    req = Request("https://api.github.com/graphql", data=json.dumps(payload).encode(),
                  headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                           "Content-Type": "application/json", "User-Agent": "perfil-github"})
    with urlopen(req, timeout=30) as res:
        result = json.load(res)
    if result.get('errors'):
        raise RuntimeError(result['errors'][0]['message'])
    weeks = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = {dt.date.fromisoformat(d['date']): int(d['contributionCount'])
            for w in weeks for d in w['contributionDays']}
    if len(days) < 360:
        raise ValueError("Calendário incompleto")
    return days

def gerar(days):
    start, end = min(days), max(days)
    first = start - dt.timedelta(days=(start.weekday()+1)%7)
    cols = (end-first).days//7+1
    step = 874/(cols+6)
    total = sum(days.values())
    active = sum(v > 0 for v in days.values())
    maximum = max(1,max(days.values()))
    svg = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 345" width="960" height="345">
    <title>Contribuições por dia no GitHub</title>
    <style>
    text{font-family:Arial,Helvetica,sans-serif;fill:#bbcae1;font-size:19px}
    .num{font-weight:bold;font-size:35px;fill:#f5f9ff}
    .cap{animation:light 6s ease-in-out infinite}
    .bar{animation:rise .8s cubic-bezier(.25,.8,.3,1) backwards;transform-box:fill-box;transform-origin:center bottom}
    @keyframes rise{from{transform:scaleY(.6);opacity:.9}}
    @keyframes light{0%,30%,100%{fill-opacity:1}15%{fill-opacity:.55}}
    @media(prefers-reduced-motion:reduce){*{animation:none!important}}
    </style>
    <rect width="960" height="345" rx="16" fill="#0c1526"/>''']
    for i,(num,label) in enumerate([(total,'contribuições'),(active,'dias ativos'),(max(days.values()),'máximo em um dia')]):
        x=36+i*306
        svg.append(f'<text x="{x}" y="51" class="num">{num}</text><text x="{x+len(str(num))*20+13}" y="50">{label}</text>')
    svg.append('<path d="M36 77H924" stroke="#2a3e5d"/>')
    palette=[('#203452','#162441','#0f2038'),('#507bc2','#395799','#28447b'),('#56adfa','#3477d5','#2156a7'),('#45dedb','#189cb9','#157695'),('#8affde','#2aceb2','#128695')]
    for day,count in sorted(days.items(), key=lambda pair:(pair[0].weekday()+1)%7):
        col,row=divmod((day-first).days,7)
        x=round(36+(col+6-row)*step,2)
        y=round(192+row*12+col*.48,2)
        h=round(4+86*(count/maximum)**.72,2)
        s=round(step-1.7,2)
        side=round(s*.75,2)
        level=0 if not count else min(4,1+int(count*3/maximum))
        cap,left,right=palette[level]
        if count:
            svg.append(f'<g class="bar" style="animation-delay:{col*.023:.3f}s"><title>{day} · {count}</title>')
        svg.append(f'<path fill="{left}" d="M{x} {y}h{s}v-{h}h-{s}Z"/>'
                   f'<path fill="{right}" d="M{x+s:.2f} {y}l{s} -{side}v-{h}l-{s} {side}Z"/>'
                   f'<path class="cap" style="animation-delay:{col*.064-6:.3f}s" fill="{cap}" d="M{x} {y-h:.2f}h{s}l{s} -{side}h-{s}Z"/>')
        if count:
            svg.append('</g>')
    svg.append(f'<text x="36" y="320">{start:%d/%m/%Y}  –  {end:%d/%m/%Y}</text>'
               '<text x="924" y="320" text-anchor="end">Quanto mais alto, mais contribuições</text></svg>')
    return '\n'.join(svg)

if __name__ == '__main__':
    Path(__file__).with_name('atividade.svg').write_text(gerar(buscar()),encoding='utf-8')
