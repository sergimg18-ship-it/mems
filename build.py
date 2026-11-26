#!/usr/bin/env python3
"""Generador del recull diari de mems.

Ús (des de l'arrel del repositori):  python3 build.py /ruta/a/data.json

Llegeix data.json (candidats del dia), treu els mems que ja van sortir els dies
anteriors (seen.json), es queda amb 10 per web i escriu:
  index.html                    -> la web app (recull d'avui)
  arxiu/AAAA-MM-DD.html         -> còpia a l'arxiu
  seen.json                     -> identificadors ja publicats
  /tmp/recull-mems-AAAA-MM-DD.html -> versió autònoma per al Drive
"""
import glob
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
N = {"cr": "Cuánta Razón", "cc": "Cuánto Cabrón", "vef": "Visto en las Redes", "mmd": "MemeDeportes"}
PER_SITE = 10
KEEP_SEEN_DAYS = 6      # dies que es recorden a seen.json
FILTER_DAYS = 3         # dies anteriors contra els quals es filtra
KEEP_ARCHIVE = 30       # pàgines que es conserven a arxiu/

CSS = """
:root{--bg:#0e0f13;--card:#1a1d27;--line:#272b38;--tx:#e8eaf0;--mut:#9aa1b4;--molt:#b18cff;--acc:#f6c445}
@media(prefers-color-scheme:light){:root{--bg:#f6f7fb;--card:#fff;--line:#e3e6ef;--tx:#171a22;--mut:#616a80;--acc:#b07d00}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--tx);font-family:-apple-system,Roboto,Helvetica,Arial,sans-serif}
.w{max-width:1100px;margin:0 auto;padding:20px 14px 50px}
h1{font-size:26px;margin:0 0 4px}
.sub{color:var(--mut);font-size:14px;margin:0}
.st{color:var(--mut);font-size:12px;margin:3px 0 14px}
.days{display:flex;gap:8px;overflow-x:auto;margin:0 0 20px;padding-bottom:4px}
.days a{flex:none;font-size:13px;padding:7px 12px;border:1px solid var(--line);border-radius:999px;background:var(--card);color:var(--tx);text-decoration:none}
.days a.on{border-color:var(--acc);color:var(--acc);font-weight:600}
.g{columns:3 300px;column-gap:14px}
.c{break-inside:avoid;display:block;margin:0 0 14px;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden;text-decoration:none;color:inherit}
.c img{width:100%;display:block}
.c b{display:block;font-size:10px;letter-spacing:.06em;text-transform:uppercase;padding:10px 13px 0}
.c.cr b{color:#f6c445}.c.cc b{color:#ff7a59}.c.vef b{color:#5ad1e6}.c.mmd b{color:#6ee7a0}
.c h3{font-size:14.5px;margin:5px 13px 0;font-weight:600;line-height:1.35}
.c i{display:block;font-style:normal;font-size:12px;color:var(--mut);padding:7px 13px 13px}
h2{font-size:18px;margin:34px 0 14px;padding-top:16px;border-top:1px solid var(--line)}
.m{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.p{display:block;background:var(--card);border:1px solid var(--line);border-left:3px solid var(--molt);border-radius:12px;padding:13px 15px;text-decoration:none;color:inherit}
.p b{font-size:10px;color:var(--molt);letter-spacing:.05em}
.p h3{font-size:15px;margin:6px 0;line-height:1.35}
.p p{margin:0;font-size:13px;color:var(--mut);line-height:1.5}
.p i{display:block;font-style:normal;margin-top:8px;font-size:12px;color:var(--mut)}
.empty{color:var(--mut);font-size:13px}
footer{margin-top:36px;padding-top:16px;border-top:1px solid var(--line);color:var(--mut);font-size:12px;line-height:1.7}
footer a{color:inherit}
"""


def e(s):
    return html.escape(str(s), quote=True)


def key(m):
    g = re.search(r"/(?:CR|CC|VEF|MMD)_(\d+)_", m.get("img", ""))
    return m["src"] + ":" + (g.group(1) if g else m["url"])


def iso_from(generated):
    dd, mm, yy = generated.strip().split("/")
    return "%s-%s-%s" % (yy, mm.zfill(2), dd.zfill(2))


def page(d, mixed, mode, today, days):
    """mode: 'app' (index.html), 'arxiu' (arxiu/*.html) o 'drive' (autònom)."""
    pre = {"app": "", "arxiu": "../", "drive": None}[mode]
    o = ['<!DOCTYPE html>\n<html lang="ca"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>Mems — %s</title>' % e(d["generated"])]
    if pre is not None:
        o.append('<meta name="theme-color" content="#0e0f13">'
                 '<link rel="manifest" href="%smanifest.webmanifest">'
                 '<link rel="icon" href="%sicon-192.png">'
                 '<link rel="apple-touch-icon" href="%sicon-192.png">' % (pre, pre, pre))
    o.append('<style>%s</style></head><body><div class="w">' % CSS)
    o.append('<h1>Recull diari de mems</h1><p class="sub">%s</p>' % e(d["subtitle"]))
    o.append('<p class="st">Actualitzat: %s</p>' % e(d["generated"]))
    if pre is not None and days:
        o.append('<nav class="days">')
        for iso in days:
            label = "Avui" if iso == days[0] else "%s/%s" % (iso[8:10], iso[5:7])
            href = (pre if pre else "./") if iso == days[0] else "%sarxiu/%s.html" % (pre, iso)
            o.append('<a%s href="%s">%s</a>' % (' class="on"' if iso == today else "", href, label))
        o.append('</nav>')
    o.append('<div class="g">')
    for m in mixed:
        o.append('<a class="c %s" href="%s"><img src="%s" loading="lazy" alt=""><b>%s</b><h3>%s</h3>'
                 '<i>&#9650; %s &middot; #%s</i></a>'
                 % (e(m["src"]), e(m["url"]), e(m["img"]), N[m["src"]], e(m["title"]), e(m["votes"]), e(m["rank"])))
    if not mixed:
        o.append('<p class="empty">Avui no hi ha mems nous.</p>')
    o.append('</div><h2>&#129302; Moltbook — el millor de la xarxa social d\'IA</h2><div class="m">')
    posts = d.get("moltbook", [])
    for p in posts:
        o.append('<a class="p" href="%s"><b>m/%s &middot; %s</b><h3>%s</h3><p>%s</p>'
                 '<i>&#9650; %s &nbsp; &#128172; %s</i></a>'
                 % (e(p["url"]), e(p["submolt"]), e(p["author"]), e(p["title"]), e(p["summary"]),
                    e(p["up"]), e(p["comments"])))
    if not posts:
        o.append('<p class="empty">Avui Moltbook no ha respost; no hi ha posts en aquesta edició.</p>')
    o.append('</div><footer>Fonts: <a href="https://www.cuantarazon.com/top/dia">Cuánta Razón</a> · '
             '<a href="https://www.cuantocabron.com/top/dia">Cuánto Cabrón</a> · '
             '<a href="https://www.vistoenlasredes.com/top/dia">Visto en las Redes</a> · '
             '<a href="https://www.memedeportes.com/top/dia">MemeDeportes</a> · '
             '<a href="https://www.moltbook.com">Moltbook</a><br>'
             'Rànquings «top del dia» de cada web, sense els mems que ja van sortir els dies anteriors. '
             'Es genera automàticament cada dia a les 06:00.</footer></div></body></html>')
    return "".join(o)


def main():
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    today = iso_from(d["generated"])

    seen_path = os.path.join(ROOT, "seen.json")
    seen = json.load(open(seen_path, encoding="utf-8")) if os.path.exists(seen_path) else {}
    prev_days = sorted(k for k in seen if k < today)[-FILTER_DAYS:]
    old = set()
    for k in prev_days:
        old.update(seen[k])

    by_site, used, skipped = {}, set(), 0
    for m in d["memes"]:
        if m.get("src") not in N or not m.get("img") or not m.get("url"):
            continue
        k = key(m)
        if k in old or k in used:
            skipped += 1
            continue
        lst = by_site.setdefault(m["src"], [])
        if len(lst) < PER_SITE:
            lst.append(m)
            used.add(k)
    mixed = []
    for i in range(PER_SITE):
        for s in N:
            if s in by_site and i < len(by_site[s]):
                mixed.append(by_site[s][i])

    os.makedirs(os.path.join(ROOT, "arxiu"), exist_ok=True)
    archive = sorted((os.path.basename(f)[:-5] for f in glob.glob(os.path.join(ROOT, "arxiu", "*.html"))),
                     reverse=True)
    for iso in archive[KEEP_ARCHIVE:]:
        os.remove(os.path.join(ROOT, "arxiu", iso + ".html"))
    days = [today] + [iso for iso in archive if iso != today][:7]

    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(page(d, mixed, "app", today, days))
    open(os.path.join(ROOT, "arxiu", today + ".html"), "w", encoding="utf-8").write(
        page(d, mixed, "arxiu", today, days))
    drive = "/tmp/recull-mems-%s.html" % today
    open(drive, "w", encoding="utf-8").write(page(d, mixed, "drive", today, days))

    seen[today] = sorted(used)
    seen = {k: seen[k] for k in sorted(seen)[-KEEP_SEEN_DAYS:]}
    json.dump(seen, open(seen_path, "w", encoding="utf-8"), indent=0)

    print("OK %s · %d mems %s · %d descartats per repetits · %d posts Moltbook · fitxer Drive: %s (%d bytes)"
          % (today, len(mixed), {s: len(v) for s, v in by_site.items()}, skipped,
             len(d.get("moltbook", [])), drive, os.path.getsize(drive)))


if __name__ == "__main__":
    main()
