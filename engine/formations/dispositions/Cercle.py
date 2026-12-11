"""
cercle.py : unités réparties sur un cercle (complet ou partiel) autour d'un point.

BUT
    Parthes : c'est la disposition la plus utile.
      - CERCLE TOURNANT : les archers à cheval se placent à ~7 tuiles de
        l'ennemi (leur portée est 8) et le cercle tourne lentement
        (option `phase`, augmentée à chaque tick par la Formation). Ils
        contournent ainsi l'ennemi en permanence.
      - DEMI-CERCLE (ouverture=180) : encerclement partiel, un côté ouvert vers
        le château ou la retraite.
      - ANNEAU DE GARDE autour du château (rayon < 11 : sous ses flèches).
    Le point central est le `centre` de la formation ; si l'IA veut tourner
    autour d'une unité, la Formation met à jour le centre à chaque tick.

NE PAS CONFONDRE avec anneau.py : ici une seule couche d'unités, pas de mur de
boucliers (une courbe ferait perdre le mur de toute façon).

OPTIONS
    rayon     rayon du cercle ; None = le plus petit qui évite les chevauchements
    ouverture angle couvert en degrés (360 = complet, 180 = demi-cercle)
    phase     rotation en radians (cercle tournant)

RÔLES RENVOYÉS : "tous"
"""
from asyncio.windows_events import NULL

def emplacements(n, centre, cap, espacement, rayon=None, ouverture=360, phase=0.0, **options):
    return NULL  # TODO