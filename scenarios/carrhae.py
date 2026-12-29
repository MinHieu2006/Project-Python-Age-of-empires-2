"""La bataille de Carrhae, avec ou sans affichage.

>>> from scenarios.carrhae import Carrhae
>>> resultat = Carrhae("Crassus", "Surena", headless=True)
>>> resultat.winner, resultat.final_state["castle_hp"], resultat.timelog[-1]

On peut régler une IA : "Crassus:SORTIES=3".
"""
import importlib
import random
from ast import literal_eval
from collections import namedtuple

from engine.game_engine import GameEngine
from engine.units.cavalry_archer import Cavalry_Archer
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet

PAS = 0.1                         # secondes par pas
# petit décalage au départ : chaque bataille est différente
JEU_DEPART = 0.09

LIMITE = 300.0           # temps maximum de la bataille
VAINQUEURS = {"ROMANS_WIN": "ROMAN", "PARTHIANS_WIN": "PARTHIAN"}

Resultat = namedtuple("Resultat", "winner final_state timelog")


def charger(ia, camp):
    """Crée l'IA à partir de son nom."""
    if not isinstance(ia, str):
        return ia
    nom, _, reglages = ia.partition(":")
    options = dict(r.split("=") for r in reglages.split(",") if r)
    classe = getattr(importlib.import_module(f"ai.{camp}.{nom}"), nom)
    return classe(**{cle: literal_eval(valeur) for cle, valeur in options.items()})


def photo(engine):
    """Ce qui reste de chaque côté, à cet instant."""
    romains, parthes = engine.get_alive_units("ROMAN"), engine.get_alive_units("PARTHIAN")
    archers = sum(isinstance(u, Cavalry_Archer) for u in parthes)
    return {
        "time": round(engine.current_time, 1),
        "state": engine.state,
        "legionaries": sum(isinstance(u, Legionary) for u in romains),
        "trebuchets": sum(isinstance(u, Trebuchet) for u in romains),
        "cataphracts": len(parthes) - archers,
        "cavalry_archers": archers,
        "castle_hp": engine.castle.hp,
    }


def Carrhae(roman_ai, parthian_ai, n_legionaries=60, n_cataphracts=10, n_cavalry_archers=10, n_trebuchets=3,
            roman_start_position="W", map_size=(120, 120), headless=False, speed=1.0, seed=None):
    """Joue une bataille et renvoie son résultat."""
    romain, parthe = charger(roman_ai, "roman"), charger(parthian_ai, "parthian")
    # créer la bataille
    engine = GameEngine(time_limit=LIMITE, map_size=map_size)
    engine.setup_scenario(n_legionaries, n_trebuchets, n_cataphracts, n_cavalry_archers, roman_start_position, seed)
    # décaler un peu chaque unité
    alea = random.Random(seed)
    for unite in engine.romans + engine.parthians:
        unite.x += alea.uniform(-JEU_DEPART, JEU_DEPART)
        unite.y += alea.uniform(-JEU_DEPART, JEU_DEPART)
    timelog = [photo(engine)]

    def avancer():
        """Fait jouer les deux IA, puis le moteur."""
        for general in (parthe, romain):
            if general is not None:         # None = pas d'IA pour ce camp
                general.decide(engine)
        engine.step(PAS)
        # une photo par seconde
        if engine.current_time >= timelog[-1]["time"] + 1.0 or engine.state != "RUNNING":
            timelog.append(photo(engine))

    if headless:
        while engine.state == "RUNNING":
            avancer()
    else:
        from tests.visu_IA import afficher      # pygame seulement si on affiche
        afficher(engine, parthe, romain, avancer, speed)

    # bilan de la bataille
    final = photo(engine)
    final["journals"] = {"ROMAN": getattr(romain, "journal", []), "PARTHIAN": getattr(parthe, "journal", [])}
    return Resultat(VAINQUEURS.get(engine.state), final, timelog)
