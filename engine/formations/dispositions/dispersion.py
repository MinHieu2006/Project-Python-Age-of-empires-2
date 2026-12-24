"""
dispersion.py : unités éparpillées dans une zone, sans se toucher.

BUT
    Parthes : LEURRE. Les légionnaires de BEDLAM chassent chacun l'ennemi le
    plus proche, ce qui disloque leur formation et supprime leur mur de
    boucliers. À tester en simulation contre un Crassus plus malin.
    Sert aussi à écarter un groupe tassé qui se bloque lui-même.

ALÉATOIRE
    Les positions sont tirées au hasard. On NE PREND JAMAIS le module `random`
    global : on utilise le générateur `rng` passé en option (celui du moteur,
    engine.rng). Même graine = même bataille, ce qui permet de rejouer un
    résultat surprenant.

OPTIONS
    rayon  rayon de la zone (défaut : selon n et espacement)
    rng    random.Random du moteur

RÔLES RENVOYÉS : "tous"
"""

import math

ESSAIS_PAR_POINT = 50       # tirages avant de décider que la zone est trop petite


def emplacements(n, centre, cap, espacement, rayon=None, rng=None, **options):
    """Renvoie n emplacements (x, y, "tous") au hasard dans un disque, à >= espacement les uns des autres."""
    if n <= 0:
        return []
    if rng is None:
        raise ValueError("dispersion.emplacements : il faut passer rng=engine.Random()")

    # --- 1. Taille de la zone --------------------------------------------
    # Par défaut, chaque unité dispose d'environ 3 * espacement² de surface :
    # assez large pour que le tirage aboutisse vite.
    if rayon is None:
        rayon = espacement * math.sqrt(3 * n / math.pi)

    # --- 2. Tirage point par point ---------------------------------------
    # On tire un point au hasard dans le disque et on ne le garde que s'il est
    # à au moins `espacement` de tous les précédents. Si 50 tirages échouent,
    # la zone est trop serrée : on l'agrandit un peu et on recommence.
    points = []
    while len(points) < n:
        for _ in range(ESSAIS_PAR_POINT):
            r = rayon * math.sqrt(rng.random())      # sqrt : répartition uniforme sur la surface
            angle = 2 * math.pi * rng.random()
            p = (r * math.cos(angle), r * math.sin(angle))
            if all(math.dist(p, q) >= espacement for q in points):
                points.append(p)
                break
        else:
            rayon *= 1.1

    # --- 3. Placement autour du centre et rôle ---------------------------
    cx, cy = centre
    return [(cx + x, cy + y, "tous") for x, y in points]