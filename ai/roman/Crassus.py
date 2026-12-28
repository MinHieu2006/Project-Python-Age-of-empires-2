"""Crassus, le général romain : l'anneau de cohortes.

Les trébuchets marchent au milieu de la légion, découpée en cohortes d'une dizaine
d'hommes. Deux fois par seconde, chaque cohorte reçoit un rôle :

- GARDE    elle tient un secteur autour des trébuchets et n'en change que si le danger
           s'est nettement déplacé (un cataphractaire compte trois fois plus qu'un archer).
- RÉSERVE  une cohorte attend derrière les trébuchets et prend le secteur laissé vide.
- SORTIE   elle va chasser des archers trop proches, sans dépasser sa laisse, et
           seulement si aucun cataphractaire ne peut la prendre de court.
- SECOURS  un cataphractaire touche presque un trébuchet : les cohortes les plus proches
           se jettent dessus. C'est le seul cas où l'on rompt les rangs.

Contre les flèches, une cohorte reste en bloc serré, pour le mur de boucliers. Quand des
cataphractaires arrivent, celles du côté menacé, et elles seules, s'étalent en une même
ligne en travers de leur route : un piétinement n'y touche qu'un homme ou deux.

MARCHE (halte si la légion n'est plus autour des trébuchets) -> SIÈGE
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

    TAILLE_COHORTE = 10
    COHORTE_MINIMUM = 3           # une cohorte plus petite rejoint sa voisine
    RAYON_GARDE = 4.0             # distance des gardes aux trébuchets
    RAYON_FLECHES = 6.0           # ... quand des archers sont en face : ils doivent rester plus loin
    RAYON_ECRAN = 5.5             # ... de l'écran, qui passe devant les gardes
    RAYON_RESERVE = 2.5           # ... et de la réserve, derrière
    LAISSE = 1.5                  # on frappe un ennemi à moins de ça de sa place, sans rompre les rangs
    ALERTE = 9.0                  # secondes : on se prépare à une charge qui peut arriver dans ce délai
    ECART = 2.0                   # espacement de l'écran, par rapport au bloc serré
    CHARGE_PAR_COHORTE = 5        # cataphractaires qu'une cohorte de l'écran peut arrêter
    HESITATION = 5.0              # temps minimum entre deux changements de secteurs ou d'écran
    VIRAGE = 0.8                  # rad : en dessous, le danger n'a pas vraiment changé de côté

    SORTIES = 2                   # cohortes dehors en même temps, pendant la marche
    SORTIES_SIEGE = 1             # ... pendant le siège : elles se relaient
    LAISSE_SORTIE = 8.0           # elles ne s'éloignent pas plus que ça des trébuchets
    FIDELITE = 4.0                # avance, en tuiles, de la cohorte déjà dehors sur les autres
    GARDES_MINIMUM = 2            # cohortes qui ne sortent jamais
    SECOURS = 2                   # cohortes envoyées dégager un trébuchet

    LARGE = 1.0                   # on contourne les trébuchets à cette distance
    COUVERTURE = 0.5              # part de la légion qui doit être autour des trébuchets pour qu'ils avancent
    MARGE_TIR = 1.0               # on tire d'un peu plus près que la portée maximale
    MARGE_CHATEAU = 0.8           # les légionnaires restent hors de portée du château

    def _deployer(self, engine):
        romains = engine.get_alive_units("ROMAN")
        trebuchets = [u for u in romains if isinstance(u, Trebuchet)]
        legionnaires = [u for u in romains if not isinstance(u, Trebuchet)]
        self.chateau = (engine.castle.x, engine.castle.y)
        centre = barycentre(trebuchets or legionnaires)
        self.cap = cap_vers(centre, self.chateau)
        self.position_tir = point_a_distance(
            self.chateau, (trebuchets[0].range if trebuchets else 0) + 2.0 - self.MARGE_TIR, centre)
        # le tir doit partir avant le nul du moteur, déploiement de 11 s compris
        self.siege = Groupe(trebuchets, "ligne", cap=self.cap, espacement=1.3, frein=1.2)
        self.cohortes = self._decouper(legionnaires, centre)
        for cohorte in self.cohortes:
            cohorte.JEU = 1.0         # à dix, rouvrir les rangs coûte plus de temps que cela n'en fait gagner
        self.secteurs = []            # directions gardées...
        self.tenants = []             # ... et la cohorte qui tient chacune, ou None
        self.avances = set()          # cohortes avancées face à des archers
        self.ecran = []               # cohortes étalées, de droite à gauche
        self.front = None             # direction d'où vient la charge
        self.changement = {"secteurs": -99.0, "écran": -99.0}
        self.sorties = []             # cohortes dehors
        self.ordres = {}              # légionnaire -> le Parthe à dégager
        self.phase = "marche"

    def _decouper(self, legionnaires, centre):
        """Scinde la légion en parts égales, en tournant autour des trébuchets."""
        reste, cohortes = Groupe(legionnaires, "bloc", cap=self.cap, frein=1.0), []
        nombre = max(1, round(len(legionnaires) / self.TAILLE_COHORTE))
        for encore in range(nombre, 1, -1):
            taille = math.ceil(len(reste) / encore)
            tour = sorted(reste.unites, key=lambda u: math.remainder(
                cap_vers(centre, (u.x, u.y)) - self.cap, 2 * math.pi))
            part = set(tour[:taille])
            cohorte, reste = reste.scinder(lambda u: u in part)
            cohortes.append(cohorte)
        return cohortes + [reste]

    def _planifier(self, engine, t):
        self.siege.retirer_morts()
        self._completer_cohortes(t)
        trebuchets = self.siege.unites
        if not trebuchets:
            return
        parthes = engine.get_alive_units("PARTHIAN")
        archers = [p for p in parthes if isinstance(p, Cavalry_Archer)]
        cataphractes = [p for p in parthes if not isinstance(p, Cavalry_Archer)]
        legionnaires = [u for c in self.cohortes for u in c.unites]
        # un cataphractaire déjà en mêlée ne peut plus surprendre personne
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
        if self.phase != "marche":
            return
        # le premier à portée tire : un trébuchet coincé derrière ne doit pas bloquer les autres
        if math.dist(self.siege.centre, self.position_tir) < 0.6 and any(
                u.is_in_range(u.target) for u in trebuchets if u.target):
            self.phase = "siège"
            self.siege.figer()
            self._noter(t, "trébuchets", "en batterie, tir sur le château")
            return
        ici = self.siege.position()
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
        """Secondes avant qu'un cataphractaire puisse être là."""
        return min((k.distance_to_coords(*point) / k.speed for k in cataphractes), default=math.inf)

    def _faire_sortir(self, t, trebuchets, archers, libres):
        centre = self.siege.centre
        portee = lambda paquet: min(a.distance(c) for a in paquet for c in trebuchets)
        cibles = sorted((p for p in paquets(archers)
                         if math.dist(barycentre(p), centre) < self.LAISSE_SORTIE + 8.0),
                        key=lambda p: portee(p) - 0.3 * len(p))
        sorties = []
        for paquet in cibles[:self.SORTIES if self.phase == "marche" else self.SORTIES_SIEGE]:
            dispo = [c for c in self.cohortes if c not in sorties]
            if len(dispo) <= self.GARDES_MINIMUM:
                break
            cible = barycentre(paquet)
            # celle qui est déjà dehors continue, sauf si une autre est nettement mieux placée
            cohorte = min(dispo, key=lambda c: math.dist(c.position(), cible)
                          - (self.FIDELITE if c in self.sorties else 0.0))
            marge = 0.3 if portee(paquet) < 9.0 else 0.5      # ils tirent déjà : on ose davantage
            if self._delai(libres, cohorte.position()) < marge * self.ALERTE:
                continue
            sorties.append(cohorte)
            self._serrer(cohorte)
            distance = min(math.dist(centre, cible), self.LAISSE_SORTIE)
            self._envoyer(cohorte, point_a_distance(centre, distance, cible))
            self._noter(t, self._nom(cohorte), f"sortie : chasse {len(paquet)} archers à cheval")
        return sorties

    def _garder(self, t, gardes, archers, cataphractes):
        centre = self.siege.centre
        if self.phase == "marche":    # l'anneau est un peu en avance, pour ne pas barrer la route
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
        """Une cohorte avance face aux archers, sauf derrière l'écran, dont elle gênerait la ligne."""
        portee = 14.0 if cohorte in self.avances else 11.0
        poste = vers_angle(centre, angle, self.RAYON_GARDE)
        if any(a.distance_to_coords(*poste) < portee for a in archers) and (
                self.front is None or ecart_angulaire(angle, self.front) > math.pi / 3):
            self.avances.add(cohorte)
            return self.RAYON_FLECHES
        self.avances.discard(cohorte)
        return self.RAYON_GARDE

    def _repartir_secteurs(self, t, gardes, centre, archers, cataphractes):
        """Un secteur par cohorte, sauf la réserve. Les secteurs ne tournent que si le
        danger a nettement changé de côté ; un secteur vide va à la cohorte libre la plus proche."""
        n = max(1, len(self.cohortes) - 1)
        voulus = sorted(self._directions(n, centre, archers, cataphractes))
        if len(self.secteurs) != n:
            self.secteurs, self.tenants = voulus, [None] * n
        elif t - self.changement["secteurs"] >= self.HESITATION:
            # chacun glisse vers le nouveau secteur voisin du sien : personne ne se croise
            tours = [voulus[i:] + voulus[:i] for i in range(n)]
            voulus = min(tours, key=lambda tour: sum(map(ecart_angulaire, tour, self.secteurs)))
            if max(map(ecart_angulaire, voulus, self.secteurs)) > self.VIRAGE:
                self.secteurs, self.changement["secteurs"] = voulus, t
        self.tenants = [c if c in gardes else None for c in self.tenants]
        libres = [c for c in gardes if c not in self.tenants]
        while libres and None in self.tenants:
            i, cohorte = min(((i, c) for i, tenant in enumerate(self.tenants) if tenant is None for c in libres),
                             key=lambda ic: math.dist(ic[1].position(),
                                                      vers_angle(centre, self.secteurs[ic[0]], self.RAYON_GARDE)))
            self.tenants[i] = cohorte
            libres.remove(cohorte)

    def _former_ecran(self, t, centre, cataphractes):
        """Les cohortes du côté menacé forment ensemble une seule ligne en travers de la charge."""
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
            nombre = min(math.ceil(len(cataphractes) / self.CHARGE_PAR_COHORTE), math.ceil(len(tenants) / 2))
            cote = lambda ac: math.remainder(ac[0] - self.front, 2 * math.pi)
            self.ecran = [c for _, c in sorted(sorted(tenants, key=lambda ac: abs(cote(ac)))[:nombre], key=cote)]
        milieu = vers_angle(centre, self.front, self.RAYON_ECRAN)
        for cohorte in self.ecran:
            if cohorte.disposition != "ligne":
                cohorte.transformer("ligne", rangs=2, quinconce=True)
                cohorte.ecarter(self.ECART)
        largeurs = [math.ceil(len(c) / 2) * c.espacement_effectif() for c in self.ecran]
        bord = -sum(largeurs) / 2
        for cohorte, largeur in zip(self.ecran, largeurs):
            cohorte.avancer_vers(self._hors_du_chateau(
                vers_angle(milieu, self.front + math.pi / 2, bord + largeur / 2)))
            cohorte.cap = self.front
            bord += largeur
            self._noter(t, self._nom(cohorte), f"écran commun de {len(self.ecran)} cohortes face à la charge")

    def _directions(self, nombre, centre, archers, cataphractes):
        """Une direction par cohorte : la plus menacée d'abord, puis on baisse le danger
        autour d'elle pour que la suivante aille ailleurs."""
        poids = menaces(centre, archers + cataphractes, lambda e: 1.0 if isinstance(e, Cavalry_Archer) else 3.0)
        avant = secteur(cap_vers(centre, self.chateau))
        for ecart, part in ((0, 0.15), (4, 0.08), (-4, 0.08), (8, 0.03)):
            poids[(avant + ecart) % SECTEURS] += part
        directions = []
        for _ in range(nombre):
            k = max(range(SECTEURS), key=poids.__getitem__)
            directions.append(angle_secteur(k))
            for ecart, reste in ((0, 0.02), (1, 0.5), (-1, 0.5), (2, 0.8), (-2, 0.8)):
                poids[(k + ecart) % SECTEURS] *= reste
        return directions

    def _secourir(self, t, trebuchets, gardes, cataphractes):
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
        return f"cohorte {self.cohortes.index(cohorte) + 1}"

    def _serrer(self, cohorte):
        if cohorte.disposition != "bloc":
            cohorte.transformer("bloc")
        cohorte.ecarter(1.0)

    def _envoyer(self, cohorte, point):
        cohorte.avancer_vers(self._hors_du_chateau(point))
        cohorte.cap = self.cap        # le mur se moque de son orientation

    def _hors_du_chateau(self, point):
        distance = 11.0 + self.MARGE_CHATEAU
        return point if math.dist(point, self.chateau) >= distance else point_a_distance(self.chateau, distance, point)

    # ---- à chaque pas ----------------------------------------------------------

    def _executer(self, engine, t, dt):
        parthes = engine.get_alive_units("PARTHIAN")
        self.siege.update(dt)
        for cohorte in self.cohortes:
            cohorte.update(dt)
            cohorte.combattre(parthes, self.LAISSE, self.ordres)
            self._contourner(cohorte)
        for trebuchet in self.siege.unites:
            self._servir(trebuchet, engine.castle, t)

    def _contourner(self, cohorte):
        """Le moteur va tout droit et un légionnaire ne passe pas entre deux trébuchets :
        si l'un d'eux barre sa route, il fait le tour par le côté le plus court."""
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
        trebuchet.target = chateau
        if self.phase == "siège" and trebuchet.is_in_range(chateau):
            trebuchet.destination = None
            if trebuchet.is_packed() and not trebuchet.is_transitioning():
                trebuchet.unpack(t)
