import os
import sys

Racine = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, Racine)
sys.path.insert(0, os.path.join(Racine, "visualisation", "gui"))

from main_map import main
from engine.units.legionary import Legionary
from engine.formations.dispositions import ligne

if __name__ == "__main__":
    # ligne.emplacements renvoie une liste de (x, y, role) : une position par unité
    places = ligne.emplacements(20, centre=(10.5, 10.5), cap=0.0, espacement=0.41, rangs=1)

    unites = [Legionary(x, y) for x, y, _ in places]
    main(unites=unites)