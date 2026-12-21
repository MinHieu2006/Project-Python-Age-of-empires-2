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
    2. les légionnaires se répartissent en TROIS zones calculées autour des
       trébuchets, toutes jetées dans le même sac d'emplacements : "assigner"
       donne à chacun le plus proche, donc les rôles se distribuent tout seuls
       et les trous se rebouchent au tick suivant :
         CHASSE   des pelotons qui marchent sur les archers menaçants ;
         ÉCRAN    un bloc en travers de la route des cataphractaires ;
         RÉSERVE  le reste autour des trébuchets ;
    3. l'ESPACEMENT change selon la menace : serré (mur de boucliers) sous les
       flèches, écarté dès qu'un cataphractaire approche (pour ne pas donner
       de cible groupée à son dégât de piétinement).
"""

import math

from engine.formations.dispositions.geometrie import (
    assigner, barycentre, cap_vers, repere_vers_carte, reseau_hexagonal, disque_hexagonal,
)
from engine.units.cavalry_archer import Cavalry_Archer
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
    PART_ECRAN = 50               # % des légionnaires restants prévus pour l'écran
    RAYON_GARDE = 4.0             # trou central de la réserve (laisse la place aux trébuchets)
    DISTANCE_MENACE = 10.0        # archer à moins de 10 d'un trébuchet (portée 8 + marge) : on le chasse
    TAILLE_PELOTON = 6            # légionnaires par peloton de chasse (pair : 2 rangs)
    PORTEE_CHATEAU = 12.0         # portée du château (11) + 1 de marge : aucun poste là-dedans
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

    def _hors_portee_chateau(self, point, chateau):
        if math.dist(point, (chateau.x, chateau.y)) >= self.PORTEE_CHATEAU:
            return point
        cap = cap_vers((chateau.x, chateau.y), point)
        return repere_vers_carte([(self.PORTEE_CHATEAU, 0.0)], (chateau.x, chateau.y), cap)[0]

    def _sous_laisse(self, point, centre):
        if math.dist(point, centre) <= self.DISTANCE_MENACE:
            return point
        return repere_vers_carte([(self.DISTANCE_MENACE, 0.0)], centre, cap_vers(centre, point))[0]

    def _archers_menacants(self, ennemis, trebuchets, nb_max):
        centre = barycentre(trebuchets)
        menacants = [e for e in ennemis
                     if isinstance(e, Cavalry_Archer)
                     and min(e.distance(t) for t in trebuchets) <= self.DISTANCE_MENACE]
        menacants.sort(key=lambda a: math.dist((a.x, a.y), centre))
        return menacants[:nb_max]

    def _gerer_legionnaires(self, legionnaires, trebuchets, ennemis, chateau):
        if not legionnaires:
            return

        centre = barycentre(trebuchets)
        cap = cap_vers(centre, (chateau.x, chateau.y))

        cataphractaires = [e for e in ennemis if isinstance(e, Elite_Cataphract)]
        # Les cataphractes assez près pour que la charge soit la menace du moment.
        charge = [k for k in cataphractaires
                  if math.dist((k.x, k.y), centre) < self.DISTANCE_DISPERSION]
        espacement = self.ESPACEMENT_DISPERSE if charge else self.ESPACEMENT_SERRE

        n_ecran = max(1, len(legionnaires) * self.PART_ECRAN // 100)

        # 1. CHASSE : un peloton marche sur chaque archer menaçant pour le faire
        # décrocher, avec ce qui reste une fois l'écran garni.
        nb_pelotons = (len(legionnaires) - n_ecran) // (2 * self.TAILLE_PELOTON)
        emplacements = []
        for archer in self._archers_menacants(ennemis, trebuchets, nb_pelotons):
            ancre = self._sous_laisse((archer.x, archer.y), centre)
            # Peloton toujours serré : un groupe qui avance sous les flèches a
            # besoin de son mur de boucliers, même quand le reste est dispersé.
            bloc = reseau_hexagonal(2, self.TAILLE_PELOTON // 2, self.ESPACEMENT_SERRE)
            emplacements += [(x, y, "tous") for x, y in
                             repere_vers_carte(bloc, ancre, cap_vers(centre, ancre))]
        n_chasse = len(emplacements)

        # 2. ÉCRAN : bloc en travers de la route des cataphractes.
        colonnes = math.ceil(n_ecran / self.RANGS_ECRAN)
        cap_ecran = cap_vers(centre, barycentre(cataphractaires)) if cataphractaires else cap
        poste_ecran = repere_vers_carte([(self.DISTANCE_ECRAN, 0.0)], centre, cap_ecran)[0]
        poste_ecran = self._hors_portee_chateau(poste_ecran, chateau)
        emplacements += [(x, y, "tous") for x, y in
                         repere_vers_carte(reseau_hexagonal(self.RANGS_ECRAN, colonnes, espacement),
                                           poste_ecran, cap_ecran)]

        # 3. RÉSERVE : le reste autour des trébuchets, pour intercepter au contact
        # les cataphractes qui auraient percé l'écran.
        n_reserve = max(0, len(legionnaires) - n_chasse - n_ecran)
        emplacements += [(x, y, "tous") for x, y in
                         repere_vers_carte(disque_hexagonal(n_reserve, espacement, self.RAYON_GARDE),
                                           centre, cap)]

        for legionnaire, point in assigner(legionnaires, emplacements):
            legionnaire.destination = point
            # On ne poursuit personne : on frappe seulement ce qui vient à portée de bras.
            a_portee = [e for e in ennemis if legionnaire.distance(e) <= self.PORTEE_ENGAGEMENT]
            legionnaire.target = min(a_portee, key=legionnaire.distance) if a_portee else None

        self._noter(f"chasse {n_chasse} + ecran {n_ecran} + reserve {n_reserve}, "
                    f"espacement {espacement}")

    def _noter(self, plan):
        """Une ligne de journal par changement de plan."""
        if plan != self.dernier_plan:
            self.dernier_plan = plan
            self.journal.append(plan)
