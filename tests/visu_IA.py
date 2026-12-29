"""Bataille visuelle entre deux IA, sur la map de main_map.py.

py -m tests.visu_IA                        (IA choisies plus bas)
py -m tests.visu_IA Surena BEDLAMRomain    (IA parthe, puis IA romaine)
py -m tests.visu_IA aucun BEDLAMRomain     ("aucun" = pas d'IA pour ce camp)
"""
import os
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)
sys.path.insert(0, os.path.join(RACINE, "visualisation", "gui"))

import pygame

from main_map import main
from engine.buildings.castle import Castle
from engine.units.trebuchet import Trebuchet
from scenarios.carrhae import Carrhae

IA_PARTHE = None
IA_ROMAINE = None
PAS = 0.1                       # le moteur avance par pas de 0.1 s

derniere_trace = [-10.0]
stats = {"tirs": 0, "touches": 0, "degats": 0}

def texte_journal(general):
    """Dernière décision du général, à afficher."""
    if general is None:
        return "pas d'IA"
    journal = getattr(general, "journal", [])
    if not journal:
        return "(vide)"
    ligne = journal[-1]
    if isinstance(ligne, tuple):          # ligne de la forme (temps, texte)
        return f"{ligne[0]} s : {ligne[1]}"
    return str(ligne)


def lancer(nom_parthe=IA_PARTHE, nom_romain=IA_ROMAINE):
    """Lance une bataille affichée à l'écran."""
    parthe, romain = (None if nom == "aucun" else nom for nom in (nom_parthe, nom_romain))
    Carrhae(romain, parthe)


def afficher(engine, parthe, romain, avancer, vitesse=1.0):
    """Affiche la bataille dans la fenêtre."""
    nom_parthe, nom_romain = (type(g).__name__ if g else "aucun" for g in (parthe, romain))
    unites = engine.romans + engine.parthians   # main_map dessine cette liste
    en_retard = [0.0]                           # temps réel pas encore simulé
    police = [] 
    chateau = engine.castle

    def mise_a_jour(dt):
        """Fait avancer la bataille à chaque image."""
        en_retard[0] += dt * vitesse
        while en_retard[0] >= PAS and engine.state == "RUNNING":
            avancer()
            en_retard[0] -= PAS

         # infos des trébuchets dans la console
            for s in getattr(engine, "shots_this_tick", []):
                stats["tirs"] += 1
                stats["touches"] += int(s.hit)
                stats["degats"] += s.damage
                print(f"TIR t={s.time:.1f} {'touché' if s.hit else 'raté'} "
                      f"dégâts={s.damage} cible={type(s.target).__name__}")

            if engine.current_time - derniere_trace[0] >= 2.0:
                derniere_trace[0] = engine.current_time
                trebs = [u for u in engine.romans if isinstance(u, Trebuchet) and u.is_alive()]
                if trebs:
                    u = trebs[0]
                    c = u.target
                    print(f"t={engine.current_time:6.1f} état={u.state:10} "
                          f"cible={type(c).__name__ if c else None} "
                          f"d={u.distance_to_target(engine.castle):5.1f} "
                          f"peut_tirer={u.can_attack(engine.current_time)} "
                          f"PV={engine.castle.hp} "
                          f"(tirs={stats['tirs']} touchés={stats['touches']})")
                else:
                    print(f"t={engine.current_time:6.1f} aucun trébuchet vivant")
        
        # retirer les morts ([:] garde la même liste)
        unites[:] = [u for u in unites if u.is_alive()]

    def dessiner(screen, camera_x, camera_y, zoom):
        """Écrit les informations en haut de l'écran."""
        lignes = [
            f"Temps : {engine.current_time:.1f} s   État : {engine.state}",
            f"Parthes ({nom_parthe}) : {len(engine.get_alive_units('PARTHIAN'))} vivants   "
            f"Romains ({nom_romain}) : {len(engine.get_alive_units('ROMAN'))} vivants",
            f"Journal parthe : {texte_journal(parthe)}"[:90],
            f"Journal romain : {texte_journal(romain)}"[:90],
            f"PV chateau : {chateau.HP}"
        ]
        # police créée une seule fois
        if not police:
            police.append(pygame.font.SysFont(None, 24))
        for i, ligne in enumerate(lignes):
            screen.blit(police[0].render(ligne, True, (255, 255, 255)), (10, 10 + i * 22))

    main(unites=unites, mise_a_jour=mise_a_jour, dessiner=dessiner)


if __name__ == "__main__":
    lancer(sys.argv[1] if len(sys.argv) > 1 else IA_PARTHE,
           sys.argv[2] if len(sys.argv) > 2 else IA_ROMAINE)