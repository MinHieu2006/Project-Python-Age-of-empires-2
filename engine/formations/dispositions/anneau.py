"""
anneau.py : cercle CREUX de légionnaires autour des trébuchets (l'orbis).

BUT
    Romains : protéger les 3 trébuchets de tous les côtés quand la cavalerie
    parthe encercle. Les trébuchets se déploient et tirent AU CENTRE (portée
    16, ils tirent par-dessus), et peuvent rester hors de portée du château
    (11) puisqu'ils l'outrangent.

CONSTRUCTION
    On découpe le réseau hexagonal (geometrie.disque_hexagonal) en excluant un
    trou central de rayon ~1.25 (3 trébuchets de rayon 0.5), au lieu de poser
    des cercles concentriques. Mesuré : cercles concentriques = 0 légionnaire
    protégé ; disque hexagonal troué = jusqu'à 85 %.

TAILLE
    Résultats mesurés (trou de 1.25) : 40 légionnaires -> 40 % protégés,
    44 -> 56 %, 48 -> 75 %, 52 -> 84 %. En dessous de ~50 l'anneau est trop
    mince. Le nombre de gardes est donc un PARAMÈTRE : on garde le reste des 60
    en RÉSERVE hors de l'anneau (contre-charge des cataphractaires). La bonne
    valeur se règle en simulation (tests/stats_IA.py).

DEUX MODES
    en marche   : le centre avance, à la vitesse des trébuchets (0.8)
    en position : Formation.figer(True) pendant le déploiement (11 s) et le tir

RÔLES RENVOYÉS : "mur" (légionnaires) et "centre" (trébuchets), via role_de.

OPTIONS
    rayon_trou  rayon du trou central (défaut 1.25)
"""

import math
from ..geometrie import disque_hexagonal, repere_vers_carte


def emplacements(n, centre, cap, espacement, nb_centre=3, espacement_centre=1.1, rayon_trou=None, rayon_unite_centre=0.5, rayon_unite_mur=0.2, **options):
    """Renvoie n emplacements : un anneau de "mur" autour de nb_centre emplacements "centre"."""
    if n <= 0:
        return []
    nb_centre = max(0, min(nb_centre, n))
    nb_mur = n - nb_centre

    # --- 1. Les unités du centre ---------------------
    # 1 unité : au milieu. k >= 2 : sommets d'un polygone dont le côté vaut
    # `espacement_centre`, soit un rayon  espacement_centre / (2 sin(pi / k)).
    if nb_centre <= 1:
        rayon_polygone = 0.0
    else:
        rayon_polygone = espacement_centre / (2 * math.sin(math.pi / nb_centre))
    locaux_centre = [(rayon_polygone * math.cos(2 * math.pi * i / nb_centre), rayon_polygone * math.sin(2 * math.pi * i / nb_centre)) for i in range(nb_centre)]

    # --- 2. Le trou au milieu de l'anneau --------------------------------
    # Assez grand pour qu'un légionnaire du mur ne touche aucune unité du
    # centre : polygone + rayon d'une unité du centre + rayon d'une unité du mur.
    if rayon_trou is None:
        if nb_centre == 0:
            rayon_trou = 0.0
        else:
            rayon_trou = rayon_polygone + rayon_unite_centre + rayon_unite_mur + 0.02

    # --- 3. Le mur : réseau hexagonal découpé en anneau ------------------
    locaux_mur = disque_hexagonal(nb_mur, espacement, rayon_trou)

    # --- 4. Conversion vers la carte et rôles ----------------------------
    mur = repere_vers_carte(locaux_mur, centre, cap)
    milieu = repere_vers_carte(locaux_centre, centre, cap)
    return ([(x, y, "mur") for x, y in mur] + [(x, y, "centre") for x, y in milieu])