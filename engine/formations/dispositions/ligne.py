"""
ligne.py : unités côte à côte sur un ou plusieurs rangs, face au cap.

BUT
    Front large. Utilisée par les deux camps.
    Romains : ligne de bataille à 2 ou 3 rangs EN QUINCONCE pour garder le
    mur de boucliers. ATTENTION : une ligne simple (1 rang) ou 2 rangs en
    grille carrée donnent 0 légionnaire protégé (mesuré). Pour le mur, il faut
    rangs >= 2 ET quinconce=True ET espacement ~ 0.41.
    Parthes : ligne de charge, pour que les cataphractaires arrivent ensemble.

OPTIONS
    rangs     nombre de rangs (défaut 1)
    quinconce décaler un rang sur deux d'un demi-espacement (défaut False)

RÔLES RENVOYÉS : "tous"
"""

import math
from ..geometrie import repere_vers_carte, HAUTEUR_RANG_HEXA

"""Renvoie n emplacements (x, y, "tous") répartis sur `rangs` rangs.

    Principe : on place d'abord les points dans le repère LOCAL du groupe
    (avant = vers le cap, cote = à gauche), centrés sur (0, 0). Puis
    repere_vers_carte les tourne selon le cap et les pose autour du centre.
"""
def emplacements(n, centre, cap, espacement, rangs=1, quinconce=False, **options):
    if n <= 0:
        return []

    # On ne peut pas avoir plus de rangs que d'unités.
    rangs = max(1, min(rangs, n))
    # Largeur de la ligne = taille du rang le plus long. Le dernier rang
    # peut être plus court (ex. 19 unités sur 2 rangs : 10 puis 9).
    colonnes = math.ceil(n / rangs)

    # Distance entre deux rangs. En quinconce, on rapproche les rangs de
    # espacement * sqrt(3)/2 : les voisins du rang d'à côté sont alors eux
    # aussi à exactement `espacement` (condition du mur de boucliers).
    pas = espacement * HAUTEUR_RANG_HEXA if quinconce else espacement

    points = []                       # liste de (avant, cote)
    restant = n
    for r in range(rangs):
        m = min(colonnes, restant)    # unités dans CE rang
        restant -= m
        # Un rang court est centré PAR RAPPORT AUX COLONNES ENTIÈRES du
        # réseau (division entière). S'il était centré avec des décimales,
        # il sortirait du quinconce et ses unités perdraient le mur.
        premiere_colonne = (colonnes - m) // 2
        # Un rang sur deux est décalé d'un demi-espacement en quinconce.
        decalage = 0.5 if (quinconce and r % 2 == 1) else 0.0
        for k in range(m):
            avant = -r * pas # rang 0 devant, les suivants derrière
            cote = (premiere_colonne + k + decalage) * espacement
            points.append((avant, cote))

    # Recentrage : le centre de la formation est le barycentre des points.
    moy_avant = sum(a for a, _ in points) / n
    moy_cote = sum(c for _, c in points) / n
    points = [(a - moy_avant, c - moy_cote) for a, c in points]

    return [(x, y, "tous") for x, y in repere_vers_carte(points, centre, cap)]