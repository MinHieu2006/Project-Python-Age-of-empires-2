import importlib.util
import math
import os
import random
import sys

import pytest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from engine.game_engine import GameEngine
from engine.buildings.castle import Castle
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet

# Importer engine.formations exécute son __init__.py, qui plante pour l'instant
# hors de Windows : il importe les dispositions en minuscules (fichiers en
# majuscules) et chaque disposition importe asyncio.windows_events.
# En attendant ces deux corrections, on charge Geometrie.py par son chemin.
_chemin = os.path.join(ROOT_DIR, "engine", "formations", "dispositions", "Geometrie.py")
_spec = importlib.util.spec_from_file_location("geometrie", _chemin)
geometrie = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(geometrie)


def distances_entre(points):
    return [math.dist(a, b) for i, a in enumerate(points) for b in points[i + 1:]]


# ----------------------------------------------------------------------
# repere_vers_carte / cap_vers
# ----------------------------------------------------------------------
def test_repere_cap_nul_simple_translation():
    assert geometrie.repere_vers_carte([(2.0, 1.0)], (10.0, 20.0), 0.0) == [(12.0, 21.0)]


def test_repere_cote_positif_a_gauche():
    # Face aux y croissants (cap = 90°), la gauche est vers les x décroissants
    (x, y), = geometrie.repere_vers_carte([(0.0, 1.0)], (0.0, 0.0), math.pi / 2)
    assert (x, y) == pytest.approx((-1.0, 0.0))


def test_repere_conserve_les_distances():
    points = [(0.0, 0.0), (1.0, 2.0), (-3.0, 0.5)]
    carte = geometrie.repere_vers_carte(points, (5.0, 5.0), 1.234)
    assert distances_entre(carte) == pytest.approx(distances_entre(points))


def test_cap_vers():
    assert geometrie.cap_vers((0, 0), (1, 0)) == pytest.approx(0.0)
    assert geometrie.cap_vers((0, 0), (0, 1)) == pytest.approx(math.pi / 2)
    assert geometrie.cap_vers((1, 1), (0, 1)) == pytest.approx(math.pi)


def test_cap_vers_puis_repere_pointe_vers_la_cible():
    depart, arrivee = (3.0, 4.0), (7.0, 1.0)
    cap = geometrie.cap_vers(depart, arrivee)
    (x, y), = geometrie.repere_vers_carte([(5.0, 0.0)], depart, cap)   # distance = 5
    assert (x, y) == pytest.approx(arrivee)


# ----------------------------------------------------------------------
# reseau_hexagonal
# ----------------------------------------------------------------------
def test_hexagonal_nombre_et_centrage():
    for rangs, colonnes in [(1, 5), (2, 4), (3, 3), (5, 5), (4, 7)]:
        points = geometrie.reseau_hexagonal(rangs, colonnes, 0.41)
        assert len(points) == rangs * colonnes
        assert sum(a for a, _ in points) == pytest.approx(0.0, abs=1e-9)
        assert sum(c for _, c in points) == pytest.approx(0.0, abs=1e-9)


def test_hexagonal_voisins_a_exactement_l_espacement():
    points = geometrie.reseau_hexagonal(4, 6, 0.41)
    assert min(distances_entre(points)) == pytest.approx(0.41)


def test_hexagonal_vide():
    assert geometrie.reseau_hexagonal(0, 5, 0.41) == []


# ----------------------------------------------------------------------
# disque_hexagonal
# ----------------------------------------------------------------------
def test_disque_nombre_et_trou_respecte():
    points = geometrie.disque_hexagonal(50, 0.41, rayon_trou=1.25)
    assert len(points) == 50
    assert all(math.hypot(a, c) >= 1.25 for a, c in points)


def test_disque_sans_trou_contient_le_centre_et_ses_6_voisins():
    points = geometrie.disque_hexagonal(7, 1.0)
    assert (0.0, 0.0) in points
    assert all(math.hypot(a, c) == pytest.approx(1.0) for a, c in points if (a, c) != (0.0, 0.0))


def test_disque_points_espaces():
    points = geometrie.disque_hexagonal(60, 0.41)
    assert len(points) == 60
    assert min(distances_entre(points)) == pytest.approx(0.41)


@pytest.mark.parametrize("n", [40, 44, 48, 50, 52, 60])
def test_disque_troue_reste_centre(n):
    # La dernière couche incomplète doit être répartie sur tout le tour
    points = geometrie.disque_hexagonal(n, 0.41, rayon_trou=1.25)
    assert sum(a for a, _ in points) / n == pytest.approx(0.0, abs=0.03)
    assert sum(c for _, c in points) / n == pytest.approx(0.0, abs=0.03)


def test_disque_grand_nombre_de_points():
    # La marge du rayon doit suffire même pour beaucoup de points
    assert len(geometrie.disque_hexagonal(500, 0.41, rayon_trou=3.0)) == 500


# ----------------------------------------------------------------------
# assigner
# ----------------------------------------------------------------------
def emplacements_ligne(n, x=0.0, y=0.0, ecart=1.0, role="tous"):
    return [(x + k * ecart, y, role) for k in range(n)]


def test_assigner_chaque_unite_une_place_differente():
    rng = random.Random(0)
    unites = [Legionary(rng.uniform(0, 10), 5.0) for _ in range(8)]
    paires = geometrie.assigner(unites, emplacements_ligne(8))
    assert len(paires) == 8
    assert len({id(u) for u, _ in paires}) == 8
    assert len({p for _, p in paires}) == 8


def segments_se_croisent(a, b, c, d):
    def orientation(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (orientation(a, b, c) * orientation(a, b, d) < 0
            and orientation(c, d, a) * orientation(c, d, b) < 0)


def nb_croisements(paires):
    trajets = [((u.x, u.y), p) for u, p in paires]
    return sum(segments_se_croisent(*t1, *t2)
               for i, t1 in enumerate(trajets) for t2 in trajets[i + 1:])


@pytest.mark.parametrize("graine", range(20))
def test_assigner_aucun_trajet_ne_se_croise(graine):
    # Unités éparpillées qui doivent rejoindre un bloc : cas typique d'une formation
    rng = random.Random(graine)
    unites = [Legionary(rng.uniform(0, 10), rng.uniform(0, 10)) for _ in range(20)]
    points = geometrie.repere_vers_carte(geometrie.reseau_hexagonal(4, 5, 0.41),
                                         (rng.uniform(0, 10), rng.uniform(0, 10)), rng.uniform(0, 6))
    paires = geometrie.assigner(unites, [(x, y, "tous") for x, y in points])
    assert nb_croisements(paires) == 0


def test_assigner_respecte_les_roles():
    legion = [Legionary(float(i), 0.0) for i in range(4)]
    trebs = [Trebuchet(0.0, 5.0), Trebuchet(1.0, 5.0)]
    emplacements = (emplacements_ligne(2, y=0.0, role="centre")     # près des légionnaires
                    + emplacements_ligne(4, y=5.0, role="mur"))      # près des trébuchets
    role_de = lambda u: "centre" if isinstance(u, Trebuchet) else "mur"
    places = {id(u): p for u, p in geometrie.assigner(legion + trebs, emplacements, role_de)}
    assert all(places[id(t)][1] == 0.0 for t in trebs)
    assert all(places[id(l)][1] == 5.0 for l in legion)


def test_assigner_role_manquant_prend_les_places_restantes():
    unites = [Legionary(0.0, 0.0), Legionary(1.0, 0.0)]
    emplacements = [(0.0, 1.0, "mur"), (1.0, 1.0, "pointe")]
    paires = geometrie.assigner(unites, emplacements, lambda u: "mur")
    assert sorted(p for _, p in paires) == [(0.0, 1.0), (1.0, 1.0)]


def test_assigner_plus_d_unites_que_de_places():
    unites = [Legionary(float(i), 0.0) for i in range(5)]
    assert len(geometrie.assigner(unites, emplacements_ligne(3))) == 3
    assert geometrie.assigner([], emplacements_ligne(3)) == []


def test_assigner_emplacements_identiques_restent_distincts():
    unites = [Legionary(0.0, 0.0), Legionary(1.0, 0.0)]
    place = (0.5, 0.0, "tous")
    assert len(geometrie.assigner(unites, [place, place])) == 2


# ----------------------------------------------------------------------
# espacement_minimal / barycentre
# ----------------------------------------------------------------------
def test_espacement_minimal():
    legion = [Legionary(0, 0), Legionary(1, 0)]
    assert geometrie.espacement_minimal(legion) == pytest.approx(0.40)
    assert geometrie.espacement_minimal(legion + [Trebuchet(2, 0)]) == pytest.approx(1.0)
    assert geometrie.espacement_minimal([]) == 0.0


def test_barycentre():
    unites = [Legionary(0.0, 0.0), Legionary(2.0, 0.0), Legionary(1.0, 3.0)]
    assert geometrie.barycentre(unites) == pytest.approx((1.0, 1.0))
    assert geometrie.barycentre([]) is None


# ----------------------------------------------------------------------
# Intégration avec le moteur : le quinconce donne vraiment le Shield Wall
# ----------------------------------------------------------------------
def test_quinconce_place_par_le_moteur_donne_le_shield_wall():
    engine = GameEngine()
    engine.castle = Castle(100.0, 100.0)
    points = geometrie.repere_vers_carte(geometrie.reseau_hexagonal(5, 5, 0.41), (20.0, 20.0), 0.3)
    legion = [Legionary(x, y) for x, y in points]
    engine.romans = legion + [Trebuchet(1.0, 1.0)]   # sans trébuchet, victoire parthe immédiate
    assert engine.step(0.1) == "RUNNING"
    assert sum(l.shield_wall for l in legion) == 18
