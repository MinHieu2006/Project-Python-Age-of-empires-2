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
Le moteur se charge ensuite de faire avancer les unités.
"""

import math

<<<<<<< HEAD
from ai.general import General
from engine.formations.dispositions.geometrie import (
    assigner, barycentre, cap_vers, disque_hexagonal, point_a_distance,
    repere_vers_carte, reseau_hexagonal,
=======
from engine.formations.geometrie import (
    assigner, barycentre, cap_vers, repere_vers_carte, reseau_hexagonal, disque_hexagonal,
>>>>>>> 87d58885f75491b6ec5bbe14385357b20003076f
)
from engine.units.cavalry_archer import Cavalry_Archer
from engine.units.Elite_Cataphract import Elite_Cataphract
from engine.units.legionary import Legionary
from engine.units.trebuchet import Trebuchet


class Crassus(General):

    nom = "Crassus"

    MARGE_TIR = 2.0               # on vise ce nombre de tuiles en deçà de la portée du trébuchet
    ECART_TREBUCHETS = 3.0        # écart latéral entre deux trébuchets au poste de tir
    DISTANCE_ECRAN = 6.0          # l'écran se tient à 6 tuiles devant les trébuchets
    RANGS_ECRAN = 3               # épaisseur de l'écran (3 rangs en quinconce)
    PART_ECRAN = 30               # % des légionnaires restants prévus pour l'écran. Mesuré,
                                  # et c'est une falaise, pas un réglage : 30 % gagne 178
                                  # batailles sur 288, 35 % en gagne 52 et 50 % seulement 34.
                                  # Au-delà de ~30 % l'anneau autour des trébuchets n'a plus
                                  # assez de monde pour fermer ses deux rangs, et les
                                  # cataphractaires passent entre les légionnaires. Ne pas y
                                  # toucher sans remesurer.
    RAYON_GARDE = 4.0             # trou central de la réserve (laisse la place aux trébuchets)
    DISTANCE_MENACE = 10.0        # archer à moins de 10 d'un trébuchet (portée 8 + marge) : on le chasse
    TAILLE_PELOTON = 6            # légionnaires par peloton de chasse (pair : 2 rangs)
    MARGE_CHATEAU = 1.0           # marge au-delà de la portée du château : aucun poste là-dedans
    ESPACEMENT_SERRE = Legionary.SHIELD_WALL_RANGE - 0.01
    ESPACEMENT_DISPERSE = 0.90    # desserré sous la charge
    DISTANCE_DISPERSION = 12.0    # on se disperse si un cataphractaire est à moins de 12
    DISTANCE_ECRAN_UTILE = 20.0   # en deçà, l'écran anti-cataphractaires a le temps de servir
    PORTEE_ENGAGEMENT = 2.0       # à quelle distance on désigne une cible sans quitter son poste
    DISTANCE_SECOURS = 2.0        # ... sauf pour sauver un trébuchet : là on fait le pas de côté
    ATTENTE_MAX = 30.0            # secondes qu'un trébuchet accepte de perdre à patienter

    # PART_ECRAN n'y est plus : l'échelle le faisait passer par 35 % dès que
    # l'agressivité descendait sous 50, et Crassus y perd les trois quarts de
    # ses victoires. Un réglage à falaise ne se balaye pas, il se fige.
    ECHELLE_AGRESSIVITE = {
        "DISTANCE_MENACE":      (4.0, 16.0),    # jusqu'où on va déloger un archer
        "DISTANCE_ECRAN_UTILE": (30.0, 10.0),   # à partir de quand l'écran vaut la peine
        "ATTENTE_MAX":          (60.0, 0.0),    # combien de temps on patiente sous les flèches
    }

    def __init__(self, agressivite=50, **reglages):
        super().__init__(agressivite, **reglages)
        self.attente_perdue = {}      # id(trébuchet) -> secondes déjà passées à patienter

    def decide(self, engine):
        t = engine.current_time
        if t >= self.prochaine_decision:
            self.prochaine_decision = t + self.PERIODE
            self._replanifier(engine, t)
        self._halte_au_contact(engine.get_alive_units("ROMAN"))

    def _halte_au_contact(self, romains):
        for unite in romains:
            if (isinstance(unite, Legionary) and unite.target is not None
                    and unite.target.is_alive()
                    and unite.is_in_contact(unite.target, tolerance=0.1)):
                unite.destination = None

    def _replanifier(self, engine, t):
        romains = engine.get_alive_units("ROMAN")
        trebuchets = [u for u in romains if isinstance(u, Trebuchet)]
        legionnaires = [u for u in romains if isinstance(u, Legionary)]
        chateau = engine.castle
        if not trebuchets or chateau is None or not chateau.is_alive():
            return

        parthes = engine.get_alive_units("PARTHIAN")
        self._gerer_trebuchets(trebuchets, chateau, t, parthes)
        self._gerer_legionnaires(legionnaires, trebuchets, parthes, chateau)

    def _postes_de_tir(self, trebuchets, chateau):
        distance = min(t.range for t in trebuchets) - self.MARGE_TIR
        cap = cap_vers((chateau.x, chateau.y), barycentre(trebuchets))   # château -> armée romaine
        centre = repere_vers_carte([(distance, 0.0)], (chateau.x, chateau.y), cap)[0]
        n = len(trebuchets)
        cotes = [(0.0, (i - (n - 1) / 2.0) * self.ECART_TREBUCHETS) for i in range(n)]
        return repere_vers_carte(cotes, centre, cap)

    def _gerer_trebuchets(self, trebuchets, chateau, t, ennemis):
        archers = [e for e in ennemis if isinstance(e, Cavalry_Archer)]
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
            elif self._tenu_en_joue(treb, archers):
                treb.destination = None
                treb.target = chateau
                self.attente_perdue[id(treb)] = self.attente_perdue.get(id(treb), 0.0) + self.PERIODE
            else:
                treb.destination = poste
                treb.target = chateau

    def _tenu_en_joue(self, trebuchet, archers):
        return (self.attente_perdue.get(id(trebuchet), 0.0) < self.ATTENTE_MAX
                and any(a.distance(trebuchet) <= a.range for a in archers))

    def _hors_portee_chateau(self, point, chateau):
        centre, interdit = (chateau.x, chateau.y), chateau.attack_range + self.MARGE_CHATEAU
        return (point if math.dist(point, centre) >= interdit
                else point_a_distance(centre, interdit, point))

    def _sous_laisse(self, point, centre):
        return (point if math.dist(point, centre) <= self.DISTANCE_MENACE
                else point_a_distance(centre, self.DISTANCE_MENACE, point))

    def _archers_menacants(self, ennemis, trebuchets, nb_max):
        centre = barycentre(trebuchets)
        menacants = [e for e in ennemis
                     if isinstance(e, Cavalry_Archer)
                     and min(e.distance(t) for t in trebuchets) <= self.DISTANCE_MENACE]
        menacants.sort(key=lambda a: math.dist((a.x, a.y), centre))
        return menacants[:nb_max]

    def _a_intercepter(self, legionnaire, ennemis, trebuchets):
        secours = [e for e in ennemis
                   if min(e.distance(t) for t in trebuchets) <= self.RAYON_GARDE
                   and legionnaire.distance(e) <= self.DISTANCE_SECOURS]
        if secours:
            return min(secours, key=legionnaire.distance), True
        a_portee = [e for e in ennemis if legionnaire.distance(e) <= self.PORTEE_ENGAGEMENT]
        return (min(a_portee, key=legionnaire.distance) if a_portee else None), False

    def _gerer_legionnaires(self, legionnaires, trebuchets, ennemis, chateau):
        if not legionnaires:
            return

        centre = barycentre(trebuchets)
        cap = cap_vers(centre, (chateau.x, chateau.y))

        cataphractaires = [e for e in ennemis if isinstance(e, Elite_Cataphract)]
        # Les cataphractes assez près pour que la charge soit la menace du moment.
        # (Mesuré : ajouter une hystérésis de 3 tuiles ne change rien sur 3 des 4
        # situations et fait perdre 310 PV de château sur la quatrième.)
        charge = [k for k in cataphractaires
                  if math.dist((k.x, k.y), centre) < self.DISTANCE_DISPERSION]
        espacement = self.ESPACEMENT_DISPERSE if charge else self.ESPACEMENT_SERRE

        ecran_utile = any(math.dist((k.x, k.y), centre) < self.DISTANCE_ECRAN_UTILE
                          for k in cataphractaires)
        n_ecran = max(1, len(legionnaires) * self.PART_ECRAN // 100) if ecran_utile else 1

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
            menace, rejoindre = self._a_intercepter(legionnaire, ennemis, trebuchets)
            legionnaire.target = menace
            # Sauf pour un secours, on tient la route au lieu de courir après un ennemi qui fuit.
            legionnaire.destination = (menace.x, menace.y) if rejoindre else point

        self._noter(f"chasse {n_chasse} + ecran {n_ecran} + reserve {n_reserve}, "
                    f"espacement {espacement}")
