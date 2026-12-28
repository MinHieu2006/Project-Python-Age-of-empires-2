"""Lecture du terrain, commune aux deux généraux.

Ces fonctions ne donnent aucun ordre : elles répondent à des questions de géométrie.
Crassus s'en sert pour boucher les trous, Surena pour les trouver.
"""

import math

from engine.formations.geometrie import cap_vers

SECTEURS = 16                     # on découpe le tour des trébuchets en 16 directions


def angle_secteur(k):
    return k * 2 * math.pi / SECTEURS - math.pi


def secteur(angle):
    return round((angle + math.pi) / (2 * math.pi / SECTEURS)) % SECTEURS


def vers_angle(origine, angle, distance):
    return origine[0] + distance * math.cos(angle), origine[1] + distance * math.sin(angle)


def sur_la_carte(point, engine, marge=2.0):
    return (min(max(point[0], marge), engine.map_width - marge),
            min(max(point[1], marge), engine.map_height - marge))


def paquets(unites, ecart=3.0):
    """Regroupe les unités : deux voisines à moins de `ecart` sont du même paquet."""
    restantes, groupes = list(unites), []
    while restantes:
        paquet = [restantes.pop()]
        for u in paquet:          # la liste s'allonge pendant qu'on la parcourt
            voisines = [v for v in restantes if u.distance(v) <= ecart]
            paquet += voisines
            restantes = [v for v in restantes if v not in voisines]
        groupes.append(paquet)
    return groupes


def bloqueurs(depart, arrivee, unites, largeur=0.9):
    """Combien d'unités barrent le chemin en ligne droite."""
    dx, dy = arrivee[0] - depart[0], arrivee[1] - depart[1]
    longueur2 = dx * dx + dy * dy or 1e-9
    compte = 0
    for u in unites:
        s = ((u.x - depart[0]) * dx + (u.y - depart[1]) * dy) / longueur2
        compte += 0 <= s <= 1 and u.distance_to_coords(depart[0] + s * dx, depart[1] + s * dy) <= largeur
    return compte


def couverture(centre, gardes):
    """Nombre de gardes dans chaque secteur, entre 1 et 8 tuiles du centre : 0 = un trou."""
    compte = [0] * SECTEURS
    for u in gardes:
        if 1.0 <= u.distance_to_coords(*centre) <= 8.0:
            compte[secteur(cap_vers(centre, (u.x, u.y)))] += 1
    return compte


def menaces(centre, ennemis, poids_de):
    """Danger de chaque secteur : plus l'ennemi est fort et proche, plus il compte.
    Il déborde pour moitié sur les secteurs voisins."""
    poids = [0.0] * SECTEURS
    for e in ennemis:
        k = secteur(cap_vers(centre, (e.x, e.y)))
        valeur = poids_de(e) / max(3.0, e.distance_to_coords(*centre))
        for voisin, part in ((k, 1.0), (k - 1, 0.5), ((k + 1) % SECTEURS, 0.5)):
            poids[voisin] += part * valeur
    return poids
