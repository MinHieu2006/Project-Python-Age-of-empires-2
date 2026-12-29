"""Batailles sans affichage, pour comparer et équilibrer les IA.

py -m tests.tournoi_IA                              (tous les duels, 100 batailles chacun)
py -m tests.tournoi_IA -n 20 Crassus/Surena         (un duel précis)
py -m tests.tournoi_IA Crassus:SORTIES=3/Surena
py -m tests.tournoi_IA --effectifs 60 20 20 3       (légionnaires, cataphractes, archers, trébuchets)
py -m tests.tournoi_IA --departs                    (les 8 points de départ à tour de rôle)

La même graine rejoue la même bataille.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

from scenarios.carrhae import Carrhae

# points de départ des Romains
DEPARTS = ("W", "E", "N", "S", "NW", "NE", "SW", "SE")


def bataille(duel, graine, effectifs=(60, 10, 10, 3), depart="W"):
    """Joue une bataille et renvoie son état final."""
    romain, parthe = duel.split("/")
    legionnaires, cataphractes, archers, trebuchets = effectifs
    return Carrhae(romain, parthe, legionnaires, cataphractes, archers, trebuchets, depart,
                   headless=True, seed=graine).final_state


def tournoi(duels, n=100, effectifs=(60, 10, 10, 3), departs=("W",)):
    """Joue n batailles par duel, en parallèle."""
    with ProcessPoolExecutor() as pool:
        en_cours = {duel: [pool.submit(bataille, duel, g, effectifs, departs[g % len(departs)])
                           for g in range(n)] for duel in duels}
        return {duel: [f.result() for f in futurs] for duel, futurs in en_cours.items()}


def resume(duel, resultats):
    """Résumé d'un duel : victoires et moyennes."""
    n = len(resultats)
    etats = Counter(r["state"] for r in resultats)
    moyenne = {cle: sum(r[cle] for r in resultats) / n
               for cle in ("time", "legionaries", "trebuchets", "cataphracts", "cavalry_archers", "castle_hp")}
    return (f"{duel:<34} Romains {100 * etats['ROMANS_WIN'] / n:3.0f} %  "
            f"Parthes {100 * etats['PARTHIANS_WIN'] / n:3.0f} %  nuls {100 * etats['DRAW'] / n:3.0f} %  | "
            "{time:.0f} s, restent {legionaries:.0f} leg {trebuchets:.1f} treb {cataphracts:.0f} cata "
            "{cavalry_archers:.0f} archers, chateau {castle_hp:.0f}".format(**moyenne))


if __name__ == "__main__":
    # lire les options de la commande
    lecteur = argparse.ArgumentParser()
    lecteur.add_argument("duels", nargs="*", metavar="Romain/Parthe",
                         default=[f"{r}/{p}" for r in ("Crassus", "BEDLAMCrassus")
                                  for p in ("Surena", "BEDLAMSurena")])
    lecteur.add_argument("-n", type=int, default=100)
    lecteur.add_argument("--effectifs", type=int, nargs=4, default=(60, 10, 10, 3))
    lecteur.add_argument("--departs", action="store_true")
    args = lecteur.parse_args()
    # jouer puis afficher les résultats
    bilan = tournoi(args.duels, args.n, args.effectifs, DEPARTS if args.departs else ("W",))
    for duel, resultats in bilan.items():
        print(resume(duel, resultats))
