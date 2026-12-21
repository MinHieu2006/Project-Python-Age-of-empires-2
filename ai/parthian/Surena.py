"""Général parthe "Surena".

Ce que doit faire le général Parthe (section 75 du sujet) :
- il n'a pas besoin de tuer 60 légionnaires, seulement les 3 trébuchets ;
- les archers à cheval créent la pression et forcent les Romains à se
  déformer (ils reculent quand les légionnaires se rapprochent) ;
- les cataphractaires exploitent le mauvais moment : ils attaquent par un
  côté dégagé et foncent sur les trébuchets par la brèche ;
- on abandonne un mauvais engagement plutôt que de sacrifier la cavalerie.

Le général ne déplace rien lui-même : il remplit seulement
unit.destination (où aller) et unit.target (qui attaquer).

GRANDES LIGNES
    1. on choisit le trébuchet LE MOINS GARDÉ (brèche) ;
    2. les ARCHERS harcèlent en restant à 7 tuiles (portée 8, 1 de marge) :
       ils tirent sur le trébuchet s'il est à portée, sinon sur le Romain le
       plus proche, et ils RECULENT dès qu'un légionnaire arrive à 3 ;
    3. les CATAPHRACTAIRES attendent en bloc à 14 tuiles du CHÂTEAU, du côté
       par où arrivent les Romains, et ne CHARGENT qu'au bon moment ;
       un cataphractaire trop amoché repart à son point d'attente.
"""

import math

from engine.formations.dispositions.geometrie import (
    assigner, cap_vers, repere_vers_carte, reseau_hexagonal,
)
from engine.units.cavalry_archer import Cavalry_Archer
from engine.units.Elite_Cataphract import Elite_Cataphract
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet


class Surena:

    nom = "Surena"

    PERIODE = 0.5                 # le général réfléchit toutes les 0.5 s
    DISTANCE_TIR = 7.0            # l'archer se tient à 7 (portée 8 : 1 tuile de marge)
    DISTANCE_FUITE = 3.0          # un légionnaire à moins de 3 : l'archer décroche
    RECUL = 8.0                   # de combien l'archer recule quand il décroche
    RAYON_GARDE = 5.0             # rayon dans lequel on compte les gardes d'un trébuchet
    PART_BRECHE = 60              # brèche = moins de 60 % de la garde moyenne par trébuchet
    DISTANCE_ATTENTE = 14.0       # les cataphractaires patientent à 14 du CHÂTEAU
    RANGS_ATTENTE = 4             # bloc d'attente : 4 rangs en quinconce
    ESPACEMENT_ATTENTE = 1.0      # > 0.5 (2 x rayon 0.25) : ils ne se bloquent pas entre eux
    PV_ABANDON = 0.30             # sous 30 % de PV on abandonne l'engagement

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
        if not trebuchets:
            return                                  # objectif atteint : plus rien à faire

        parthes = engine.get_alive_units("PARTHIAN")
        archers = [u for u in parthes if isinstance(u, Cavalry_Archer)]
        cataphractaires = [u for u in parthes if isinstance(u, Elite_Cataphract)]

        cible = self._trebuchet_le_moins_garde(trebuchets, legionnaires)
        self._gerer_archers(archers, cible, romains, legionnaires)
        self._gerer_cataphractaires(cataphractaires, cible, trebuchets, legionnaires,
                                    romains, engine.castle)

    def _gardes(self, trebuchet, legionnaires):
        return sum(1 for l in legionnaires if l.distance(trebuchet) <= self.RAYON_GARDE)

    def _trebuchet_le_moins_garde(self, trebuchets, legionnaires):
        return min(trebuchets, key=lambda t: self._gardes(t, legionnaires))

    def _gerer_archers(self, archers, cible, romains, legionnaires):
        for archer in archers:
            # On tire en priorité sur le trébuchet s'il est à portée, sinon sur le plus proche.
            if archer.is_in_range(cible):
                vise = cible
            else:
                vise = min(romains, key=archer.distance)
            archer.target = vise

            genant = min(legionnaires, key=archer.distance) if legionnaires else None
            if genant is not None and archer.distance(genant) < self.DISTANCE_FUITE:
                # Décrochage : on s'éloigne du légionnaire en ligne droite.
                archer.destination = self._fuir(archer, genant, self.RECUL)
            elif archer.distance(vise) <= self.DISTANCE_TIR:
                archer.destination = None           # bonne distance : on s'arrête et on tire
            else:
                # On se rapproche, mais seulement jusqu'à DISTANCE_TIR de la cible.
                archer.destination = self._approcher(archer, vise, self.DISTANCE_TIR)

    def _fuir(self, unite, menace, distance):
        cap = cap_vers((menace.x, menace.y), (unite.x, unite.y))
        return repere_vers_carte([(distance, 0.0)], (unite.x, unite.y), cap)[0]

    def _approcher(self, unite, vise, marge):
        cap = cap_vers((vise.x, vise.y), (unite.x, unite.y))
        return repere_vers_carte([(marge, 0.0)], (vise.x, vise.y), cap)[0]

    def _gerer_cataphractaires(self, cataphractaires, cible, trebuchets, legionnaires,
                               romains, chateau):
        if not cataphractaires:
            return

        gardes = self._gardes(cible, legionnaires)
        seuil = len(legionnaires) / len(trebuchets) * self.PART_BRECHE / 100
        # Un trébuchet déployé ne peut ni bouger ni se replier avant 11 s, et
        # c'est le seul moment où il menace vraiment le château : on y va.
        charge = gardes < seuil or cible.is_unpacked()
        postes = self._postes_attente(cataphractaires, cible, chateau)

        for cata, poste in assigner(cataphractaires, [(x, y, "tous") for x, y in postes]):
            # Mauvais engagement : un cataphractaire trop amoché se retire.
            if cata.HP < self.PV_ABANDON * cata.max_hp:
                cata.destination = poste
                cata.target = None
                continue

            if charge:
                cata.destination = (cible.x, cible.y)
                # On frappe le trébuchet, ou ce qui bloque le passage juste devant.
                bloqueur = min(romains, key=cata.distance)
                cata.target = cible if cata.distance(cible) <= cata.distance(bloqueur) + 1.0 else bloqueur
            else:
                cata.destination = poste
                cata.target = None                  # on ne se laisse pas attirer au corps à corps

        self._noter(f"{'charge' if charge else 'attente'} : trebuchet garde par "
                    f"{gardes} (seuil {seuil:.0f})")

    def _postes_attente(self, cataphractaires, cible, chateau):
        cap = cap_vers((chateau.x, chateau.y), (cible.x, cible.y))
        centre = repere_vers_carte([(self.DISTANCE_ATTENTE, 0.0)], (chateau.x, chateau.y), cap)[0]
        colonnes = math.ceil(len(cataphractaires) / self.RANGS_ATTENTE)
        bloc = reseau_hexagonal(self.RANGS_ATTENTE, colonnes, self.ESPACEMENT_ATTENTE)
        return repere_vers_carte(bloc, centre, cap)

    def _noter(self, plan):
        """Une ligne de journal par changement de plan."""
        if plan != self.dernier_plan:
            self.dernier_plan = plan
            self.journal.append(plan)
