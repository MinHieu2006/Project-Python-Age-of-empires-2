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
"""

import math

<<<<<<< HEAD
from ai.general import General
from engine.formations.dispositions.geometrie import (
    assigner, barycentre, cap_vers, ecart_angulaire, espacement_minimal,
    point_a_distance, repere_vers_carte, reseau_hexagonal,
=======
from engine.formations.geometrie import (
    assigner, cap_vers, repere_vers_carte, reseau_hexagonal,
>>>>>>> 87d58885f75491b6ec5bbe14385357b20003076f
)
from engine.units.cavalry_archer import Cavalry_Archer
from engine.units.Elite_Cataphract import Elite_Cataphract
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet


class Surena(General):

    nom = "Surena"

    MARGE_TIR = 1.0               # l'archer se poste à cette distance en deçà de sa portée
    DISTANCE_FUITE = 3.0          # un légionnaire à moins de 3 : l'archer décroche
    RECUL = 8.0                   # de combien l'archer recule quand il décroche
    RAYON_GARDE = 5.0             # rayon dans lequel on compte les gardes d'un trébuchet
    PART_BRECHE = 60              # brèche = moins de 60 % de la garde moyenne par trébuchet
    GROUPES_ARCHERS = 2           # nombre de groupes d'archers abordant la cible séparément
    ARC_GROUPE = 60               # chaque groupe s'étale sur 60° autour de sa direction
    ECART_GROUPES = 100           # écart angulaire voulu entre deux groupes
    RAYON_DANGER = 6.0            # un légionnaire à moins de 6 d'un poste le rend dangereux
    POIDS_TRAJET = 0.12           # prix d'une tuile de trajet, en "légionnaires de danger"
    MARGE_BRECHE = 3              # il faut 3 gardes de moins pour changer de trébuchet visé
    ANGLE_FLANC = 90              # poste d'attente à angle droit de l'axe château -> cible
    DISTANCE_ATTENTE = 12.0       # les cataphractaires patientent à 12 de la CIBLE, sur le flanc
    RAYON_ACTION = 20.0           # ... mais jamais à plus de 20 du château qu'ils défendent
    RANGS_ATTENTE = 4             # bloc d'attente : 4 rangs en quinconce
    JEU_ATTENTE = 0.5             # jeu ajouté à l'espacement minimal dans le bloc d'attente
    PV_ABANDON = 0.30             # sous 30 % de PV on abandonne l'engagement
    IMPATIENCE = 15.0             # secondes sans toucher un trébuchet avant de charger quand même

    ECHELLE_AGRESSIVITE = {
        "PART_BRECHE":   (30, 90),        # combien de gardes on accepte pour charger
        "DISTANCE_FUITE": (5.0, 1.0),     # à quelle distance l'archer décroche
        "PV_ABANDON":    (0.50, 0.10),    # à quels PV le cataphractaire se retire
        "RAYON_ACTION":  (14.0, 26.0),    # jusqu'où on ose s'éloigner du château
    }

    def __init__(self, agressivite=50, **reglages):
        super().__init__(agressivite, **reglages)
        self.cible = None
        self.flanc = None
        self.flanc_de = None
        self.charge = False
        self.pv_trebuchets = None     # total des PV des trébuchets à la décision précédente
        self.dernier_degat = 0.0      # dernière fois qu'on leur a pris des PV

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
                                    romains, engine.castle, self._impatient(trebuchets, t))

    def _impatient(self, trebuchets, t):
        """Vrai si on n'a pas entamé un trébuchet depuis trop longtemps.

        Attendre une brèche qui ne vient pas, c'est le match nul : le moteur
        arrête la partie après 60 s sans dégâts. Quand les Romains ne lâchent
        pas leurs trébuchets, la charge coûteuse reste le seul coup jouable.
        """
        pv = sum(u.HP for u in trebuchets)
        if self.pv_trebuchets is None or pv < self.pv_trebuchets:
            self.dernier_degat = t
        self.pv_trebuchets = pv
        return t - self.dernier_degat >= self.IMPATIENCE

    def _gardes(self, trebuchet, legionnaires):
        return sum(1 for l in legionnaires if l.distance(trebuchet) <= self.RAYON_GARDE)

    def _trebuchet_le_moins_garde(self, trebuchets, legionnaires):
        meilleur = min(trebuchets, key=lambda t: self._gardes(t, legionnaires))
        if (self.cible in trebuchets
                and self._gardes(self.cible, legionnaires)
                <= self._gardes(meilleur, legionnaires) + self.MARGE_BRECHE):
            return self.cible
        self.cible = meilleur
        return meilleur

    def _flanc_choisi(self, cible, chateau, legionnaires):
        if self.flanc is None or self.flanc_de is not cible:
            axe = cap_vers((chateau.x, chateau.y), (cible.x, cible.y))
            gros = barycentre(legionnaires) or (chateau.x, chateau.y)
            self.flanc = max((-1, 1), key=lambda signe: math.dist(
                self._centre_attente(cible, axe, signe, chateau), gros))
            self.flanc_de = cible
        return self.flanc

    def _centre_attente(self, cible, axe, signe, chateau):
        cap = axe + signe * math.radians(self.ANGLE_FLANC)
        point = repere_vers_carte([(self.DISTANCE_ATTENTE, 0.0)], (cible.x, cible.y), cap)[0]
        depart = (chateau.x, chateau.y)
        return (point if math.dist(point, depart) <= self.RAYON_ACTION
                else point_a_distance(depart, self.RAYON_ACTION, point))

    def _groupes_archers(self, archers, cible):
        """Découpe les archers en blocs contigus vus depuis la cible.

        Un bloc concentre son tir et reste assez dense pour ne pas se faire
        cueillir archer par archer ; plusieurs blocs à des angles éloignés
        obligent les Romains à choisir entre couvrir les trébuchets et rester
        groupés (section 75). Le découpage par angle évite que deux archers
        voisins partent dans des groupes opposés et se croisent en route.
        """
        ordonnes = sorted(archers, key=lambda a: cap_vers((cible.x, cible.y), (a.x, a.y)))
        taille = math.ceil(len(ordonnes) / min(self.GROUPES_ARCHERS, len(ordonnes)))
        return [ordonnes[i:i + taille] for i in range(0, len(ordonnes), taille)]

    def _direction_approche(self, groupe, cible, legionnaires, deja_prises):
        """Sous quel angle ce groupe aborde la cible.

        On essaie 24 directions (un pas de 15°) et on garde la moins chère : le
        danger est la proximité des légionnaires au poste de tir, le trajet se
        paie aussi, et on écarte les directions déjà prises par un autre groupe
        — c'est tout l'intérêt d'en avoir plusieurs. Si tout est trop près de ce
        qui est pris (peu d'angles libres), on refait le tour sans la contrainte.
        """
        distance = min(a.range for a in groupe) - self.MARGE_TIR
        centre = barycentre(groupe)
        ecart = math.radians(self.ECART_GROUPES)
        for contrainte in (True, False):
            meilleure, cout_min = None, math.inf
            for k in range(24):
                cap = k * math.pi / 12 - math.pi
                if contrainte and any(ecart_angulaire(cap, p) < ecart for p in deja_prises):
                    continue
                poste = repere_vers_carte([(distance, 0.0)], (cible.x, cible.y), cap)[0]
                cout = (sum(max(0.0, self.RAYON_DANGER - math.dist((l.x, l.y), poste))
                            for l in legionnaires)
                        + math.dist(centre, poste) * self.POIDS_TRAJET)
                if cout < cout_min:
                    meilleure, cout_min = cap, cout
            if meilleure is not None:
                return meilleure
        return cap_vers((cible.x, cible.y), centre)

    def _postes_tir(self, groupe, cible, cap):
        """Le groupe s'étale sur son arc autour de la cible, juste à sa portée."""
        arc = math.radians(self.ARC_GROUPE)
        n = len(groupe)
        pas = arc / n if n > 1 else 0.0
        distance = min(a.range for a in groupe) - self.MARGE_TIR
        return [(x, y, "tous") for i in range(n)
                for x, y in repere_vers_carte([(distance, 0.0)], (cible.x, cible.y),
                                              cap - arc / 2 + i * pas)]

    def _gerer_archers(self, archers, cible, romains, legionnaires):
        if not archers:
            return

        prises = []
        for groupe in self._groupes_archers(archers, cible):
            cap = self._direction_approche(groupe, cible, legionnaires, prises)
            prises.append(cap)
            self._poster_groupe(groupe, cible, cap, romains, legionnaires)

    def _poster_groupe(self, groupe, cible, cap, romains, legionnaires):
        for archer, poste in assigner(groupe, self._postes_tir(groupe, cible, cap)):
            # On tire en priorité sur le trébuchet s'il est à portée, sinon sur le plus proche.
            # (Mesuré : filtrer les légionnaires en mur de boucliers ne sert à rien,
            # seules 2 % des visées portent sur un légionnaire protégé.)
            archer.target = cible if archer.is_in_range(cible) else min(romains, key=archer.distance)

            genant = min(legionnaires, key=archer.distance) if legionnaires else None
            if genant is not None and archer.distance(genant) < self.DISTANCE_FUITE:
                # Décrochage : on s'éloigne du légionnaire en ligne droite.
                archer.destination = self._fuir(archer, genant, self.RECUL)
            elif archer.is_in_range(cible) or archer.distance_to_coords(*poste) <= 1.0:
                # Le TRÉBUCHET est à portée (ou on est au poste) : halte et tir. Marcher
                # un pas de plus ne gagne rien et coûte le tir (section 73 du sujet).
                # On ne s'arrête que pour l'objectif : un légionnaire de rencontre ne
                # vaut pas qu'on cesse d'avancer (mesuré contre BRAINDEAD : 2x plus lent).
                archer.destination = None
            else:
                archer.destination = poste

    def _fuir(self, unite, menace, distance):
        """Le point à `distance` droit derrière soi, en s'éloignant de la menace."""
        cap = cap_vers((menace.x, menace.y), (unite.x, unite.y))
        return repere_vers_carte([(distance, 0.0)], (unite.x, unite.y), cap)[0]

    def _gerer_cataphractaires(self, cataphractaires, cible, trebuchets, legionnaires,
                               romains, chateau, impatient):
        if not cataphractaires:
            return

        gardes = self._gardes(cible, legionnaires)
        seuil = len(legionnaires) / len(trebuchets) * self.PART_BRECHE / 100
        # Une fois lancé on tolère plus : interrompre une charge à mi-chemin,
        # c'est encaisser le trajet sans jamais frapper. (Mesuré : décider de la
        # charge sur les légionnaires EN TRAVERS de la route plutôt que sur les
        # gardes autour du trébuchet la rend passive, elle ne perce plus du tout.)
        self.charge = (impatient or cible.is_unpacked()
                       or gardes < seuil * (1.5 if self.charge else 1.0))
        postes = self._postes_attente(cataphractaires, cible, chateau, legionnaires)

        for cata, poste in assigner(cataphractaires, [(x, y, "tous") for x, y in postes]):
            # Mauvais engagement : un cataphractaire trop amoché se retire.
            if cata.HP < self.PV_ABANDON * cata.max_hp:
                cata.destination = poste
                cata.target = None
                continue

            if self.charge:
                # On frappe le trébuchet, ou ce qui bloque le passage juste devant.
                bloqueur = min(romains, key=cata.distance)
                cata.target = cible if cata.distance(cible) <= cata.distance(bloqueur) + 1.0 else bloqueur
                # Au contact on s'arrête.
                cata.destination = (None if cata.is_in_contact(cata.target, tolerance=0.1)
                                    else (cible.x, cible.y))
            else:
                cata.destination = poste
                cata.target = None                  # on ne se laisse pas attirer au corps à corps

        self._noter(f"{'charge' if self.charge else 'attente'}"
                    f"{' par impatience' if impatient else ''} : trebuchet garde par "
                    f"{gardes} (seuil {seuil:.0f})")

    def _postes_attente(self, cataphractaires, cible, chateau, legionnaires):
        axe = cap_vers((chateau.x, chateau.y), (cible.x, cible.y))
        centre = self._centre_attente(cible, axe,
                                     self._flanc_choisi(cible, chateau, legionnaires), chateau)

        # Le bloc reste tourné vers sa cible : c'est par là qu'il chargera.
        cap = cap_vers(centre, (cible.x, cible.y))
        colonnes = math.ceil(len(cataphractaires) / self.RANGS_ATTENTE)
        espacement = espacement_minimal(cataphractaires) + self.JEU_ATTENTE
        bloc = reseau_hexagonal(self.RANGS_ATTENTE, colonnes, espacement)
        return repere_vers_carte(bloc, centre, cap)
