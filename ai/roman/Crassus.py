"""Crassus, le général romain : protéger les trébuchets.

Les trébuchets avancent au milieu de six cohortes.
Chaque cohorte a un rôle, revu toutes les 0.5 s :
- GARDE   : tient un côté autour des trébuchets ;
- RÉSERVE : attend derrière et remplace une garde ;
- SORTIE  : chasse les archers trop proches ;
- ÉCRAN   : forme une ligne face à une charge ;
- SECOURS : dégage un trébuchet attaqué.

Deux phases : MARCHE vers le château, puis SIÈGE.
"""

import math

from ai.general import General
from ai.shared.analyse import SECTEURS, angle_secteur, bloqueurs, menaces, paquets, secteur, vers_angle
from ai.shared.groupe import Groupe
from engine.formations.geometrie import barycentre, cap_vers, ecart_angulaire, point_a_distance
from engine.units.cavalry_archer import Cavalry_Archer
from engine.units.trebuchet import Trebuchet


class Crassus(General):

    nom = "Crassus"

    TAILLE_COHORTE = 10           # légionnaires par cohorte
    COHORTE_MINIMUM = 3           # en dessous, elle rejoint sa voisine
    RAYON_GARDE = 4.0             # distance des gardes aux trébuchets
    RAYON_FLECHES = 6.0           # la même, face à des archers
    RAYON_ECRAN = 5.5             # distance de l'écran aux trébuchets
    RAYON_RESERVE = 2.5           # distance de la réserve aux trébuchets
    LAISSE = 1.5                  # distance d'attaque sans quitter les rangs
    ALERTE = 9.0                  # secondes avant une charge pour se préparer
    ECART = 2.0                   # espacement de l'écran (1 = bloc serré)
    CHARGE_PAR_COHORTE = 5        # cataphractaires arrêtés par une cohorte
    HESITATION = 5.0              # secondes minimum entre deux changements de place
    VIRAGE = 0.8                  # angle minimum (rad) pour changer de côté

    SORTIES = 2                   # cohortes en sortie pendant la marche
    SORTIES_SIEGE = 1             # cohortes en sortie pendant le siège
    LAISSE_SORTIE = 8.0           # distance maximum d'une sortie
    FIDELITE = 4.0                # avantage donné à la cohorte déjà sortie
    GARDES_MINIMUM = 2            # cohortes qui ne sortent jamais
    SECOURS = 2                   # cohortes envoyées au secours

    LARGE = 1.0                   # distance pour contourner les trébuchets
    COUVERTURE = 0.5              # part de légion proche pour avancer
    MARGE_TIR = 1.0               # on tire un peu plus près que la portée
    MARGE_CHATEAU = 0.8           # marge hors de portée du château

    def _deployer(self, engine):
        """Crée les cohortes et le groupe des trébuchets."""
        romains = engine.get_alive_units("ROMAN")
        trebuchets = [u for u in romains if isinstance(u, Trebuchet)]
        legionnaires = [u for u in romains if not isinstance(u, Trebuchet)]
        self.chateau = (engine.castle.x, engine.castle.y)
        centre = barycentre(trebuchets or legionnaires)
        self.cap = cap_vers(centre, self.chateau)
        self.position_tir = point_a_distance(
            self.chateau, (trebuchets[0].range if trebuchets else 0) + 2.0 - self.MARGE_TIR, centre)
        # trébuchets rapides : une bataille trop longue est nulle
        self.siege = Groupe(trebuchets, "ligne", cap=self.cap, espacement=1.3, frein=1.2)
        self.cohortes = self._decouper(legionnaires, centre)
        for cohorte in self.cohortes:
            cohorte.JEU = 1.0         # petits groupes : pas besoin d'ouvrir les rangs
        self.secteurs = []            # directions gardées
        self.tenants = []             # cohorte de chaque direction, ou None
        self.avances = set()          # cohortes avancées face à des archers
        self.ecran = []               # cohortes étalées, de droite à gauche
        self.front = None             # direction d'où vient la charge
        self.changement = {"secteurs": -99.0, "écran": -99.0}
        self.sorties = []             # cohortes en sortie
        self.ordres = {}              # légionnaire -> ennemi à attaquer
        self.phase = "marche"

    def _decouper(self, legionnaires, centre):
        """Partage la légion en cohortes égales."""
        reste, cohortes = Groupe(legionnaires, "bloc", cap=self.cap, frein=1.0), []
        nombre = max(1, round(len(legionnaires) / self.TAILLE_COHORTE))
        for encore in range(nombre, 1, -1):
            taille = math.ceil(len(reste) / encore)
            # trier les légionnaires autour des trébuchets
            tour = sorted(reste.unites, key=lambda u: math.remainder(
                cap_vers(centre, (u.x, u.y)) - self.cap, 2 * math.pi))
            part = set(tour[:taille])
            cohorte, reste = reste.scinder(lambda u: u in part)
            cohortes.append(cohorte)
        return cohortes + [reste]

    def _planifier(self, engine, t):
        """Donne un rôle à chaque cohorte."""
        self.siege.retirer_morts()
        self._completer_cohortes(t)
        trebuchets = self.siege.unites
        if not trebuchets:
            return
        parthes = engine.get_alive_units("PARTHIAN")
        archers = [p for p in parthes if isinstance(p, Cavalry_Archer)]
        cataphractes = [p for p in parthes if not isinstance(p, Cavalry_Archer)]
        legionnaires = [u for c in self.cohortes for u in c.unites]
        # cataphractaires qui ne sont pas déjà au combat
        libres = [k for k in cataphractes if all(k.distance(u) >= 1.2 for u in legionnaires)]

        self._avancer(t, trebuchets, legionnaires)
        if not self.cohortes:
            return
        self.sorties = self._faire_sortir(t, trebuchets, archers, libres)
        gardes = [c for c in self.cohortes if c not in self.sorties]
        self._garder(t, gardes, archers, cataphractes)
        self._secourir(t, trebuchets, gardes, cataphractes)

    # ---- cohortes et trébuchets ------------------------------------------------

    def _completer_cohortes(self, t):
        """Fusionne une cohorte trop petite avec sa voisine."""
        for cohorte in self.cohortes:
            cohorte.retirer_morts()
        self.cohortes = [c for c in self.cohortes if c.unites]
        petite = min(self.cohortes, key=len, default=None)
        if len(self.cohortes) > 1 and len(petite) < self.COHORTE_MINIMUM:
            self.cohortes.remove(petite)
            voisine = min(self.cohortes, key=lambda c: math.dist(c.position(), petite.position()))
            voisine.fusionner(petite)
            self._noter(t, "légion", f"pertes : deux cohortes fusionnent, il en reste {len(self.cohortes)}")

    def _avancer(self, t, trebuchets, legionnaires):
        """Fait avancer, attendre ou tirer les trébuchets."""
        if self.phase != "marche":
            return
        # un seul trébuchet à portée suffit pour commencer
        if math.dist(self.siege.centre, self.position_tir) < 0.6 and any(
                u.is_in_range(u.target) for u in trebuchets if u.target):
            self.phase = "siège"
            self.siege.figer()
            self._noter(t, "trébuchets", "en batterie, tir sur le château")
            return
        ici = self.siege.position()
        # les trébuchets avancent seulement s'ils sont entourés
        autour = sum(u.distance_to_coords(*ici) < self.RAYON_GARDE + 4.0 for u in legionnaires)
        part = autour / len(legionnaires) if legionnaires else 1.0
        legion = barycentre(legionnaires)
        self.siege.figer(False)
        if part >= self.COUVERTURE:
            self.siege.avancer_vers(self.position_tir)
            self._noter(t, "trébuchets", "marchent vers la position de tir")
        elif part < self.COUVERTURE / 2 and math.dist(ici, legion) > 6.0:
            self.siege.avancer_vers(point_a_distance(ici, 4.0, legion))
            self._noter(t, "trébuchets", "la légion est loin : on se replie sur elle")
        else:
            self.siege.figer()
            self._noter(t, "trébuchets", "halte : la légion n'est pas en place autour")
        self.siege.cap = self.cap

    # ---- rôles -----------------------------------------------------------------

    @staticmethod
    def _delai(cataphractes, point):
        """Secondes avant l'arrivée du premier cataphractaire."""
        return min((k.distance_to_coords(*point) / k.speed for k in cataphractes), default=math.inf)

    def _faire_sortir(self, t, trebuchets, archers, libres):
        """Envoie des cohortes chasser les archers."""
        centre = self.siege.centre
        portee = lambda paquet: min(a.distance(c) for a in paquet for c in trebuchets)
        # groupes d'archers proches, le plus menaçant d'abord
        cibles = sorted((p for p in paquets(archers)
                         if math.dist(barycentre(p), centre) < self.LAISSE_SORTIE + 8.0),
                        key=lambda p: portee(p) - 0.3 * len(p))
        sorties = []
        for paquet in cibles[:self.SORTIES if self.phase == "marche" else self.SORTIES_SIEGE]:
            dispo = [c for c in self.cohortes if c not in sorties]
            if len(dispo) <= self.GARDES_MINIMUM:
                break
            cible = barycentre(paquet)
            # de préférence la cohorte déjà sortie
            cohorte = min(dispo, key=lambda c: math.dist(c.position(), cible)
                          - (self.FIDELITE if c in self.sorties else 0.0))
            marge = 0.3 if portee(paquet) < 9.0 else 0.5      # ils tirent déjà : plus de risque
            # pas de sortie si une charge peut arriver
            if self._delai(libres, cohorte.position()) < marge * self.ALERTE:
                continue
            sorties.append(cohorte)
            self._serrer(cohorte)
            distance = min(math.dist(centre, cible), self.LAISSE_SORTIE)
            self._envoyer(cohorte, point_a_distance(centre, distance, cible))
            self._noter(t, self._nom(cohorte), f"sortie : chasse {len(paquet)} archers à cheval")
        return sorties

    def _garder(self, t, gardes, archers, cataphractes):
        """Place les gardes, l'écran et la réserve."""
        centre = self.siege.centre
        if self.phase == "marche":    # les gardes marchent un peu devant
            centre = point_a_distance(centre, 1.2, self.chateau)
        self._repartir_secteurs(t, gardes, centre, archers, cataphractes)
        self._former_ecran(t, centre, cataphractes)
        for angle, cohorte in zip(self.secteurs, self.tenants):
            if cohorte and cohorte not in self.ecran:
                self._serrer(cohorte)
                self._envoyer(cohorte, vers_angle(centre, angle, self._rayon(cohorte, angle, centre, archers)))
                self._noter(t, self._nom(cohorte), "tient son secteur en mur de boucliers")
        for cohorte in gardes:
            if cohorte not in self.tenants:
                self._serrer(cohorte)
                self._envoyer(cohorte, vers_angle(centre, self.cap + math.pi, self.RAYON_RESERVE))
                self._noter(t, self._nom(cohorte), "en réserve derrière les trébuchets")

    def _rayon(self, cohorte, angle, centre, archers):
        """Distance de garde, plus grande face aux archers."""
        portee = 14.0 if cohorte in self.avances else 11.0
        poste = vers_angle(centre, angle, self.RAYON_GARDE)
        if any(a.distance_to_coords(*poste) < portee for a in archers) and (
                self.front is None or ecart_angulaire(angle, self.front) > math.pi / 3):
            self.avances.add(cohorte)
            return self.RAYON_FLECHES
        self.avances.discard(cohorte)
        return self.RAYON_GARDE

    def _repartir_secteurs(self, t, gardes, centre, archers, cataphractes):
        """Donne un côté à garder à chaque cohorte."""
        n = max(1, len(self.cohortes) - 1)
        voulus = sorted(self._directions(n, centre, archers, cataphractes))
        if len(self.secteurs) != n:
            self.secteurs, self.tenants = voulus, [None] * n
        elif t - self.changement["secteurs"] >= self.HESITATION:
            # chacun prend le secteur voisin, sans se croiser
            tours = [voulus[i:] + voulus[:i] for i in range(n)]
            voulus = min(tours, key=lambda tour: sum(map(ecart_angulaire, tour, self.secteurs)))
            if max(map(ecart_angulaire, voulus, self.secteurs)) > self.VIRAGE:
                self.secteurs, self.changement["secteurs"] = voulus, t
        self.tenants = [c if c in gardes else None for c in self.tenants]
        # donner les places vides aux cohortes proches
        libres = [c for c in gardes if c not in self.tenants]
        while libres and None in self.tenants:
            i, cohorte = min(((i, c) for i, tenant in enumerate(self.tenants) if tenant is None for c in libres),
                             key=lambda ic: math.dist(ic[1].position(),
                                                      vers_angle(centre, self.secteurs[ic[0]], self.RAYON_GARDE)))
            self.tenants[i] = cohorte
            libres.remove(cohorte)

    def _former_ecran(self, t, centre, cataphractes):
        """Aligne les cohortes face à une charge."""
        # d'où vient la charge ?
        delai = self._delai(cataphractes, centre)
        if delai < self.ALERTE * (1.4 if self.ecran else 1.0):
            premier = min(cataphractes, key=lambda k: k.distance_to_coords(*centre))
            route = cap_vers(centre, barycentre([k for k in cataphractes if k.distance(premier) < 4.0]))
        else:
            route = None
        change = (route is None) != (self.front is None) or (
            route is not None and ecart_angulaire(route, self.front) > self.VIRAGE / 2)
        if change and t - self.changement["écran"] >= self.HESITATION:
            self.front, self.changement["écran"] = route, t
            self.ecran = []
        tenants = [(a, c) for a, c in zip(self.secteurs, self.tenants) if c]
        self.ecran = [c for c in self.ecran if c in self.tenants]
        if self.front is None or not tenants:
            return
        if not self.ecran:
            # choisir les cohortes les plus proches du danger
            nombre = min(math.ceil(len(cataphractes) / self.CHARGE_PAR_COHORTE), math.ceil(len(tenants) / 2))
            cote = lambda ac: math.remainder(ac[0] - self.front, 2 * math.pi)
            self.ecran = [c for _, c in sorted(sorted(tenants, key=lambda ac: abs(cote(ac)))[:nombre], key=cote)]
        milieu = vers_angle(centre, self.front, self.RAYON_ECRAN)
        for cohorte in self.ecran:
            if cohorte.disposition != "ligne":
                cohorte.transformer("ligne", rangs=2, quinconce=True)
                cohorte.ecarter(self.ECART)
        # placer les cohortes côte à côte
        largeurs = [math.ceil(len(c) / 2) * c.espacement_effectif() for c in self.ecran]
        bord = -sum(largeurs) / 2
        for cohorte, largeur in zip(self.ecran, largeurs):
            cohorte.avancer_vers(self._hors_du_chateau(
                vers_angle(milieu, self.front + math.pi / 2, bord + largeur / 2)))
            cohorte.cap = self.front
            bord += largeur
            self._noter(t, self._nom(cohorte), f"écran commun de {len(self.ecran)} cohortes face à la charge")

    def _directions(self, nombre, centre, archers, cataphractes):
        """Choisit les directions les plus dangereuses."""
        poids = menaces(centre, archers + cataphractes, lambda e: 1.0 if isinstance(e, Cavalry_Archer) else 3.0)
        # sans ennemi proche, garder surtout l'avant
        avant = secteur(cap_vers(centre, self.chateau))
        for ecart, part in ((0, 0.15), (4, 0.08), (-4, 0.08), (8, 0.03)):
            poids[(avant + ecart) % SECTEURS] += part
        directions = []
        for _ in range(nombre):
            # prendre le côté le plus dangereux
            k = max(range(SECTEURS), key=poids.__getitem__)
            directions.append(angle_secteur(k))
            # baisser son danger pour choisir ailleurs ensuite
            for ecart, reste in ((0, 0.02), (1, 0.5), (-1, 0.5), (2, 0.8), (-2, 0.8)):
                poids[(k + ecart) % SECTEURS] *= reste
        return directions

    def _secourir(self, t, trebuchets, gardes, cataphractes):
        """Envoie les cohortes proches dégager un trébuchet."""
        self.ordres = {}
        for trebuchet in trebuchets:
            assaillants = [k for k in cataphractes if k.distance(trebuchet) < 2.5]
            if not assaillants:
                continue
            proches = sorted(gardes or self.cohortes, key=lambda c: trebuchet.distance_to_coords(*c.position()))
            for cohorte in proches[:self.SECOURS]:
                for u in cohorte.unites:
                    self.ordres[u] = min(assaillants, key=u.distance)
                self._noter(t, self._nom(cohorte), f"dégage un trébuchet, {len(assaillants)} cataphractaires au contact")
            return

    # ---- ordres de formation ---------------------------------------------------

    def _nom(self, cohorte):
        """Nom de la cohorte, pour le journal."""
        return f"cohorte {self.cohortes.index(cohorte) + 1}"

    def _serrer(self, cohorte):
        """Met la cohorte en bloc, boucliers serrés."""
        if cohorte.disposition != "bloc":
            cohorte.transformer("bloc")
        cohorte.ecarter(1.0)

    def _envoyer(self, cohorte, point):
        """Envoie la cohorte vers un point."""
        cohorte.avancer_vers(self._hors_du_chateau(point))
        cohorte.cap = self.cap        # l'orientation ne change rien au mur

    def _hors_du_chateau(self, point):
        """Garde le point hors de portée du château."""
        distance = 11.0 + self.MARGE_CHATEAU
        return point if math.dist(point, self.chateau) >= distance else point_a_distance(self.chateau, distance, point)

    # ---- à chaque pas ----------------------------------------------------------

    def _executer(self, engine, t, dt):
        """Fait bouger et combattre les unités."""
        parthes = engine.get_alive_units("PARTHIAN")
        self.siege.update(dt)
        for cohorte in self.cohortes:
            cohorte.update(dt)
            cohorte.combattre(parthes, self.LAISSE, self.ordres)
            self._contourner(cohorte)
        for trebuchet in self.siege.unites:
            self._servir(trebuchet, engine.castle, t)

    def _contourner(self, cohorte):
        """Fait le tour des trébuchets qui barrent la route."""
        trebuchets = self.siege.unites
        if not trebuchets:
            return
        centre = self.siege.position()
        rayon = max(c.distance_to_coords(*centre) for c in trebuchets) + self.LARGE
        for u in cohorte.unites:
            if u.destination and bloqueurs((u.x, u.y), u.destination, trebuchets, 0.7):
                ici = cap_vers(centre, (u.x, u.y))
                tour = math.remainder(cap_vers(centre, u.destination) - ici, 2 * math.pi)
                u.destination = vers_angle(centre, ici + math.copysign(0.7, tour), rayon)

    def _servir(self, trebuchet, chateau, t):
        """Déploie le trébuchet pour tirer sur le château."""
        trebuchet.target = chateau
        if self.phase == "siège" and trebuchet.is_in_range(chateau):
            trebuchet.destination = None
            if trebuchet.is_packed() and not trebuchet.is_transitioning():
                trebuchet.unpack(t)
