"""
geometrie.py : boîte à outils de calcul PARTAGÉE par toutes les dispositions.

Plusieurs dispositions ont besoin des mêmes calculs (tourner des points
selon le cap, fabriquer un réseau hexagonal, assigner les unités aux
emplacements). Les écrire ici évite de les copier dans chaque fichier,
et on peut les tester séparément.

Ce fichier ne connaît pas les formations : ce sont juste des fonctions
mathématiques. Il ne déplace rien.
"""


from asyncio.windows_events import NULL


def repere_vers_carte(points_locaux, centre, cap):
    """Convertit des points du repère local vers la carte.

    points_locaux : liste de (avant, cote), relatifs au centre de la formation.
    centre        : (x, y) du centre de la formation sur la carte.
    cap           : angle en radians vers lequel regarde la formation.
    Renvoie       : liste de (x, y) sur la carte (rotation de `cap` puis translation).

    Ça permet à chaque disposition de raisonner simplement ("la ligne est à
    2 tuiles devant le centre") sans jamais écrire de cos/sin.
    """
    return NULL  # TODO


def reseau_hexagonal(rangs, colonnes, espacement):
    """Génère un bloc rectangulaire de points en QUINCONCE (empilement hexagonal).

    Chaque rang est décalé d'un demi-espacement par rapport au précédent.
    Renvoie une liste de (avant, cote) centrée sur (0, 0).

    INDISPENSABLE pour le mur de boucliers : le légionnaire n'a son armure
    renforcée que s'il a >= 4 voisins à 0.42 ou moins. Mesuré : une ligne ou
    une grille carrée donne 0 légionnaire protégé, le quinconce à 0.41 en
    protège 75 à 85 %.
    """
    return NULL  # TODO


def disque_hexagonal(nb_points, espacement, rayon_trou=0.0):
    """Les `nb_points` points du réseau hexagonal les plus proches du centre,
    en excluant un trou central de rayon `rayon_trou`.

    Sert à l'anneau (cercle creux autour des trébuchets) : on découpe le
    réseau hexagonal au lieu de dessiner des cercles concentriques, car la
    courbure des cercles écarte les unités au-delà de 0.42 et fait perdre
    tout le mur de boucliers (mesuré : 0 protégé en cercles concentriques).
    """
    return NULL  # TODO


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
    """
    return NULL  # TODO


def espacement_minimal(unites):
    """2 x le plus grand `unit_collision_radius` du groupe.

    En dessous, les unités se chevauchent et le moteur de déplacement les
    repousse en permanence. Exemple : légionnaires seuls = 0.40, avec un
    trébuchet (rayon 0.5) = 1.0.
    """
    return NULL  # TODO


def barycentre(unites):
    """Position moyenne (x, y) des unités : le centre naturel d'une formation."""
    return NULL  # TODO


def cap_vers(depart, arrivee):
    """Angle en radians de `depart` vers `arrivee` (les deux sont des (x, y))."""
    return NULL  # TODO