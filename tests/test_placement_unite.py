import os
import sys
import random

Racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, Racine)
sys.path.insert(0, os.path.join(Racine, "visualisation", "gui"))

from main_map import main
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet
from engine.formations.dispositions import cercle, ligne, bloc, colonne, ecran, anneau, coin, dispersion

if __name__ == "__main__":
    statut = sys.argv[1] if len(sys.argv) > 1 else "ligne"
    match statut:
        case "ligne":
            # ligne.emplacements renvoie une liste de (x, y, role) : une position par unité
            places = ligne.emplacements(20, centre=(10.5, 10.5), cap=0.0, espacement=0.41, rangs=1)
        case "cercle":
            # cercle.emplacements renvoie une liste de (x, y, role) : une position par unité
            places = cercle.emplacements(50, centre=(10.5, 10.5), cap=0.0, espacement=1, rayon=5.0, ouverture=360, phase=1.0)
        case "bloc":
            # bloc.emplacements renvoie une liste de (x, y, role) : une position par unité
            places = bloc.emplacements(50, centre=(10.5, 10.5), cap=0.0, espacement=0.41, rangs=5, colonnes=5)
        case "colonne":
            # colonne.emplacements renvoie une liste de (x, y, role) : une position par unité
            places = colonne.emplacements(50, centre=(10.5, 10.5), cap=0.0, espacement=0.41, largeur=5)
        case "ecran":
            # ecran.emplacements renvoie une liste de (x, y, role) : une position par unité
            places = ecran.emplacements(50, centre=(2.5, 2.5), cap=0.0, espacement=0.41, rangs=3, quinconce=True, protege=(60, 60), menace=(100, 40), distance=10.0)
        case "anneau":
            # anneau.emplacements renvoie une liste de (x, y, role) : une position par unité
            places = anneau.emplacements(50, centre=(10.5, 10.5), cap=0.0, espacement=0.41, nb_centre=3, espacement_centre=1.1, rayon_trou=1.25)
        case "coin":
            # coin.emplacements renvoie une liste de (x, y, role) : une position par unité
            places = coin.emplacements(50, centre=(10.5, 10.5), cap=0.0, espacement=0.41, angle=60, nb_arriere=20, espacement_arriere=1.1)
        case "dispersion":
            # dispersion.emplacements renvoie une liste de (x, y, role) : une position par unité
            places = dispersion.emplacements(50, centre=(10.5, 10.5), cap=0.0, espacement=0.41, rayon=5.0, rng=random)

    unites = [Legionary(x, y) for x, y, _ in places] if statut != "anneau" else [Trebuchet(x, y) if role == "centre" else Legionary(x, y) for x, y, role in places]
    main(unites=unites)