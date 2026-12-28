"""Surena, le général parthe : harceler, attirer, charger dans le trou.

Les Parthes n'ont pas à tuer soixante légionnaires : il suffit de détruire les trébuchets.

ARCHERS, deux groupes en ligne lâche
- chacun choisit le trébuchet le moins gardé et s'en approche par le côté où il y a le
  moins de légionnaires, l'autre groupe prenant une autre direction ;
- il tire à la limite de sa portée : les trébuchets d'abord, puis les légionnaires qui
  n'ont pas leur mur de boucliers ;
- dès que des légionnaires approchent, il recule. S'ils l'ont suivi loin des
  trébuchets, c'est un LEURRE : il les entraîne encore plus loin.

CATAPHRACTAIRES, en coin
- ATTENTE  hors d'atteinte, face au secteur le moins couvert ;
- CHARGE   dès que le coin est formé et que peu de légionnaires barrent la route d'un
           trébuchet. Plus le château a souffert, plus on accepte d'en trouver sur le
           chemin. Le coin reste groupé jusqu'au choc, puis chacun force le passage ;
- REPLI    si la brèche se referme, ou si la charge coûte trop cher ou dure trop :
           on reforme le coin à l'écart.
"""

import math

from ai.general import General
from ai.shared.analyse import SECTEURS, angle_secteur, bloqueurs, couverture, sur_la_carte, vers_angle
from ai.shared.groupe import Groupe
from engine.formations.geometrie import barycentre, cap_vers, ecart_angulaire
from engine.units.cavalry_archer import Cavalry_Archer
from engine.units.trebuchet import Trebuchet


class Surena(General):

    nom = "Surena"

    # archers
    DISTANCE_TIR = 7.8            # où ils se postent autour du trébuchet visé (leur portée est 8)
    DISTANCE_RECUL = 4.5          # ils reculent si un légionnaire est plus près que ça du groupe...
    BOND = 7.0                    # ... de cette distance
    DISTANCE_LEURRE = 5.0         # un légionnaire plus loin que ça des trébuchets s'est laissé attirer
    LAISSE_TIR = 0.9              # un archer tire s'il est à moins de ça de sa place
    GROUPE_MINIMUM = 3            # un groupe plus petit rejoint l'autre

    # cataphractaires
    DISTANCE_ATTENTE = 11.0       # où ils attendent, autour des trébuchets
    DISTANCE_SURE = 6.0           # ... et au moins à cette distance de tout légionnaire
    PORTEE_CHARGE = 22.0          # on ne charge pas de plus loin
    SEUIL_CHARGE = 3.0            # légionnaires acceptés sur la route
    LARGEUR_BRECHE = 1.8          # la route doit être libre sur toute la largeur du coin (de chaque côté)
    TOLERANCE = 2.0               # ... et combien de plus une fois lancés, avant de renoncer
    PERTES_MAX = 0.5              # part des cataphractaires que l'on accepte de perdre dans une charge
    CHOC = 1.2                    # le coin se disperse quand un Romain est à moins de ça
    COIN_FORME = 0.7              # part du coin qui doit être en place avant de charger
    DUREE_CHARGE = 30.0
    PAUSE = 10.0                  # temps de repos après un repli

    def _deployer(self, engine):
        parthes = engine.get_alive_units("PARTHIAN")
        archers = Groupe([u for u in parthes if isinstance(u, Cavalry_Archer)], "ligne", frein=0.95,
                         espacement=1.0, rangs=2)
        self.archers = list(archers.scinder((len(archers) + 1) // 2))
        self.cibles = {}              # groupe d'archers -> ses cibles, de la plus à la moins importante
        self.lances = Groupe([u for u in parthes if not isinstance(u, Cavalry_Archer)], "coin", frein=0.95,
                             espacement=0.7)
        self.proie = None             # le trébuchet que l'on charge
        self.choc = False             # la charge a-t-elle touché les rangs romains ?
        self.fin_pause = self.debut_charge = 0.0
        self.effectif_charge = 0
        self.phase = "attente"

    def _planifier(self, engine, t):
        romains = engine.get_alive_units("ROMAN")
        trebuchets = [u for u in romains if isinstance(u, Trebuchet)]
        legionnaires = [u for u in romains if not isinstance(u, Trebuchet)]
        if not trebuchets:
            return
        self._regrouper_archers(t)
        directions = []               # celles déjà prises par un groupe
        for numero, groupe in enumerate(self.archers, 1):
            self._harceler(engine, t, f"archers {numero}", groupe, trebuchets, legionnaires, directions)
        self.lances.retirer_morts()
        if self.lances.unites:
            self._mener_lances(engine, t, trebuchets, legionnaires)

    # ---- archers ---------------------------------------------------------------

    def _regrouper_archers(self, t):
        for groupe in self.archers:
            groupe.retirer_morts()
        self.archers = [g for g in self.archers if g.unites]
        if len(self.archers) == 2 and min(map(len, self.archers)) < self.GROUPE_MINIMUM:
            self.archers[0].fusionner(self.archers.pop())
            self._noter(t, "archers", "pertes : les deux groupes fusionnent")

    def _harceler(self, engine, t, sujet, groupe, trebuchets, legionnaires, directions):
        ici = groupe.position()
        centre = barycentre(trebuchets)
        cible = min(trebuchets, key=lambda c: 2 * sum(l.distance(c) < 3.0 for l in legionnaires)
                    + c.hp / 50 + c.distance_to_coords(*ici) / 10)
        direction, poste = self._cote_le_moins_garde(engine, ici, cible, legionnaires, directions)
        directions.append(direction)

        proche = min(legionnaires, key=lambda l: l.distance_to_coords(*ici), default=None)
        distance = proche.distance_to_coords(*ici) if proche else math.inf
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

        par_distance = sorted(legionnaires, key=lambda l: l.distance_to_coords(*ici))
        self.cibles[groupe] = ([cible] + [c for c in trebuchets if c is not cible]
                               + sorted(par_distance, key=lambda l: l.shield_wall))

    def _cote_le_moins_garde(self, engine, ici, cible, legionnaires, directions):
        def cout(essai):
            angle, poste = essai
            return (sum(max(0.0, 6.0 - l.distance_to_coords(*poste)) for l in legionnaires)
                    + sum(2.5 for prise in directions if ecart_angulaire(prise, angle) < math.pi / 3)
                    + 0.12 * math.dist(ici, poste))
        angles = [k * math.pi / 12 for k in range(24)]
        return min(((a, sur_la_carte(vers_angle((cible.x, cible.y), a, self.DISTANCE_TIR), engine))
                    for a in angles), key=cout)

    @staticmethod
    def numero(engine, trebuchet):
        return [u for u in engine.romans if isinstance(u, Trebuchet)].index(trebuchet) + 1

    # ---- cataphractaires -------------------------------------------------------

    def _mener_lances(self, engine, t, trebuchets, legionnaires):
        ici, nombre = self.lances.position(), len(self.lances)
        urgence = 1.0 - engine.castle.hp / engine.castle.max_hp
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
            if not trop_cher and not refermee and t - self.debut_charge < self.DUREE_CHARGE:
                self._noter(t, "cataphractaires", f"charge sur le trébuchet {self.numero(engine, self.proie)}")
                return
            self.phase, self.fin_pause = "repli", t + (self.PAUSE if self.choc else 0.0)
            raison = "la brèche s'est refermée" if refermee else "charge abandonnée"
            self._noter(t, "cataphractaires", f"{raison}, {pertes} pertes : on se replie")
        elif t >= self.fin_pause:
            self.phase = "attente"
            if self.lances.part_en_place(0.7) >= self.COIN_FORME and barrage(cible) <= seuil and cible.distance_to_coords(*ici) < self.PORTEE_CHARGE:
                self.phase, self.proie, self.choc = "charge", cible, False
                self.debut_charge, self.effectif_charge = t, nombre
                self._noter(t, "cataphractaires", f"trou repéré : {barrage(cible)} légionnaires sur la route du "
                            f"trébuchet {self.numero(engine, cible)} (seuil {seuil:.0f}). Charge !")
                return
        self._attendre(engine, t, ici, trebuchets, legionnaires)

    def _attendre(self, engine, t, ici, trebuchets, legionnaires):
        """Face au secteur le moins couvert, assez loin pour ne pas être pris à partie."""
        centre, chateau = barycentre(trebuchets), (engine.castle.x, engine.castle.y)
        gardes = couverture(centre, legionnaires)
        k = min(range(SECTEURS), key=lambda k: gardes[k]
                + 1.5 * ecart_angulaire(angle_secteur(k), cap_vers(centre, ici)))
        distance = self.DISTANCE_ATTENTE
        poste = vers_angle(centre, angle_secteur(k), distance)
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
        romains = engine.get_alive_units("ROMAN")
        for groupe in self.archers:
            groupe.update(dt)
            groupe.tirer(t, self.cibles.get(groupe, []), self.LAISSE_TIR)
        if self.phase != "charge":
            self.lances.update(dt)
            self.lances.combattre(romains, laisse=1.0)
        elif self.proie.is_alive():
            self._charger(romains, dt)

    def _charger(self, romains, dt):
        """En coin jusqu'au choc, puis tout le monde sur la proie ; bloqué en route, on frappe devant soi."""
        self.lances.retirer_morts()
        self.choc = self.choc or any(u.distance(r) < self.CHOC for u in self.lances.unites for r in romains)
        if not self.choc:
            self.lances.avancer_vers((self.proie.x, self.proie.y))
            self.lances.update(dt)
            return
        for unite in self.lances.unites:
            au_contact = unite.is_in_contact(self.proie, tolerance=0.1)
            unite.target = self.proie if au_contact else min(romains, key=unite.distance)
            unite.destination = None if au_contact else (self.proie.x, self.proie.y)
        self.lances.centre = self.lances.position() or self.lances.centre
