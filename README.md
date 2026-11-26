# Mems

Web app del recull diari de mems. Una tasca programada de Claude la regenera cada dia a les 06:00:
escriu `data.json` amb els candidats del dia i executa `python3 build.py data.json`, que treu els
repetits (`seen.json`), escriu `index.html` i en desa una còpia a `arxiu/`.
