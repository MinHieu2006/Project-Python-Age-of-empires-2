"""
coin.py : formation en pointe de flèche (V), la pointe vers le cap.

BUT
    Romains : MARCHE EN POINTE. Légionnaires en pointe devant, trébuchets
    derrière : formation d'approche quand l'ennemi vient de face. Faiblesse :
    la cavalerie parthe (vitesse 1.35 à 1.44 contre 1.06) peut contourner et
    atteindre les trébuchets. L'IA doit passer en anneau avant.
    Parthes : pointe de charge des cataphractaires sur un trébuchet.

OPTIONS
    angle   ouverture du V en degrés (défaut 60)

RÔLES RENVOYÉS : "pointe" (les unités devant) et "arriere" (celles derrière,
par exemple les trébuchets), pour que la Formation y place les bonnes unités.
"""

import math
from ..geometrie import repere_vers_carte

def emplacements(n, centre, cap, espacement, angle=90, nb_arriere=0, espacement_arriere=None, **options):
    """Renvoie n emplacements (x, y, role) : un V ("pointe") et une rangée derrière ("arriere")."""
    if n <= 0:
        return []

    nb_arriere = max(0, min(nb_arriere, n))
    nb_pointe = n - nb_arriere
    esp_arriere = espacement if espacement_arriere is None else espacement_arriere

    # --- 1. Le V (repère local) ------------------------------------------
    # La pointe est en (0, 0). Les bras partent vers l'arrière et vers les
    # côtés, avec un demi-angle `demi` par rapport à l'axe. L'unité i est à
    # j = (i + 1) // 2 pas de la pointe, en alternant bras droit / bras gauche.
    # Deux voisines d'un même bras sont à exactement `espacement` ; en dessous
    # de 60 degrés, les premières unités des deux bras se toucheraient.
    demi = math.radians(max(angle, 60)) / 2
    pointe = []
    for i in range(nb_pointe):
        j = (i + 1) // 2
        cote_signe = 0 if i == 0 else (1 if i % 2 == 1 else -1)
        pointe.append((-j * espacement * math.cos(demi), cote_signe * j * espacement * math.sin(demi)))

    # --- 2. La rangée arrière --------------------------------------------
    # Une rangée centrée sur l'axe, derrière le point le plus reculé du V,
    # à une distance au moins égale aux deux espacements (pas de chevauchement).
    profondeur = max((-a for a, _ in pointe), default=0.0)
    ecart = max(espacement, esp_arriere)
    arriere = [(-(profondeur + ecart), (k - (nb_arriere - 1) / 2) * esp_arriere) for k in range(nb_arriere)]

    # --- 3. Recentrage sur le barycentre de TOUS les points --------------
    tous = pointe + arriere
    moy_avant = sum(a for a, _ in tous) / n
    moy_cote = sum(c for _, c in tous) / n
    tous = [(a - moy_avant, c - moy_cote) for a, c in tous]

    # --- 4. Conversion vers la carte et rôles ----------------------------
    cartes = repere_vers_carte(tous, centre, cap)
    roles = ["pointe"] * nb_pointe + ["arriere"] * nb_arriere
    return [(x, y, role) for (x, y), role in zip(cartes, roles)]