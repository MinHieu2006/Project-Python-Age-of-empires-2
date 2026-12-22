"""
ecran.py : unités placées ENTRE une menace et une unité à protéger.

BUT
    Implémente "garde ces unités entre l'ennemi et cette unité, en bloquant le
    passage". Utilisée par les deux camps.
    Parthes : cataphractaires entre les trébuchets romains et le château.
    Romains : légionnaires entre les cavaliers et les trébuchets.

COMMENT
    Les emplacements sont alignés sur un segment PERPENDICULAIRE à la droite
    (protégé -> menace), à `distance` du protégé. La Formation recalcule tout à
    chaque tick, car la menace et le protégé bougent. Le `cap` passé est donc
    l'angle protégé -> menace (calculé par la Formation avec geometrie.cap_vers).

OPTIONS
    protege   (x, y) de l'unité ou du point protégé
    menace    (x, y) de l'ennemi à bloquer
    distance  distance entre le protégé et l'écran (défaut 3.0)

RÔLES RENVOYÉS : "tous"
"""

import math
from ..geometrie import cap_vers
from .ligne import emplacements as ligne_emplacements

def emplacements(n, centre, cap, espacement, rangs=1, quinconce=False, protege=None, menace=None, distance=3.0, **options):
    """Renvoie n emplacements (x, y, "tous") alignés en travers de la menace."""
    if n <= 0:
        return []

    # --- 1. Direction de l'écran et point central ------------------------
    # Le cap de l'écran est la direction protégé -> menace. Son centre est sur
    # cette droite, à `distance` du protégé.
    if protege is not None and menace is not None:
        cap = cap_vers(protege, menace)
        centre = (protege[0] + distance * math.cos(cap), protege[1] + distance * math.sin(cap))

    # --- 2. Quelle forme ? On délègue à ligne -----------------------------
    # On veut une ligne perpendiculaire à la menace, centrée sur le centre.
    return ligne_emplacements(n, centre, cap, espacement, rangs=rangs, quinconce=quinconce)