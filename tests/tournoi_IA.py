"""100 batailles sans affichage, pour l'équilibrage."""
import random
from collections import Counter

from engine.game_engine import GameEngine
from engine.units.trebuchet import Trebuchet
from ai.parthian.BEDLAMSurena import BEDLAMSurena
from ai.roman.BEDLAMCrassus import BEDLAMCrassus

N = 100
PAS = 0.1

resultats = Counter()
for graine in range(N):
    engine = GameEngine(time_limit=300)
    engine.setup_scenario()

    alea = random.Random(graine)
    for unite in engine.romans:
        if isinstance(unite, Trebuchet):
            unite.rng = alea

    generaux = [BEDLAMSurena(), BEDLAMCrassus()]
    while engine.state == "RUNNING":
        for general in generaux:
            general.decide(engine)
        engine.step(PAS)

    resultats[engine.state] += 1
    print(f"Bataille {graine + 1}/{N} : {engine.state} en {engine.current_time:.0f} s")

for etat in ["ROMANS_WIN", "PARTHIANS_WIN", "DRAW"]:
    print(f"{etat} : {100 * resultats[etat] / N:.0f} %")
