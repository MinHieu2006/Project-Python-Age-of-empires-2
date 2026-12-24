"""
colonne.py : unités les unes derrière les autres, sur peu de largeur.

BUT
    Se DÉPLACER de façon ordonnée. Utilisée par les deux camps pour les longs
    trajets. Elle est peu protectrice (très exposée sur les flancs) : l'IA doit
    passer à une autre disposition (ligne, bloc, anneau...) dès qu'une menace
    approche.

OPTIONS
    largeur nombre d'unités de front (défaut 2)

RÔLES RENVOYÉS : "tous"
"""

from ..geometrie import repere_vers_carte

def emplacements(n, centre, cap, espacement, largeur=2, **options):
    if n <= 0:
        return []

    # --- 1. Largeur de la colonne ----------------------------------------
    # On ne peut pas avoir plus d'unités de front que d'unités.
    largeur = max(1, min(largeur, n))

    # --- 2. Les points, rang par rang (repère local) ---------------------
    # Rang 0 devant, les suivants derrière. Chaque rang a `largeur` unités,
    # sauf le dernier qui prend ce qui reste ; on le centre sur la colonne.
    points = []                           # liste de (avant, cote)
    restant = n
    rang = 0
    while restant > 0:
        m = min(largeur, restant)         # unités dans CE rang
        restant -= m
        premiere = (largeur - m) / 2      # centre un rang plus court
        for k in range(m):
            points.append((-rang * espacement, (premiere + k) * espacement))
        rang += 1

    # --- 3. Recentrage sur le barycentre ---------------------------------
    moy_avant = sum(a for a, _ in points) / n
    moy_cote = sum(c for _, c in points) / n
    points = [(a - moy_avant, c - moy_cote) for a, c in points]

    # --- 4. Conversion vers la carte et rôle -----------------------------
    return [(x, y, "tous") for x, y in repere_vers_carte(points, centre, cap)]
