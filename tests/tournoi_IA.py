"""100 batailles sans affichage, pour l'équilibrage.

Les batailles sont indépendantes, donc réparties sur tous les coeurs.
"""
import random
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from ai.parthian.Surena import Surena
from ai.roman.Crassus import Crassus
from engine.game_engine import GameEngine
from engine.units.trebuchet import Trebuchet
from ai.parthian.BEDLAMSurena import BEDLAMSurena
from ai.roman.BEDLAMCrassus import BEDLAMCrassus

N = 100
PAS = 0.1


def bataille(graine):
    engine = GameEngine(time_limit=300)
    engine.setup_scenario()

    alea = random.Random(graine)
    for unite in engine.romans:
        if isinstance(unite, Trebuchet):
            unite.rng = alea

    generaux = [Surena(), Crassus()]
    while engine.state == "RUNNING":
        for general in generaux:
            general.decide(engine)
        engine.step(PAS)

    return engine.state, engine.current_time

if __name__ == "__main__":
    resultats = Counter()
    with ProcessPoolExecutor() as pool:
        for graine, (etat, duree) in enumerate(pool.map(bataille, range(N))):
            resultats[etat] += 1
            print(f"Bataille {graine + 1}/{N} : {etat} en {duree:.0f} s")

    for etat in ["ROMANS_WIN", "PARTHIANS_WIN", "DRAW"]:
        print(f"{etat} : {100 * resultats[etat] / N:.0f} %")
