# Mems

Web app del recull diari de mems. Una tasca programada de Claude la regenera cada dia a les 06:00:
escriu `data.json` amb els candidats del dia i executa `python3 build.py data.json`, que treu els
repetits (`seen.json`), escriu `index.html` i en desa una còpia a `arxiu/`.

Cada dia de l'arxiu té dos fitxers: `arxiu/AAAA-MM-DD.json` (les dades) i `arxiu/AAAA-MM-DD.html`
(la pàgina). `build.py` refà totes les pàgines cada vegada, perquè la tira de dies estigui al dia.

El disseny (CSS, SVG i JS) és dins de `build.py`. Després de tocar-lo, `python3 build.py --restyle`
l'aplica a totes les pàgines sense tocar `seen.json`.
