"""Un groupe d'unités prêt pour la bataille.

`Formation` sait se ranger et se déplacer. `Groupe` ajoute ce dont un général a
besoin en plein combat, sans rien changer à `Formation` ni au moteur :

- chaque unité garde sa place tant que rien n'oblige à la changer ;
- le mur de boucliers tient en marche ;
- les unités peuvent quitter leur poste pour frapper, puis le reprennent.
"""

import math

from engine.formations import DISPOSITIONS
from engine.formations.formation import Formation
from engine.formations.geometrie import assigner, barycentre, cap_vers, ecart_angulaire


class Groupe(Formation):

    VIREMENT = 0.6                # rad : en dessous, un changement de cap ne redistribue pas les places

    JEU = 2.2                     # on se range d'abord au large (espacement x JEU)...
    SERRAGE = 0.5                 # ... puis on se resserre, de ce facteur par seconde
    PATIENCE = 12.0               # au bout de ce temps on se resserre même sans les retardataires

    def __init__(self, unites, disposition="ligne", frein=0.9, **options):
        super().__init__(unites, disposition, **options)
        self.frein = frein        # part de la vitesse des unités à laquelle avance le centre
        self._places = {}         # id(unité) -> numéro d'emplacement
        self._cle = None
        self._cap_places = None
        self._jeu = 1.0
        self._attente = 0.0       # secondes passées au large

    def __len__(self):
        return len(self.unites)

    def vitesse_groupe(self):
        """Le centre ralentit quand les unités sont loin de leur place : il attend les retardataires."""
        return super().vitesse_groupe() * self.frein * min(1.0, max(0.15, 1.4 - 0.4 * self.desordre()))

    def desordre(self):
        """Distance moyenne, en tuiles, entre les unités et leur place."""
        return (sum(u.distance_to_coords(*p) for u, p in self._affectation) / len(self._affectation)
                if self._affectation else 0.0)

    def position(self):
        """Là où sont vraiment les unités (`centre` est là où elles devraient être)."""
        return barycentre(self.unites)

    def espacement_effectif(self):
        return super().espacement_effectif() * self._jeu

    def update(self, dt):
        self.retirer_morts()
        if not self.unites:
            self._affectation = []
            return
        if self._jeu > 1.0:
            self._attente += dt
            if self.part_en_place(0.3) >= 0.9 or self._attente > self.PATIENCE:
                self._jeu = max(1.0, self._jeu - self.SERRAGE * dt)
        if self._jeu == 1.0:      # on ne part pas tant que les rangs ne sont pas faits
            self._avancer_centre(dt)
        self.phase += self.rotation * dt
        options = self._options_pour_disposition()
        if self.disposition == "ecran":
            self.cap = cap_vers(options["protege"], options["menace"])
        emplacements = DISPOSITIONS[self.disposition](
            len(self.unites), self.centre, self.cap, self.espacement_effectif(),
            **options)
        cle = (tuple(map(id, self.unites)), self.disposition, self.facteur_ecart)
        if (cle != self._cle or ecart_angulaire(self.cap, self._cap_places) > self.VIREMENT):
            if self._doit_se_ranger(cle):
                self._jeu, self._attente = self.JEU, 0.0
            self._cle, self._cap_places = cle, self.cap
            self._places = self._distribuer(emplacements)
        self._affectation = [(u, emplacements[self._places[id(u)]][:2])
                             for u in self.unites if id(u) in self._places]
        for unite, point in self._affectation:
            unite.destination = point

    def _doit_se_ranger(self, cle):
        """Seul un grand changement (naissance, demi-tour, autre disposition) oblige
        à rouvrir les rangs ; pour un mort, les voisins comblent le trou."""
        return self._en_rangs() and (self._cle is None or self._cle[1] != cle[1]
                                     or ecart_angulaire(self.cap, self._cap_places) > self.VIREMENT)

    def _en_rangs(self):
        """Rangs au coude à coude. Un groupe espacé n'a ni mur à garder ni rangs à rouvrir."""
        return (self.espacement_demande is None and self.facteur_ecart == 1.0 and self.role_de is None
                and self.disposition in ("ligne", "bloc", "colonne", "ecran"))

    def _distribuer(self, emplacements):
        """Le moteur déplace les unités dans l'ordre de sa liste : si celle de
        derrière bouge la première, elle bute sur celle de devant et le mur de
        boucliers s'ouvre. On donne donc les premiers rangs aux premières unités
        de la liste, et dans un rang chacun prend la place la plus proche."""
        numeros = {}
        for j, (x, y, _) in enumerate(emplacements):
            numeros.setdefault((x, y), j)
        if not self._en_rangs():
            return {id(u): numeros[p] for u, p in assigner(self.unites, emplacements, self.role_de)}

        cx, cy = math.cos(self.cap), math.sin(self.cap)
        rangs = {}
        for e in emplacements:
            rangs.setdefault(round(e[0] * cx + e[1] * cy, 2), []).append(e)
        places, debut = {}, 0
        for avance in sorted(rangs, reverse=True):
            rang = rangs[avance]
            for u, p in assigner(self.unites[debut:debut + len(rang)], rang):
                places[id(u)] = numeros[p]
            debut += len(rang)
        return places

    def _copie_avec(self, unites):
        copie = Groupe(unites, self.disposition, frein=self.frein, centre=barycentre(unites),
                       cap=self.cap, espacement=self.espacement_demande, role_de=self.role_de,
                       **self.options)
        copie.facteur_ecart, copie.graine = self.facteur_ecart, self.graine
        copie.rotation, copie.phase = self.rotation, self.phase
        copie.ancre, copie.but, copie.en_position = self.ancre, self.but, self.en_position
        return copie

    def part_en_place(self, tolerance=0.5):
        """Part des unités à leur poste, de 0 à 1. Plus sûr que `est_formee`, qu'une
        seule unité coincée derrière les autres empêche de devenir vraie."""
        if not self._affectation:
            return 0.0
        return (sum(u.distance_to_coords(*p) <= tolerance for u, p in self._affectation)
                / len(self._affectation))

    def combattre(self, ennemis, laisse, ordres={}):
        """À appeler après `update` : l'unité ne s'occupe que de la cible donnée par `ordres`,
        ou d'un ennemi à moins de `laisse` de son poste. Sinon elle rejoint ce poste, même
        si un ennemi la touche : c'est ce qui permet de décrocher d'une mêlée."""
        for unite, poste in self._affectation:
            proche = min(ennemis, key=unite.distance, default=None)
            if proche is None:
                continue
            unite.target = proche
            cible = ordres.get(unite)
            if cible is None or not cible.is_alive():
                cible = proche
                if proche.distance_to_coords(*poste) >= laisse:
                    continue
            if unite.is_in_contact(proche, tolerance=0.1):
                unite.destination = None
            else:
                unite.target, unite.destination = cible, (cible.x, cible.y)

    def tirer(self, t, cibles, laisse):
        """Pour des archers, après `update` : `cibles` va de la plus à la moins importante.
        On ne tire qu'à l'arrêt, donc seulement à moins de `laisse` de son poste : un
        archer dont le groupe s'en va s'en va aussi."""
        for unite, poste in self._affectation:
            unite.target = next((c for c in cibles if c.is_alive() and unite.is_in_range(c)), None)
            if unite.target and unite.can_attack(t) and unite.distance_to_coords(*poste) <= laisse:
                unite.destination = None
