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


from asyncio.windows_events import NULL


def emplacements(n, centre, cap, espacement, rayon_trou=1.25, **options):
    return NULL  # TODO