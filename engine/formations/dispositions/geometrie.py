"""
geometrie.py : boîte à outils de calcul PARTAGÉE par toutes les dispositions.

Plusieurs dispositions ont besoin des mêmes calculs (tourner des points
selon le cap, fabriquer un réseau hexagonal, assigner les unités aux
emplacements). Les écrire ici évite de les copier dans chaque fichier,
et on peut les tester séparément.

Ce fichier ne connaît pas les formations : ce sont juste des fonctions
mathématiques. Il ne déplace rien.
"""

import math
from itertools import groupby

# Distance entre deux rangs du réseau hexagonal, en fraction de l'espacement :
# avec ce pas, une unité est à exactement `espacement` de ses 6 voisines.
HAUTEUR_RANG_HEXA = math.sqrt(3) / 2


def repere_vers_carte(points_locaux, centre, cap):
    """Convertit des points du repère local vers la carte.

    points_locaux : liste de (avant, cote), relatifs au centre de la formation.
    centre        : (x, y) du centre de la formation sur la carte.
    cap           : angle en radians vers lequel regarde la formation.
    Renvoie       : liste de (x, y) sur la carte (rotation de `cap` puis translation).

    Ça permet à chaque disposition de raisonner simplement ("la ligne est à
    2 tuiles devant le centre") sans jamais écrire de cos/sin.

    Vecteur "avant" = (cos cap, sin cap) ; vecteur "cote" = (-sin cap, cos cap),
    c'est-à-dire l'avant tourné d'un quart de tour vers la gauche.
    """
    c, s = math.cos(cap), math.sin(cap)    # calculés une seule fois pour tous les points
    cx, cy = centre
    return [(cx + avant * c - cote * s, cy + avant * s + cote * c)
            for avant, cote in points_locaux]


def reseau_hexagonal(rangs, colonnes, espacement):
    """Génère un bloc rectangulaire de points en QUINCONCE (empilement hexagonal).

    Chaque rang est décalé d'un demi-espacement par rapport au précédent.
    Renvoie une liste de (avant, cote) centrée sur (0, 0).

    INDISPENSABLE pour le mur de boucliers : le légionnaire n'a son armure
    renforcée que s'il a >= 4 voisins à 0.42 ou moins. Mesuré : une ligne ou
    une grille carrée donne 0 légionnaire protégé, le quinconce à 0.41 en
    protège 75 à 85 %.

    Les rangs sont espacés de espacement * sqrt(3) / 2 : ainsi les voisins du
    rang d'à côté sont eux aussi à exactement `espacement`. Les points sont
    rendus rang par rang, de l'avant vers l'arrière, et de droite à gauche
    (cote croissant) dans chaque rang.
    """
    if rangs <= 0 or colonnes <= 0:
        return []
    points = [_point_hexa(r, k, espacement) for r in range(rangs) for k in range(colonnes)]
    # On recentre sur (0, 0) (le décalage des rangs impairs déplace le milieu)
    # et on inverse "avant" pour que le rang 0 soit devant.
    moy_avant = sum(a for a, _ in points) / len(points)
    moy_cote = sum(c for _, c in points) / len(points)
    return [(moy_avant - a, c - moy_cote) for a, c in points]


def _point_hexa(r, k, espacement):
    """Point (avant, cote) du réseau hexagonal au rang r et à la colonne k,
    non centré. Les rangs impairs sont décalés d'un demi-espacement."""
    return r * espacement * HAUTEUR_RANG_HEXA, (k + 0.5 * (r % 2)) * espacement


def disque_hexagonal(nb_points, espacement, rayon_trou=0.0):
    """Les `nb_points` points du réseau hexagonal les plus proches du centre,
    en excluant un trou central de rayon `rayon_trou`.

    Sert à l'anneau (cercle creux autour des trébuchets) : on découpe le
    réseau hexagonal au lieu de dessiner des cercles concentriques, car la
    courbure des cercles écarte les unités au-delà de 0.42 et fait perdre
    tout le mur de boucliers (mesuré : 0 protégé en cercles concentriques).

    Un point est gardé si sa distance au centre est >= rayon_trou.
    Le réseau est centré sur un point (le centre lui-même si rayon_trou = 0).
    """
    if nb_points <= 0:
        return []
    # Rayon à couvrir : chaque point occupe une aire espacement² * sqrt(3)/2,
    # donc il faut pi * (R² - trou²) >= nb_points * aire. On ajoute 2 espacements
    # de marge pour compenser les bords irréguliers du réseau.
    pas_rang = espacement * HAUTEUR_RANG_HEXA
    aire_point = espacement * pas_rang
    rayon = math.sqrt(nb_points * aire_point / math.pi + rayon_trou ** 2) + 2 * espacement

    n_rangs = math.ceil(rayon / pas_rang)
    n_cols = math.ceil(rayon / espacement) + 1
    candidats = []
    for r in range(-n_rangs, n_rangs + 1):
        for k in range(-n_cols, n_cols + 1):
            avant, cote = _point_hexa(r, k, espacement)
            distance = math.hypot(avant, cote)
            if rayon_trou <= distance <= rayon:
                candidats.append((distance, avant, cote))
    # Tri par distance puis par angle : les points à même distance forment une
    # "couche" du réseau, rangée dans l'ordre du tour.
    candidats.sort(key=lambda p: (round(p[0], 9), math.atan2(p[2], p[1])))

    # On prend les couches complètes. Dans la dernière couche (incomplète), on
    # répartit les points régulièrement sur le tour : les prendre dans l'ordre
    # les mettrait tous du même côté et décentrerait l'anneau.
    points = []
    for _, couche in groupby(candidats, key=lambda p: round(p[0], 9)):
        couche = list(couche)
        manque = nb_points - len(points)
        if len(couche) <= manque:
            points.extend(couche)
        else:
            points.extend(couche[t * len(couche) // manque] for t in range(manque))
            break
    return [(avant, cote) for _, avant, cote in points]


def assigner(unites, emplacements, role_de=None):
    """Associe chaque unité à un emplacement.

    unites       : liste d'unités.
    emplacements : liste de (x, y, role) renvoyée par une disposition.
    role_de      : fonction unité -> role (ex. trébuchet -> "centre").
                   Si None, tous les rôles sont "tous".
    Renvoie      : liste de (unite, (x, y)).

    Règle : par rôle d'abord, puis chaque unité prend l'emplacement libre le
    plus proche (glouton). Assigner dans l'ordre de la liste ferait se croiser
    les unités et les bloquerait entre elles.

    Détail de l'algorithme, pour chaque rôle :
      1. glouton global : on trie tous les couples (unité, emplacement) par
         distance et on prend toujours le plus court encore libre ;
      2. amélioration par échanges : tant qu'échanger les emplacements de deux
         unités diminue la somme des distances parcourues, on échange.
    Si deux trajets se croisent, les échanger raccourcit strictement le total
    (inégalité triangulaire) : à la fin de l'étape 2, plus aucune paire de
    trajets ne se croise. Chaque échange fait baisser la somme : la boucle
    termine. (Attention : avec les distances AU CARRÉ ce n'est pas vrai, des
    croisements peuvent rester.)

    Les unités sans emplacement de leur rôle prennent ensuite les emplacements
    restants, tous rôles confondus. S'il y a plus d'unités que d'emplacements,
    les unités en trop n'apparaissent pas dans le résultat.
    Coût : O(n² log n) pour n unités (n = 60 : environ 3600 couples).
    """
    # On travaille sur des indices : deux emplacements identiques restent distincts.
    paires = []
    unites_prises, places_prises = set(), set()

    def ajouter(groupe, places):
        for i, j in _assigner_groupe(unites, emplacements, groupe, places):
            paires.append((i, j))
            unites_prises.add(i)
            places_prises.add(j)

    if role_de is not None:
        role_unite = [role_de(u) for u in unites]                  # un seul appel par unité
        for role in dict.fromkeys(e[2] for e in emplacements):     # rôles sans doublon, dans l'ordre
            ajouter([i for i in range(len(unites)) if role_unite[i] == role],
                    [j for j, e in enumerate(emplacements) if e[2] == role])

    ajouter([i for i in range(len(unites)) if i not in unites_prises],
            [j for j in range(len(emplacements)) if j not in places_prises])
    return [(unites[i], (emplacements[j][0], emplacements[j][1])) for i, j in paires]


def _assigner_groupe(unites, emplacements, indices_unites, indices_places):
    """Glouton global puis échanges (voir assigner).

    Renvoie une liste de (indice unité, indice emplacement).
    """
    if not indices_unites or not indices_places:
        return []

    # d[a][b] = distance de la a-ième unité du groupe à son b-ième emplacement,
    # calculée une seule fois : sert au tri du glouton puis aux échanges.
    d = [[unites[i].distance_to_coords(emplacements[j][0], emplacements[j][1])
          for j in indices_places]
         for i in indices_unites]

    # 1. Glouton global : on prend toujours le couple libre le plus court
    couples = sorted((d[a][b], a, b) for a in range(len(d)) for b in range(len(d[a])))
    place = {}               # a -> b
    prises = set()
    for _, a, b in couples:
        if a not in place and b not in prises:
            place[a] = b
            prises.add(b)

    # 2. Échanges qui diminuent la somme des distances (supprime les croisements)
    servies = list(place)
    ameliore = True
    while ameliore:
        ameliore = False
        for x in range(len(servies)):
            a = servies[x]
            da = d[a]
            for y in range(x + 1, len(servies)):
                c = servies[y]
                ba, bc = place[a], place[c]
                if da[bc] + d[c][ba] < da[ba] + d[c][bc] - 1e-9:
                    place[a], place[c] = bc, ba
                    ameliore = True

    return [(indices_unites[a], indices_places[b]) for a, b in place.items()]


def espacement_minimal(unites):
    """2 x le plus grand `unit_collision_radius` du groupe.

    En dessous, les unités se chevauchent et le moteur de déplacement les
    repousse en permanence. Exemple : légionnaires seuls = 0.40, avec un
    trébuchet (rayon 0.5) = 1.0.
    """
    return 2 * max((u.unit_collision_radius for u in unites), default=0.0)


def barycentre(unites):
    """Position moyenne (x, y) des unités : le centre naturel d'une formation.

    Renvoie None si la liste est vide (formation détruite).
    """
    if not unites:
        return None
    n = len(unites)
    return (sum(u.x for u in unites) / n, sum(u.y for u in unites) / n)


def cap_vers(depart, arrivee):
    """Angle en radians de `depart` vers `arrivee` (les deux sont des (x, y))."""
    return math.atan2(arrivee[1] - depart[1], arrivee[0] - depart[0])


def ecart_angulaire(a, b):
    """Écart absolu entre deux caps, entre 0 et pi (le tour est refermé)."""
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def point_a_distance(centre, distance, vers):
    """Le point situé à `distance` de `centre`, dans la direction de `vers`.

    Sert à borner un point : rapprocher un poste trop lointain, repousser un
    poste trop proche, reculer en ligne droite. `vers` est un (x, y).
    """
    return repere_vers_carte([(distance, 0.0)], centre, cap_vers(centre, vers))[0]
