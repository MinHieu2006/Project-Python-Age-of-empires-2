"""Général romain "Crassus".

Ce que doit faire le général Romain (au minimum) selon le cours selon la section 74 :
- maintenir les trébuchets derrière l'infanterie principale ;
- déployer un large écran pour empêcher les cataphractaires d'atteindre directement le siège ;
- former des groupes compacts lorsque la menace immédiate est constituée par une pluie de flèches ;
- disperser ces groupes à l'approche des cataphractaires ;
- bloquer les axes de passage probables de la cavalerie plutôt que de poursuivre des cavaliers isolés ;
- battre en retraite tout en préservant la géométrie relative de la formation ;
- sacrifier des légionnaires placés en périphérie si cela permet de préserver les trébuchets ;

Le général ne déplace rien lui-même : il remplit seulement
unit.destination (où aller) et unit.target (qui attaquer).
Le moteur (GameEngine) se charge ensuite de faire avancer les unités.

GRANDES LIGNES
    1. les trébuchets visent un POSTE DE TIR à 14 tuiles du château :
       hors de portée du château (11), dans leur portée à eux (16) ;
    2. les légionnaires occupent deux zones calculées autour des trébuchets :
       un ÉCRAN devant (là où vient la cavalerie) et un
       ANNEAU de garde autour. "assigner" répartit les hommes sans croisement,
       donc les plus avancés deviennent naturellement l'écran ;
    3. l'ESPACEMENT de ces deux zones change selon la menace : serré (mur de
       boucliers) sous les flèches, écarté dès qu'un cataphractaire approche
       (pour ne pas donner de cible groupée à son dégât de piétinement).
"""

import math

from engine.formations.dispositions.geometrie import (
    assigner, barycentre, cap_vers, repere_vers_carte, reseau_hexagonal, disque_hexagonal,
)
from engine.units.Elite_Cataphract import Elite_Cataphract
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet


class Crassus:

    nom = "Crassus"

    PERIODE = 0.5                 # le général réfléchit toutes les 0.5 s
    DISTANCE_TIR = 14.0           # distance château -> poste de tir des trébuchets
    ECART_TREBUCHETS = 3.0        # écart latéral entre deux trébuchets au poste de tir
    DISTANCE_ECRAN = 6.0          # l'écran se tient à 6 tuiles devant les trébuchets
    RANGS_ECRAN = 3               # épaisseur de l'écran (3 rangs en quinconce)
    PART_ECRAN = 50               # % des légionnaires prévus pour l'écran
    RAYON_GARDE = 4.0             # trou central de l'anneau de garde (laisse la place aux trébuchets)
    ESPACEMENT_SERRE = 0.41       # <= 0.42 : mur de boucliers (+6 d'armure perforante)
    ESPACEMENT_DISPERSE = 0.90    # > 0.75 : deux voisins ne sont plus piétinés ensemble
    DISTANCE_DISPERSION = 12.0    # on se disperse si un cataphractaire est à moins de 12
    PORTEE_ENGAGEMENT = 2.0       # un légionnaire ne frappe que ce qui est à portée de bras

    def __init__(self):
        self.prochaine_decision = 0.0
        self.journal = []
        self.dernier_plan = None

    def decide(self, engine):
        t = engine.current_time
        if t < self.prochaine_decision:
            return
        self.prochaine_decision = t + self.PERIODE

        romains = engine.get_alive_units("ROMAN")
        trebuchets = [u for u in romains if isinstance(u, Trebuchet)]
        legionnaires = [u for u in romains if isinstance(u, Legionary)]
        chateau = engine.castle
        if not trebuchets or chateau is None or not chateau.is_alive():
            return

        self._gerer_trebuchets(trebuchets, chateau, t)
        self._gerer_legionnaires(legionnaires, trebuchets, engine.get_alive_units("PARTHIAN"), chateau)

    def _postes_de_tir(self, trebuchets, chateau):
        """Un point par trébuchet, alignés face au château à DISTANCE_TIR de lui."""
        cap = cap_vers((chateau.x, chateau.y), barycentre(trebuchets))   # château -> armée romaine
        centre = repere_vers_carte([(self.DISTANCE_TIR, 0.0)], (chateau.x, chateau.y), cap)[0]
        n = len(trebuchets)
        cotes = [(0.0, (i - (n - 1) / 2.0) * self.ECART_TREBUCHETS) for i in range(n)]
        return repere_vers_carte(cotes, centre, cap)

    def _gerer_trebuchets(self, trebuchets, chateau, t):
        postes = [(x, y, "tous") for x, y in self._postes_de_tir(trebuchets, chateau)]
        for treb, poste in assigner(trebuchets, postes):
            if treb.is_transitioning():      # repli/déploiement en cours (11 s) : on ne touche à rien
                continue

            if treb.is_in_range(chateau):    # à portée : on se plante là et on tire
                treb.destination = None
                treb.target = chateau
                if treb.is_packed():
                    treb.unpack(t)
                continue

            if treb.is_unpacked():           # trop loin et déployé : il faut se replier pour bouger
                treb.pack(t)
            else:
                treb.destination = poste
                treb.target = chateau

    def _espacement(self, ennemis, centre):
        for e in ennemis:
            if isinstance(e, Elite_Cataphract) and math.dist((e.x, e.y), centre) < self.DISTANCE_DISPERSION:
                return self.ESPACEMENT_DISPERSE
        return self.ESPACEMENT_SERRE

    def _gerer_legionnaires(self, legionnaires, trebuchets, ennemis, chateau):
        if not legionnaires:
            return

        centre = barycentre(trebuchets)
        cap = cap_vers(centre, (chateau.x, chateau.y))
        espacement = self._espacement(ennemis, centre)

        # Écran : un certain nombre de légionnaires devant les trébuchets.
        n_ecran = max(1, len(legionnaires) * self.PART_ECRAN // 100)
        colonnes = math.ceil(n_ecran / self.RANGS_ECRAN)
        poste_ecran = repere_vers_carte([(self.DISTANCE_ECRAN, 0.0)], centre, cap)[0]
        emplacements = [(x, y, "tous") for x, y in
                        repere_vers_carte(reseau_hexagonal(self.RANGS_ECRAN, colonnes, espacement),
                                          poste_ecran, cap)]

        # Garde : le reste en anneau autour des trébuchets (trou central = leur place).
        n_garde = len(legionnaires) - n_ecran
        emplacements += [(x, y, "tous") for x, y in
                         repere_vers_carte(disque_hexagonal(n_garde, espacement, self.RAYON_GARDE),
                                           centre, cap)]

        for legionnaire, point in assigner(legionnaires, emplacements):
            legionnaire.destination = point
            # On ne poursuit personne : on frappe seulement ce qui vient à portée de bras.
            a_portee = [e for e in ennemis if legionnaire.distance(e) <= self.PORTEE_ENGAGEMENT]
            legionnaire.target = min(a_portee, key=legionnaire.distance) if a_portee else None

        self._noter(f"ecran {n_ecran} + garde {n_garde}, espacement {espacement}")

    def _noter(self, plan):
        """Une ligne de journal par changement de plan."""
        if plan != self.dernier_plan:
            self.dernier_plan = plan
            self.journal.append(plan)
