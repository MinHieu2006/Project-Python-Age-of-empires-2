"""
engine.formations : le contrôle de groupe (formations).

POURQUOI CE PACKAGE EXISTE
    Le sujet demande que le simulateur permette à une IA de donner des ordres
    à un GROUPE d'unités ("forme un cercle", "avance en ligne", "bloque le
    passage", "écarte-toi", "change de formation", "scinde", "fusionne").
    Ce package est la couche qui traduit ces ordres de groupe en ordres
    individuels (une `destination` par unité).

LES 3 COUCHES :
    1. DISPOSITION (le dossier dispositions ou se trouve chaque disposition)
       Le dossier contient des fonctions pures qui calculent OÙ chaque unité doit se tenir.
       Elle ne déplace personne et ne connaît ni les unités ni le temps.
    2. FORMATION (formation.py)
       Ce que les IA utilisent. Il garde ses unités, sa disposition, son centre.
       À chaque tick il demande les emplacements à la disposition, assigne
       chaque unité à un emplacement et écrit `unite.destination`.
       Le moteur de déplacement exécute ensuite ces destinations.
    3. IA (Surena, Crassus)
       Le général décide QUOI faire (quelle disposition, vers où) et le dit
       à la Formation. Il ne place jamais les unités une par une.

    Chaîne complète d'un tick :
        IA  ->  Formation.update()  ->  unite.destination  ->  moteur de déplacement

FICHIERS
    formation.py     la classe Formation (les ordres de groupe)
    geometrie.py     outils de calcul partagés (repère, réseau hexagonal, assignation)
    dispositions/    un fichier par disposition (ligne, cercle, bloc...)

CONVENTIONS COMMUNES (A RESPECTER PARTOUT)
    - Positions en tuiles, (x, y) en flottants.
    - Le CAP est un angle en radians : 0 = vers +x. C'est la direction vers
      laquelle la formation "regarde" (son avant).
    - Repère local d'une disposition : (avant, cote). "avant" suit le cap,
      "cote" est perpendiculaire (positif = à gauche). geometrie.py convertit.
    - Une disposition renvoie une liste de (x, y, role). Role = "tous" pour
      les formations simples, ou "mur", "centre", "pointe"... pour les mixtes.
    - L'ESPACEMENT ne doit jamais descendre sous 2 x le plus grand rayon de
      collision des unités, sinon le moteur de déplacement les repousse sans fin.
"""
from .dispositions import (
    ligne, colonne, cercle, ecran, dispersion, bloc, coin, anneau,
)

# Registre : nom de la disposition -> sa fonction `emplacements`.
# Ajouter une disposition = créer son fichier + ajouter une ligne ici.
DISPOSITIONS = {
    "ligne": ligne.emplacements,
    "colonne": colonne.emplacements,
    "cercle": cercle.emplacements,
    "ecran": ecran.emplacements,
    "dispersion": dispersion.emplacements,
    "bloc": bloc.emplacements,
    "coin": coin.emplacements,
    "anneau": anneau.emplacements,
}