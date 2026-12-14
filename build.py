#!/usr/bin/env python3
"""Generador del recull diari de mems.

Ús (des de l'arrel del repositori):
  python3 build.py /ruta/a/data.json   -> recull d'avui
  python3 build.py --restyle           -> refà totes les pàgines amb el disseny actual

Amb data.json (candidats del dia) treu els mems que ja van sortir els dies
anteriors (seen.json), es queda amb 10 per web i escriu:
  index.html                       -> la web app (recull d'avui)
  arxiu/AAAA-MM-DD.html            -> còpia a l'arxiu
  arxiu/AAAA-MM-DD.json            -> les dades d'aquell dia, per poder refer la pàgina
  seen.json                        -> identificadors ja publicats
  /tmp/recull-mems-AAAA-MM-DD.html -> versió autònoma (abans es pujava al Drive)
Cada vegada refà també les altres pàgines de l'arxiu, perquè la tira de dies
de totes elles estigui al dia.

El disseny (CSS, SVG i JS) és tot en aquest fitxer. Després de tocar-lo,
`python3 build.py --restyle` l'aplica a totes les pàgines sense tocar seen.json.
"""
import datetime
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
KEEP_ARCHIVE = 30       # dies que es conserven a arxiu/
STRIP_DAYS = 7          # dies anteriors que surten a la tira de dalt
DRIVE_DIR = "/tmp"

DIES = ["dilluns", "dimarts", "dimecres", "dijous", "divendres", "dissabte", "diumenge"]
DIES_ABR = ["dl", "dt", "dc", "dj", "dv", "ds", "dg"]
MESOS = ["gener", "febrer", "març", "abril", "maig", "juny", "juliol", "agost", "setembre", "octubre",
         "novembre", "desembre"]
MESOS_ABR = ["gen", "febr", "març", "abr", "maig", "juny", "jul", "ag", "set", "oct", "nov", "des"]

FONTS = ("https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600..800"
         "&family=Figtree:wght@400..800&display=swap")

CSS = r"""
/* Mems. La bafarada rosa i les ulleres de broma fan de capçalera; la resta és fosca i
   quieta perquè manin els mems. Groc = el que està triat. Un color per web. */
:root{
--nit:#12101a;--halo:#2b1d47;--card:#1c1828;--card2:#272137;--linia:#2f2943;
--text:#f5f1ff;--suau:#a9a2be;--tinta:#17121f;--sol:#ffd84d;--esp:#ffe98a;
--cr:#ffd84d;--cc:#ff8a5c;--vef:#62c4ff;--mmd:#66e3a4;
--cr-t:var(--cr);--cc-t:var(--cc);--vef-t:var(--vef);--mmd-t:var(--mmd);
--ombra:0 0 0 transparent;
--display:"Bricolage Grotesque","Figtree",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
--cos:"Figtree",system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
color-scheme:dark}
@media(prefers-color-scheme:light){:root{
--nit:#fbf5f8;--halo:#ffd9e6;--card:#fff;--card2:#f4ebf1;--linia:#eadde6;
--text:#1b1626;--suau:#6d6480;--esp:#f0b400;
--cr-t:#8a5a00;--cc-t:#bd4119;--vef-t:#0a70aa;--mmd-t:#0a7a46;
--ombra:0 1px 2px rgba(70,25,60,.05),0 14px 28px -22px rgba(70,25,60,.35);
color-scheme:light}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{position:relative;margin:0;background:var(--nit);color:var(--text);font:400 16px/1.45 var(--cos);
-webkit-font-smoothing:antialiased;overflow-x:clip}
body::before{content:"";position:absolute;z-index:-1;left:0;right:0;top:0;height:300px;pointer-events:none;
background:radial-gradient(78% 150px at 50% 140px,var(--halo),transparent)}
.defs{position:absolute;width:0;height:0}
.w{max-width:1120px;margin:0 auto;padding:14px 16px 84px}
.cr{--c:var(--cr);--ct:var(--cr-t)}.cc{--c:var(--cc);--ct:var(--cc-t)}
.vef{--c:var(--vef);--ct:var(--vef-t)}.mmd{--c:var(--mmd);--ct:var(--mmd-t)}

/* capçalera */
.cap{padding-top:24px}
.bafarada{position:relative;isolation:isolate;max-width:460px;padding:16px 20px 19px;color:#fff}
.forma{position:absolute;inset:0;z-index:-1;transform:rotate(-2.4deg)}
.forma::before{content:"";position:absolute;inset:0;border-radius:30px;
background:linear-gradient(118deg,#ef6388,#d94a88 55%,#bf3a8b);
box-shadow:0 22px 44px -20px rgba(237,97,134,.7),inset 0 1px 0 rgba(255,255,255,.3)}
.forma::after{content:"";position:absolute;right:56px;bottom:-15px;width:34px;height:26px;background:#c63f8a;
clip-path:polygon(0 0,100% 0,78% 100%)}
h1{margin:0;font:800 50px/.92 var(--display);letter-spacing:-.03em;text-shadow:0 2px 0 rgba(120,20,75,.28)}
.dia{margin:7px 0 0;font:600 19px/1.2 var(--display);letter-spacing:-.01em;text-shadow:0 1px 0 rgba(120,20,75,.3)}
.dia::first-letter{text-transform:uppercase}
.broma{position:absolute;right:6px;top:-30px;width:106px;height:106px;transform:rotate(8deg);
filter:drop-shadow(0 10px 14px rgba(70,10,45,.45))}
.esp{position:absolute;fill:var(--esp)}
.e1{right:116px;top:-13px;width:18px;height:18px}
.e2{left:-5px;bottom:-13px;width:12px;height:12px}
.sub{max-width:250px;margin:15px 0 0 4px;font-size:13.5px;line-height:1.45;color:var(--suau);text-wrap:balance}

/* tira de dies */
.dies{display:flex;gap:8px;margin:14px -16px 0;padding:2px 16px 6px;overflow-x:auto;scrollbar-width:none}
.dies::-webkit-scrollbar{display:none}
.dies a{flex:none;display:grid;justify-items:center;align-content:center;gap:5px;width:52px;height:60px;
border:1px solid var(--linia);border-radius:18px;background:var(--card);color:var(--text);text-decoration:none;
box-shadow:var(--ombra);-webkit-tap-highlight-color:transparent}
.dies small{font:700 10.5px/1 var(--cos);letter-spacing:.07em;text-transform:uppercase;color:var(--suau)}
.dies b{font:700 21px/1 var(--display)}
.dies a.on{border-color:transparent;background:var(--sol);color:var(--tinta);
box-shadow:0 10px 22px -10px rgba(255,200,40,.75)}
.dies a.on small{color:rgba(23,18,31,.7)}
.dies .mes{flex:none;align-self:center;padding:0 2px;font:700 10.5px/1 var(--cos);letter-spacing:.1em;
text-transform:uppercase;color:var(--suau)}

/* filtre per web: es queda enganxat a dalt */
.barra{position:sticky;top:0;z-index:5;margin:6px -16px 0;background:var(--nit);
background:color-mix(in srgb,var(--nit) 86%,transparent);
-webkit-backdrop-filter:blur(16px) saturate(1.5);backdrop-filter:blur(16px) saturate(1.5)}
.barra::after{content:"";position:absolute;left:0;right:0;bottom:0;height:2px;transform:scaleX(0);
transform-origin:0 50%;background:linear-gradient(90deg,#ef6388,var(--sol))}
@supports (animation-timeline:scroll()){.barra::after{animation:avanc linear both;animation-timeline:scroll(root)}}
@keyframes avanc{to{transform:scaleX(1)}}
.avall .barra{box-shadow:0 1px 0 var(--linia)}
.filtres{display:flex;gap:8px;padding:10px 16px;overflow-x:auto;scrollbar-width:none}
.filtres::-webkit-scrollbar{display:none}
.filtres label{position:relative;flex:none;display:inline-flex;align-items:center;gap:7px;height:36px;
padding:0 13px 0 11px;border:1px solid var(--linia);border-radius:999px;background:var(--card);
font:600 13.5px/1 var(--cos);color:var(--text);cursor:pointer;-webkit-user-select:none;user-select:none;
-webkit-tap-highlight-color:transparent}
.filtres label::before{content:"";width:9px;height:9px;border-radius:50%;background:var(--c)}
.filtres .tots::before{background:conic-gradient(var(--cr) 0 25%,var(--cc) 0 50%,var(--mmd) 0 75%,var(--vef) 0)}
.filtres input{position:absolute;left:0;top:0;width:1px;height:1px;margin:0;opacity:0;pointer-events:none}
.filtres i{font-style:normal;color:var(--suau);font-variant-numeric:tabular-nums}
.filtres label:has(:checked){border-color:transparent;background:var(--c);color:var(--tinta)}
.filtres label:has(:checked)::before{background:var(--tinta)}
.filtres label:has(:checked) i{color:rgba(23,18,31,.68)}
.filtres .tots:has(:checked){background:var(--text);color:var(--nit)}
.filtres .tots:has(:checked)::before{background:conic-gradient(var(--cr) 0 25%,var(--cc) 0 50%,var(--mmd) 0 75%,var(--vef) 0)}
.filtres .tots:has(:checked) i{color:inherit;opacity:.65}
.filtres label:has(:focus-visible){outline:2px solid var(--text);outline-offset:2px}
.w:has(.filtres .cr :checked) .g>.c:not(.cr),.w:has(.filtres .cc :checked) .g>.c:not(.cc),
.w:has(.filtres .vef :checked) .g>.c:not(.vef),.w:has(.filtres .mmd :checked) .g>.c:not(.mmd){display:none}

/* mems */
.g{display:grid;gap:14px;margin-top:6px}
.c{display:block;overflow:hidden;border:1px solid var(--linia);border-radius:24px;background:var(--card);
color:inherit;text-decoration:none;box-shadow:var(--ombra);-webkit-tap-highlight-color:transparent;
transition:transform .15s,border-color .15s}
.c:active{transform:scale(.985)}
.c:focus-visible{outline:2px solid var(--c);outline-offset:3px}
@media(hover:hover){.c:hover{border-color:color-mix(in srgb,var(--c) 60%,var(--linia))}}
.im{background:var(--card2)}
.im img{display:block;width:100%;height:auto}
.js .im:not(.ok):not(.ko){min-height:210px;
background:linear-gradient(100deg,transparent 35%,rgba(255,255,255,.08) 50%,transparent 65%) 0 0/250% 100% var(--card2);
animation:lluu 1.3s linear infinite}
@keyframes lluu{from{background-position:120% 0}to{background-position:-130% 0}}
.im.ko{display:grid;place-items:center;min-height:120px}
.im.ko img{display:none}
.im.ko::after{content:"La imatge no s'ha pogut carregar";font-size:13px;color:var(--suau)}
.peu{display:grid;grid-template-columns:auto minmax(0,1fr);gap:3px 12px;padding:13px 16px 16px}
.n{position:relative;grid-row:1/3;display:grid;place-items:center;width:36px;height:36px;border-radius:50%;
background:var(--c);color:var(--tinta);font:800 16px/1 var(--display);transform:rotate(-7deg)}
.n.u::after{content:"";position:absolute;right:-7px;top:-6px;width:14px;height:14px;background:var(--esp);
clip-path:polygon(50% 0,62% 38%,100% 50%,62% 62%,50% 100%,38% 62%,0 50%,38% 38%)}
.f{display:flex;align-items:baseline;justify-content:space-between;gap:10px;margin:0}
.f b{font:700 12.5px/1.35 var(--cos);letter-spacing:.01em;color:var(--ct)}
.f i{flex:none;font:600 12.5px/1.35 var(--cos);color:var(--suau);font-variant-numeric:tabular-nums}
.f i::before{content:"\25B2";margin-right:4px;font-size:.7em;vertical-align:.1em}
.c h2{grid-column:2;margin:0;font:700 16px/1.3 var(--cos);letter-spacing:-.005em;text-wrap:pretty;
overflow-wrap:anywhere}
.buit{margin:6px 4px;color:var(--suau);font-size:14px}
@media(min-width:700px){.g{display:block;columns:2;column-gap:16px}.c{break-inside:avoid;margin:0 0 16px}}
@media(min-width:1040px){.g{columns:3}}

/* final de la llista */
.fi{margin-top:30px;padding:18px;border:1px solid var(--linia);border-radius:24px;background:var(--card);
box-shadow:var(--ombra)}
.fi-c{display:flex;align-items:center;gap:14px}
.fi-c svg{flex:none;width:52px;height:52px;transform:rotate(-8deg)}
.fi-t{margin:0;font:700 19px/1.2 var(--display);letter-spacing:-.01em}
.fi-s{margin:3px 0 0;font-size:13.5px;line-height:1.4;color:var(--suau)}
.salt{display:flex;gap:10px;margin-top:16px}
.bt{flex:1;display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:6px 14px;
border:1px solid var(--linia);border-radius:16px;background:transparent;color:var(--text);
font:700 14.5px/1.2 var(--cos);text-align:center;text-decoration:none;-webkit-tap-highlight-color:transparent}
.bt.pr{border-color:transparent;background:var(--sol);color:var(--tinta)}
.bt:active{transform:scale(.98)}
.bt:focus-visible,.dies a:focus-visible,.amunt:focus-visible{outline:2px solid var(--text);outline-offset:2px}

/* Moltbook: només a les pàgines antigues de l'arxiu que encara en porten */
.molt{margin-top:30px}
.molt>h2{margin:0 0 12px;font:700 19px/1.2 var(--display)}
.m{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:12px}
.p{display:block;padding:14px 16px;border:1px solid var(--linia);border-radius:18px;background:var(--card);
color:inherit;text-decoration:none}
.p b{font-size:11px;letter-spacing:.04em;color:var(--suau)}
.p h3{margin:5px 0;font:700 15px/1.35 var(--cos)}
.p p{margin:0;font-size:13.5px;line-height:1.5;color:var(--suau)}
.p i{display:block;margin-top:8px;font-style:normal;font-size:12px;color:var(--suau)}

footer{margin-top:26px;padding:0 4px;color:var(--suau);font-size:12.5px;line-height:1.6}
footer a{color:inherit;text-underline-offset:2px}

/* botó per tornar a dalt */
.amunt{position:fixed;z-index:6;right:14px;bottom:18px;display:grid;place-items:center;width:46px;height:46px;
padding:0;border:1px solid var(--linia);border-radius:50%;background:var(--card);
background:color-mix(in srgb,var(--card) 90%,transparent);
-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);color:var(--text);cursor:pointer;
box-shadow:0 12px 26px -12px rgba(0,0,0,.65);opacity:0;transform:translateY(10px) scale(.9);pointer-events:none;
transition:opacity .2s,transform .2s;-webkit-tap-highlight-color:transparent}
.amunt[hidden]{display:none}
.amunt svg{width:20px;height:20px}
.avall .amunt{opacity:1;transform:none;pointer-events:auto}

@media(prefers-reduced-motion:no-preference){
.forma{animation:pop .5s cubic-bezier(.2,1.4,.4,1) both}
.broma{animation:salt .7s .1s cubic-bezier(.2,1.5,.4,1) both}
.cap .esp{animation:guspira 2.8s ease-in-out infinite}
.cap .e2{animation-delay:1.2s}}
@keyframes pop{from{transform:rotate(-7deg) scale(.93)}}
@keyframes salt{from{transform:rotate(-16deg) translateY(12px) scale(.78)}}
@keyframes guspira{0%,100%{transform:scale(.7);opacity:.55}50%{transform:scale(1.1);opacity:1}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

# Les ulleres de broma (celles, nas i bigoti, amb vora blanca d'adhesiu) i l'espurna, per
# fer-les servir amb <use>. Cada forma hi surt dues vegades: en blanc i gruixuda, i a sobre en color.
_CELLES = ("M13 37c2-14 24-25 43-13-13-2-26 4-35 15-3 3-8 2-8-2z"
           "M107 37c-2-14-24-25-43-13 13-2 26 4 35 15 3 3 8 2 8-2z")
_NAS = "M60 50c-6 11-17 24-14 34 2 8 26 8 28 0 3-10-8-23-14-34z"
_BIGOTI = ("M60 91c-8-10-28-9-40 5 5 3 9 3 12 2 9 7 23 4 28-3 5 7 19 10 28 3 3 1 7 1 12-2"
           "-12-14-32-15-40-5z")
DEFS = (
    '<svg class="defs" aria-hidden="true"><defs>'
    '<symbol id="broma" viewBox="0 0 120 120">'
    '<g fill="#fff" stroke="#fff" stroke-width="8" stroke-linejoin="round">'
    '<path d="' + _CELLES + '"/><circle cx="38" cy="56" r="22"/><circle cx="82" cy="56" r="22"/>'
    '<path d="' + _NAS + '"/><path d="' + _BIGOTI + '"/></g>'
    '<path d="' + _CELLES + '" fill="#2a1a12"/>'
    '<circle cx="38" cy="56" r="18.5" fill="#d9f1ff" stroke="#17121f" stroke-width="7"/>'
    '<circle cx="82" cy="56" r="18.5" fill="#d9f1ff" stroke="#17121f" stroke-width="7"/>'
    '<path d="M28.5 52q2.5-7.5 10-9.5M72.5 52q2.5-7.5 10-9.5" fill="none" stroke="#fff" '
    'stroke-width="3.4" stroke-linecap="round"/>'
    '<path d="M56 50q4-3 8 0" fill="none" stroke="#17121f" stroke-width="6" stroke-linecap="round"/>'
    '<path d="' + _BIGOTI + '" fill="#2a1a12"/><path d="' + _NAS + '" fill="#ffb07c"/>'
    '<path d="M65 63c4 7 8 14 6 20" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" '
    'opacity=".5"/></symbol>'
    '<symbol id="esp" viewBox="-10 -10 20 20">'
    '<path d="M0-10C1.3-3 3-1.3 10 0 3 1.3 1.3 3 0 10-1.3 3-3 1.3-10 0-3-1.3-1.3-3 0-10z"/></symbol>'
    '</defs></svg>'
)

# Abans de les imatges: marca quines ja han carregat (o han fallat).
JS_CAP = (
    "document.documentElement.className='js';"
    "function _i(c){return function(e){var t=e.target;"
    "if(t&&t.tagName==='IMG'&&t.parentNode&&t.parentNode.classList)t.parentNode.classList.add(c)}}"
    "document.addEventListener('load',_i('ok'),true);document.addEventListener('error',_i('ko'),true);"
)

JS = r"""
(function(){
var D=document,R=D.documentElement;
function iso(t){return t.getFullYear()+'-'+('0'+(t.getMonth()+1)).slice(-2)+'-'+('0'+t.getDate()).slice(-2)}
var ara=new Date(),nom={};
nom[iso(ara)]='avui';
nom[iso(new Date(ara.getFullYear(),ara.getMonth(),ara.getDate()-1))]='ahir';
[].forEach.call(D.querySelectorAll('.dies a'),function(a){
var k=nom[a.getAttribute('data-d')],s=a.querySelector('small');if(k&&s)s.textContent=k});
var on=D.querySelector('.dies .on');
if(on)on.parentNode.scrollLeft=Math.max(0,on.offsetLeft-on.parentNode.clientWidth/2+on.offsetWidth/2);
var cap=D.querySelector('.cap');
if(cap&&'IntersectionObserver' in window)new IntersectionObserver(function(en){
R.classList.toggle('avall',!en[0].isIntersecting)}).observe(cap);
var suau=!(window.matchMedia&&matchMedia('(prefers-reduced-motion:reduce)').matches);
var am=D.querySelector('.amunt');
if(am){am.hidden=false;am.addEventListener('click',function(){
window.scrollTo({top:0,behavior:suau?'smooth':'auto'})})}
D.addEventListener('change',function(e){
if(e.target.name!=='f')return;
var g=D.getElementById('mems'),b=D.querySelector('.barra');
var y=g.getBoundingClientRect().top-(b?b.offsetHeight:0)-6;
if(y<0)window.scrollBy(0,y)});
})();
"""


def e(s):
    return html.escape(str(s), quote=True)


def key(m):
    g = re.search(r"/(?:CR|CC|VEF|MMD)_(\d+)_", m.get("img", ""))
    return m["src"] + ":" + (g.group(1) if g else m["url"])


def iso_from(generated):
    dd, mm, yy = generated.strip().split("/")
    return "%s-%s-%s" % (yy, mm.zfill(2), dd.zfill(2))


def parts(iso):
    y, m, d = int(iso[0:4]), int(iso[5:7]), int(iso[8:10])
    return m, d, datetime.date(y, m, d).weekday()


def long_date(iso):
    """'dilluns, 14 de desembre'"""
    m, d, wd = parts(iso)
    mes = MESOS[m - 1]
    return "%s, %d %s%s" % (DIES[wd], d, "d'" if mes[0] in "aeiou" else "de ", mes)


def short_date(iso):
    """'diumenge 13'"""
    m, d, wd = parts(iso)
    return "%s %d" % (DIES[wd], d)


def page(d, mode, cur, days, older=None, newer=None):
    """Una pàgina sencera.

    d: {"generated", "subtitle", "memes": [...]} amb els mems ja triats i ordenats.
    mode: 'app' (index.html), 'arxiu' (arxiu/*.html) o 'drive' (autònom, sense navegació).
    cur: dia de la pàgina (AAAA-MM-DD). days: dies de la tira; el primer és el d'index.html.
    older, newer: dies del davant i del darrere a l'arxiu, per als botons del final.
    """
    pre = {"app": "", "arxiu": "../", "drive": None}[mode]
    memes = d.get("memes") or []

    def href(iso):
        if days and iso == days[0]:
            return pre if pre else "./"
        return "%sarxiu/%s.html" % (pre, iso)

    o = ['<!DOCTYPE html>\n<html lang="ca"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width,initial-scale=1">',
         '<title>Mems — %s</title>' % e(d["generated"]),
         '<meta name="color-scheme" content="dark light">'
         '<meta name="theme-color" content="#12101a" media="(prefers-color-scheme:dark)">'
         '<meta name="theme-color" content="#fbf5f8" media="(prefers-color-scheme:light)">']
    if pre is not None:
        o.append('<link rel="manifest" href="%smanifest.webmanifest">'
                 '<link rel="icon" href="%sicon-v2-192.png">'
                 '<link rel="apple-touch-icon" href="%sicon-v2-192.png">' % (pre, pre, pre))
    o.append('<link rel="preconnect" href="https://fonts.googleapis.com">'
             '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
             '<link rel="preconnect" href="https://statics.memondo.com">'
             '<link rel="stylesheet" href="%s">' % e(FONTS))
    o.append('<script>' + JS_CAP + '</script>')
    o.append('<style>' + CSS + '</style></head><body>' + DEFS + '<div class="w">')

    # capçalera: la bafarada amb les ulleres de broma, el dia i la tira de dies
    o.append('<header class="cap"><div class="bafarada"><span class="forma"></span>'
             '<svg class="broma" aria-hidden="true"><use href="#broma"/></svg>'
             '<svg class="esp e1" aria-hidden="true"><use href="#esp"/></svg>'
             '<svg class="esp e2" aria-hidden="true"><use href="#esp"/></svg>'
             '<h1>Mems</h1><p class="dia">%s</p></div>' % e(long_date(cur)))
    if d.get("subtitle"):
        o.append('<p class="sub">%s</p>' % e(d["subtitle"]))
    if pre is not None and days:
        o.append('<nav class="dies" aria-label="Dies">')
        last = None
        for iso in days:
            m, dd, wd = parts(iso)
            if last is not None and m != last:
                o.append('<span class="mes">%s</span>' % MESOS_ABR[m - 1])
            last = m
            o.append('<a%s href="%s" data-d="%s" aria-label="%s"><small>%s</small><b>%d</b></a>'
                     % (' class="on" aria-current="page"' if iso == cur else "", href(iso), iso,
                        e(long_date(iso)), DIES_ABR[wd], dd))
        o.append('</nav>')
    o.append('</header>')

    # filtre per web
    count = {}
    for m in memes:
        count[m["src"]] = count.get(m["src"], 0) + 1
    if len(count) > 1:
        o.append('<div class="barra"><div class="filtres" role="radiogroup" aria-label="Webs">'
                 '<label class="tots"><input type="radio" name="f" value="" checked>Tots <i>%d</i></label>'
                 % len(memes))
        for s in N:
            if s in count:
                o.append('<label class="%s"><input type="radio" name="f" value="%s">%s <i>%d</i></label>'
                         % (s, s, N[s], count[s]))
        o.append('</div></div>')

    # mems
    o.append('<main class="g" id="mems">')
    for i, m in enumerate(memes):
        rank, votes = m.get("rank", ""), m.get("votes", "")
        o.append('<a class="c %s" href="%s"><div class="im"><img src="%s"%s alt=""></div><div class="peu">'
                 % (e(m["src"]), e(m["url"]), e(m["img"]),
                    ' fetchpriority="high"' if i == 0 else ' loading="lazy" decoding="async"' if i > 1 else ""))
        if rank not in ("", None):
            o.append('<span class="n%s" title="Posició al top del dia">%s</span>'
                     % (" u" if str(rank) == "1" else "", e(rank)))
        o.append('<p class="f"><b>%s</b>%s</p><h2>%s</h2></div></a>'
                 % (N[m["src"]],
                    '<i title="Vots">%s</i>' % e(votes) if votes not in ("", None) else "",
                    e(m["title"])))
    if not memes:
        o.append('<p class="buit">Avui no hi ha mems nous.</p>')
    o.append('</main>')

    molt = d.get("moltbook")
    if molt and molt.get("posts"):
        o.append('<section class="molt"><h2>%s</h2><div class="m">' % e(molt.get("title", "Moltbook")))
        for p in molt["posts"]:
            o.append('<a class="p" href="%s"><b>%s</b><h3>%s</h3><p>%s</p><i>%s</i></a>'
                     % (e(p["url"]), e(p.get("tag", "")), e(p.get("title", "")), e(p.get("text", "")),
                        e(p.get("stats", ""))))
        o.append('</div></section>')

    # final: cap al dia d'abans o el de després
    o.append('<section class="fi"><div class="fi-c"><svg aria-hidden="true"><use href="#broma"/></svg><div>'
             '<p class="fi-t">%s</p>'
             '<p class="fi-s">Cada matí a les 6 n\'arriben de nous.</p></div></div>'
             % ("Ja els has vist tots" if memes else "Torna-hi demà"))
    if pre is not None and (older or newer):
        o.append('<nav class="salt" aria-label="Altres dies">')
        if older:
            o.append('<a class="bt pr" href="%s">&larr; %s</a>' % (href(older), e(short_date(older).capitalize())))
        if newer:
            o.append('<a class="bt" href="%s">%s &rarr;</a>' % (href(newer), e(short_date(newer).capitalize())))
        o.append('</nav>')
    o.append('</section>')

    o.append('<footer>Fonts: <a href="https://www.cuantarazon.com/top/dia">Cuánta Razón</a> · '
             '<a href="https://www.cuantocabron.com/top/dia">Cuánto Cabrón</a> · '
             '<a href="https://www.vistoenlasredes.com/top/dia">Visto en las Redes</a> · '
             '<a href="https://www.memedeportes.com/top/dia">MemeDeportes</a><br>'
             'Rànquings «top del dia» de cada web, sense els mems que ja van sortir els dies anteriors. '
             'Es genera automàticament cada dia a les 06:00. Actualitzat: %s.</footer></div>' % e(d["generated"]))
    o.append('<button class="amunt" type="button" aria-label="Torna a dalt" hidden>'
             '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7" fill="none" '
             'stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
             '</button>')
    o.append('<script>' + JS + '</script></body></html>')
    return "".join(o)


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def day_path(iso, ext):
    return os.path.join(ROOT, "arxiu", iso + ext)


def load_day(iso):
    if not os.path.exists(day_path(iso, ".json")):
        return None
    with open(day_path(iso, ".json"), encoding="utf-8") as f:
        return json.load(f)


def archive_days():
    """Dies de l'arxiu, del més nou al més vell."""
    names = set()
    for f in glob.glob(os.path.join(ROOT, "arxiu", "*.html")) + glob.glob(os.path.join(ROOT, "arxiu", "*.json")):
        name = os.path.basename(f).rsplit(".", 1)[0]
        if re.match(r"^\d{4}-\d{2}-\d{2}$", name):
            names.add(name)
    return sorted(names, reverse=True)


def render_all(index_day):
    """Escriu index.html i totes les pàgines de l'arxiu que tenen les dades desades."""
    archive = archive_days()
    days = [index_day] + [iso for iso in archive if iso != index_day][:STRIP_DAYS]
    done = 0
    for i, iso in enumerate(archive):
        d = load_day(iso)
        if d is None:
            continue
        older = archive[i + 1] if i + 1 < len(archive) else None
        newer = archive[i - 1] if i > 0 else None
        write(day_path(iso, ".html"), page(d, "arxiu", iso, days, older, newer))
        if iso == index_day:
            write(os.path.join(ROOT, "index.html"), page(d, "app", iso, days, older, newer))
        done += 1
    return done


def restyle():
    with_data = [iso for iso in archive_days() if os.path.exists(day_path(iso, ".json"))]
    if not with_data:
        sys.exit("No hi ha cap dia amb dades a arxiu/*.json")
    print("OK restyle · %d pàgines refetes · index.html = %s" % (render_all(with_data[0]), with_data[0]))


def main():
    if len(sys.argv) != 2:
        sys.exit("Ús: python3 build.py /ruta/a/data.json  |  python3 build.py --restyle")
    if sys.argv[1] == "--restyle":
        return restyle()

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
    day = {"generated": d["generated"], "subtitle": d.get("subtitle", ""), "memes": mixed}
    write(day_path(today, ".json"), json.dumps(day, ensure_ascii=False, indent=1) + "\n")
    for iso in archive_days()[KEEP_ARCHIVE:]:
        for ext in (".html", ".json"):
            if os.path.exists(day_path(iso, ext)):
                os.remove(day_path(iso, ext))
    render_all(today)

    drive = "%s/recull-mems-%s.html" % (DRIVE_DIR, today)
    write(drive, page(day, "drive", today, []))

    seen[today] = sorted(used)
    seen = {k: seen[k] for k in sorted(seen)[-KEEP_SEEN_DAYS:]}
    json.dump(seen, open(seen_path, "w", encoding="utf-8"), indent=0)

    print("OK %s · %d mems %s · %d descartats per repetits · fitxer Drive: %s (%d bytes)"
          % (today, len(mixed), {s: len(v) for s, v in by_site.items()}, skipped,
             drive, os.path.getsize(drive)))


if __name__ == "__main__":
    main()
