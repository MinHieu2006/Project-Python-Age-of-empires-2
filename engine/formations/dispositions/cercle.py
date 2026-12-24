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

import math
from ..geometrie import repere_vers_carte

def emplacements(n, centre, cap, espacement, rayon=None, ouverture=360, phase=0.0, **options):
    """Renvoie n emplacements (x, y, "tous") sur un cercle ou un arc de cercle."""
    if n <= 0:
        return []
    if ouverture <= 0:
        raise ValueError("ouverture doit être > 0 (en degrés)")

    # --- 1. Les angles ---------------------------------------------------
    # Angle de chaque unité, mesuré depuis l'avant (0 = droit devant, positif
    # = vers la gauche). `pas` = angle entre deux voisines.
    if n == 1:
        pas = None
        angles = [0.0]
    elif ouverture >= 360:
        # Cercle complet : n angles réguliers. On ne répète pas le dernier
        # point sur le premier (sinon deux unités au même endroit).
        pas = 2 * math.pi / n
        angles = [i * pas for i in range(n)]
    else:
        # Arc : la première unité est à un bout, la dernière à l'autre, et
        # l'arc est centré sur l'avant (de -ouverture/2 à +ouverture/2).
        ouverture_rad = math.radians(ouverture)
        pas = ouverture_rad / (n - 1)
        angles = [-ouverture_rad / 2 + i * pas for i in range(n)]

    # --- 2. Le rayon -----------------------------------------------------
    # Le plus petit rayon où deux voisines ne se touchent pas. La distance
    # entre deux voisines est la corde 2 * R * sin(pas / 2) ; on la veut égale
    # à `espacement`. Une seule unité : on la met au centre.
    if rayon is None:
        rayon = 0.0 if pas is None else espacement / (2 * math.sin(pas / 2))

    # --- 3. Les points dans le repère local ------------------------------
    # (avant, cote) = (R cos, R sin). `phase` fait tourner tout le cercle.
    locaux = [(rayon * math.cos(a + phase), rayon * math.sin(a + phase)) for a in angles]

    # --- 4. Conversion vers la carte et rôle -----------------------------
    return [(x, y, "tous") for x, y in repere_vers_carte(locaux, centre, cap)]