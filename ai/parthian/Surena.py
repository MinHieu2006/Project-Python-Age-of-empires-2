"""Surena, le général parthe : détruire les trébuchets.

ARCHERS (deux groupes)
- tirent sur le trébuchet le moins gardé ;
- reculent quand des légionnaires approchent, pour les attirer.

CATAPHRACTAIRES (un coin)
- ATTENTE : loin des Romains, face au côté le moins gardé ;
- CHARGE  : dès qu'une brèche s'ouvre vers un trébuchet ;
- REPLI   : si la brèche se referme ou si les pertes sont trop fortes.
"""

import math

from ai.general import General
from ai.shared.analyse import SECTEURS, angle_secteur, bloqueurs, couverture, sur_la_carte, vers_angle
from ai.shared.groupe import Groupe
from engine.formations.geometrie import barycentre, cap_vers, ecart_angulaire, point_a_distance
from engine.units.cavalry_archer import Cavalry_Archer
from engine.units.trebuchet import Trebuchet


class Surena(General):

    nom = "Surena"

    # archers
    DISTANCE_TIR = 7.8            # distance au trébuchet visé (portée : 8)
    DISTANCE_RECUL = 4.5          # ils reculent si un légionnaire est plus près
    BOND = 7.0                    # distance de recul
    DISTANCE_LEURRE = 5.0         # au-delà, le légionnaire s'est laissé attirer
    LAISSE_TIR = 0.9              # écart maximum à sa place pour tirer
    GROUPE_MINIMUM = 3            # un groupe plus petit rejoint l'autre

    # cataphractaires
    DISTANCE_ATTENTE = 11.0       # distance d'attente autour des trébuchets
    DISTANCE_SURE = 6.0           # distance minimum aux légionnaires
    PORTEE_CHARGE = 22.0          # distance maximum pour charger
    SEUIL_CHARGE = 3.0            # légionnaires acceptés sur la route
    LARGEUR_BRECHE = 1.8          # largeur de la route, de chaque côté
    TOLERANCE = 2.0               # légionnaires en plus acceptés pendant la charge
    PERTES_MAX = 0.5              # part de pertes acceptée pendant une charge
    CHOC = 1.2                    # distance à laquelle le coin se disperse
    COIN_FORME = 0.7              # part du coin en place avant de charger
    DUREE_CHARGE = 30.0           # durée maximum d'une charge, en secondes
    PAUSE = 10.0                  # secondes de repos après un repli

    TOUR_CHATEAU = 5.0            # distance pour contourner le château

    def _deployer(self, engine):
        """Crée deux groupes d'archers et un coin de cataphractaires."""
        parthes = engine.get_alive_units("PARTHIAN")
        archers = Groupe([u for u in parthes if isinstance(u, Cavalry_Archer)], "ligne", frein=0.95,
                         espacement=1.0, rangs=2)
        self.archers = list(archers.scinder((len(archers) + 1) // 2))
        self.cibles = {}              # groupe d'archers -> ses cibles, par priorité
        self.lances = Groupe([u for u in parthes if not isinstance(u, Cavalry_Archer)], "coin", frein=0.95,
                             espacement=0.7)
        self.proie = None             # le trébuchet que l'on charge
        self.choc = False             # vrai dès le premier contact avec les Romains
        self.fin_pause = self.debut_charge = 0.0
        self.effectif_charge = 0      # cataphractaires au départ de la charge
        self.phase = "attente"

    def _planifier(self, engine, t):
        """Donne ses ordres à chaque groupe."""
        romains = engine.get_alive_units("ROMAN")
        trebuchets = [u for u in romains if isinstance(u, Trebuchet)]
        legionnaires = [u for u in romains if not isinstance(u, Trebuchet)]
        if not trebuchets:
            return
        self._regrouper_archers(t)
        directions = []               # directions déjà prises par un groupe
        for numero, groupe in enumerate(self.archers, 1):
            self._harceler(engine, t, f"archers {numero}", groupe, trebuchets, legionnaires, directions)
        self.lances.retirer_morts()
        if self.lances.unites:
            self._mener_lances(engine, t, trebuchets, legionnaires)

    # ---- archers ---------------------------------------------------------------

    def _regrouper_archers(self, t):
        """Fusionne les deux groupes s'il reste peu d'archers."""
        for groupe in self.archers:
            groupe.retirer_morts()
        self.archers = [g for g in self.archers if g.unites]
        if len(self.archers) == 2 and min(map(len, self.archers)) < self.GROUPE_MINIMUM:
            self.archers[0].fusionner(self.archers.pop())
            self._noter(t, "archers", "pertes : les deux groupes fusionnent")

    def _harceler(self, engine, t, sujet, groupe, trebuchets, legionnaires, directions):
        """Choisit un trébuchet, puis approche ou recule."""
        ici = groupe.position()
        centre = barycentre(trebuchets)
        # trébuchet peu gardé, abîmé et proche
        cible = min(trebuchets, key=lambda c: 2 * sum(l.distance(c) < 3.0 for l in legionnaires)
                    + c.hp / 50 + c.distance_to_coords(*ici) / 10)
        direction, poste = self._cote_le_moins_garde(engine, ici, cible, legionnaires, directions)
        directions.append(direction)

        proche = min(legionnaires, key=lambda l: l.distance_to_coords(*ici), default=None)
        distance = proche.distance_to_coords(*ici) if proche else math.inf
        # trop près : on recule en les attirant
        if distance < self.DISTANCE_RECUL:
            menace = (proche.x, proche.y)
            groupe.avancer_vers(sur_la_carte(vers_angle(ici, cap_vers(menace, ici), self.BOND), engine))
            groupe.cap = cap_vers(ici, menace)
            loin = proche.distance_to_coords(*centre)
            self._noter(t, sujet, f"leurre : attire les légionnaires à {loin:.0f} tuiles des trébuchets"
                        if loin > self.DISTANCE_LEURRE else f"recule : légionnaires à {distance:.0f} tuiles")
        else:
            groupe.avancer_vers(poste)
            groupe.cap = direction + math.pi
            self._noter(t, sujet, f"harcèle le trébuchet {self.numero(engine, cible)} par le côté le moins gardé")

        # les trébuchets d'abord, puis les légionnaires sans mur
        par_distance = sorted(legionnaires, key=lambda l: l.distance_to_coords(*ici))
        self.cibles[groupe] = ([cible] + [c for c in trebuchets if c is not cible]
                               + sorted(par_distance, key=lambda l: l.shield_wall))

    def _cote_le_moins_garde(self, engine, ici, cible, legionnaires, directions):
        """Trouve le meilleur endroit d'où tirer."""
        # éviter les légionnaires, l'autre groupe et les détours
        def cout(essai):
            angle, poste = essai
            return (sum(max(0.0, 6.0 - l.distance_to_coords(*poste)) for l in legionnaires)
                    + sum(2.5 for prise in directions if ecart_angulaire(prise, angle) < math.pi / 3)
                    + 0.12 * math.dist(ici, poste))
        # essayer 24 positions autour du trébuchet
        angles = [k * math.pi / 12 for k in range(24)]
        return min(((a, sur_la_carte(vers_angle((cible.x, cible.y), a, self.DISTANCE_TIR), engine))
                    for a in angles), key=cout)

    @staticmethod
    def numero(engine, trebuchet):
        """Numéro du trébuchet, pour le journal."""
        return [u for u in engine.romans if isinstance(u, Trebuchet)].index(trebuchet) + 1

    # ---- cataphractaires -------------------------------------------------------

    def _mener_lances(self, engine, t, trebuchets, legionnaires):
        """Choisit entre attendre, charger et se replier."""
        ici, nombre = self.lances.position(), len(self.lances)
        urgence = 1.0 - engine.castle.hp / engine.castle.max_hp
        # nombre de légionnaires sur la route
        barrage = lambda c: bloqueurs(ici, (c.x, c.y), legionnaires, self.LARGEUR_BRECHE)
        cible = min(trebuchets, key=lambda c: (barrage(c), c.distance_to_coords(*ici)))
        seuil = self.SEUIL_CHARGE

        if self.phase == "charge":
            if not self.proie.is_alive():
                self.proie = cible
            pertes = self.effectif_charge - nombre
            trop_cher = (pertes >= max(2, self.PERTES_MAX * self.effectif_charge)
                         and self.proie.hp > 0.35 * self.proie.max_hp and urgence < 0.5)
            refermee = barrage(self.proie) > seuil + self.TOLERANCE
            # tout va bien : la charge continue
            if not trop_cher and not refermee and t - self.debut_charge < self.DUREE_CHARGE:
                self._noter(t, "cataphractaires", f"charge sur le trébuchet {self.numero(engine, self.proie)}")
                return
            self.phase, self.fin_pause = "repli", t + (self.PAUSE if self.choc else 0.0)
            raison = "la brèche s'est refermée" if refermee else "charge abandonnée"
            self._noter(t, "cataphractaires", f"{raison}, {pertes} pertes : on se replie")
        elif t >= self.fin_pause:
            self.phase = "attente"
            # coin formé, brèche ouverte, cible proche : on charge
            if self.lances.part_en_place(0.7) >= self.COIN_FORME and barrage(cible) <= seuil and cible.distance_to_coords(*ici) < self.PORTEE_CHARGE:
                self.phase, self.proie, self.choc = "charge", cible, False
                self.debut_charge, self.effectif_charge = t, nombre
                self._noter(t, "cataphractaires", f"trou repéré : {barrage(cible)} légionnaires sur la route du "
                            f"trébuchet {self.numero(engine, cible)} (seuil {seuil:.0f}). Charge !")
                return
        self._attendre(engine, t, ici, trebuchets, legionnaires)

    def _attendre(self, engine, t, ici, trebuchets, legionnaires):
        """Attend loin des Romains, face au côté dégarni."""
        centre, chateau = barycentre(trebuchets), (engine.castle.x, engine.castle.y)
        gardes = couverture(centre, legionnaires)
        # côté le moins gardé, sans trop tourner autour
        k = min(range(SECTEURS), key=lambda k: gardes[k]
                + 1.5 * ecart_angulaire(angle_secteur(k), cap_vers(centre, ici)))
        distance = self.DISTANCE_ATTENTE
        poste = vers_angle(centre, angle_secteur(k), distance)
        # reculer tant que la position est dangereuse
        while distance < 25 and (math.dist(poste, chateau) < 6.0 or any(
                l.distance_to_coords(*poste) < self.DISTANCE_SURE for l in legionnaires)):
            distance += 0.6
            poste = vers_angle(centre, angle_secteur(k), distance)
        self.lances.avancer_vers(sur_la_carte(poste, engine))
        self.lances.cap = angle_secteur(k) + math.pi
        verbe = "repli" if self.phase == "repli" else "attente"
        self._noter(t, "cataphractaires", f"{verbe} face au secteur le moins couvert ({gardes[k]} légionnaires)")

    # ---- à chaque pas ----------------------------------------------------------

    def _executer(self, engine, t, dt):
        """Fait bouger, tirer et charger les groupes."""
        romains = engine.get_alive_units("ROMAN")
        for groupe in self.archers:
            groupe.update(dt)
            groupe.tirer(t, self.cibles.get(groupe, []), self.LAISSE_TIR)
        if self.phase != "charge":
            self.lances.update(dt)
            self.lances.combattre(romains, laisse=1.0)
        elif self.proie.is_alive():
            self._charger(romains, dt)
        for groupe in self.archers + [self.lances]:
            self._contourner(groupe, (engine.castle.x, engine.castle.y))

    def _contourner(self, groupe, chateau):
        """Fait le tour du château s'il barre la route."""
        for u in groupe.unites:
            if not u.destination:
                continue
            # place dans le château : on la décale dehors
            if math.dist(u.destination, chateau) < self.TOUR_CHATEAU:
                u.destination = point_a_distance(chateau, self.TOUR_CHATEAU, u.destination)
            dx, dy = u.destination[0] - u.x, u.destination[1] - u.y
            # s : point du trajet le plus proche du château
            s = ((chateau[0] - u.x) * dx + (chateau[1] - u.y) * dy) / (dx * dx + dy * dy or 1e-9)
            if 0 < s < 1 and math.dist((u.x + s * dx, u.y + s * dy), chateau) < self.TOUR_CHATEAU - 0.4:
                ici = cap_vers(chateau, (u.x, u.y))
                tour = math.remainder(cap_vers(chateau, u.destination) - ici, 2 * math.pi)
                # collée au mur : on s'écarte avant de tourner
                if math.dist((u.x, u.y), chateau) < self.TOUR_CHATEAU - 0.4:
                    tour = 0.0
                u.destination = vers_angle(chateau, ici + max(-0.7, min(0.7, tour)), self.TOUR_CHATEAU)

    def _charger(self, romains, dt):
        """Avance en coin, puis attaque le trébuchet."""
        self.lances.retirer_morts()
        self.choc = self.choc or any(u.distance(r) < self.CHOC for u in self.lances.unites for r in romains)
        # avant le choc : rester en coin
        if not self.choc:
            self.lances.avancer_vers((self.proie.x, self.proie.y))
            self.lances.update(dt)
            return
        # après le choc : tous sur le trébuchet
        for unite in self.lances.unites:
            au_contact = unite.is_in_contact(self.proie, tolerance=0.1)
            unite.target = self.proie if au_contact else min(romains, key=unite.distance)
            unite.destination = None if au_contact else (self.proie.x, self.proie.y)
        self.lances.centre = self.lances.position() or self.lances.centre
