"""Un groupe d'unités prêt pour la bataille.

Il ajoute à `Formation` :
- des places fixes pour chaque unité ;
- un mur de boucliers qui tient en marche ;
- le combat au corps à corps et le tir.
"""

import math

from engine.formations import DISPOSITIONS
from engine.formations.formation import Formation
from engine.formations.geometrie import assigner, barycentre, cap_vers, ecart_angulaire


class Groupe(Formation):
    """Une Formation qui sait aussi se battre."""

    VIREMENT = 0.6                # virage (rad) à partir duquel on se replace

    JEU = 2.2                     # on se range d'abord en rangs espacés
    SERRAGE = 0.5                 # vitesse à laquelle on se resserre
    PATIENCE = 12.0               # attente maximum des retardataires, en secondes

    def __init__(self, unites, disposition="ligne", frein=0.9, **options):
        super().__init__(unites, disposition, **options)
        self.frein = frein        # vitesse du groupe par rapport aux unités
        self._places = {}         # unité -> numéro de sa place
        self._cle = None          # état du groupe au dernier placement
        self._cap_places = None   # direction au dernier placement
        self._jeu = 1.0           # 1 = rangs serrés
        self._attente = 0.0       # secondes passées en rangs espacés

    def __len__(self):
        return len(self.unites)

    def vitesse_groupe(self):
        """Ralentit pour attendre les retardataires."""
        return super().vitesse_groupe() * self.frein * min(1.0, max(0.15, 1.4 - 0.4 * self.desordre()))

    def desordre(self):
        """Distance moyenne entre les unités et leur place."""
        return (sum(u.distance_to_coords(*p) for u, p in self._affectation) / len(self._affectation)
                if self._affectation else 0.0)

    def position(self):
        """Position réelle du groupe."""
        return barycentre(self.unites)

    def espacement_effectif(self):
        """Espace entre deux unités."""
        return super().espacement_effectif() * self._jeu

    def update(self, dt):
        """Avance le groupe et donne sa place à chacun."""
        self.retirer_morts()
        if not self.unites:
            self._affectation = []
            return
        # rangs ouverts : on se resserre peu à peu
        if self._jeu > 1.0:
            self._attente += dt
            if self.part_en_place(0.3) >= 0.9 or self._attente > self.PATIENCE:
                self._jeu = max(1.0, self._jeu - self.SERRAGE * dt)
        if self._jeu == 1.0:      # on avance une fois les rangs serrés
            self._avancer_centre(dt)
        self.phase += self.rotation * dt
        # calculer les places de la formation
        options = self._options_pour_disposition()
        if self.disposition == "ecran":
            self.cap = cap_vers(options["protege"], options["menace"])
        emplacements = DISPOSITIONS[self.disposition](
            len(self.unites), self.centre, self.cap, self.espacement_effectif(),
            **options)
        # refaire les places seulement si quelque chose change
        cle = (tuple(map(id, self.unites)), self.disposition, self.facteur_ecart)
        if (cle != self._cle or ecart_angulaire(self.cap, self._cap_places) > self.VIREMENT):
            if self._doit_se_ranger(cle):
                self._jeu, self._attente = self.JEU, 0.0
            self._cle, self._cap_places = cle, self.cap
            self._places = self._distribuer(emplacements)
        # envoyer chaque unité à sa place
        self._affectation = [(u, emplacements[self._places[id(u)]][:2])
                             for u in self.unites if id(u) in self._places]
        for unite, point in self._affectation:
            unite.destination = point

    def _doit_se_ranger(self, cle):
        """Vrai si la formation ou la direction change beaucoup."""
        return self._en_rangs() and (self._cle is None or self._cle[1] != cle[1]
                                     or ecart_angulaire(self.cap, self._cap_places) > self.VIREMENT)

    def _en_rangs(self):
        """Vrai si les unités sont au coude à coude."""
        return (self.espacement_demande is None and self.facteur_ecart == 1.0 and self.role_de is None
                and self.disposition in ("ligne", "bloc", "colonne", "ecran"))

    def _distribuer(self, emplacements):
        """Donne à chaque unité la place la plus proche."""
        numeros = {}
        for j, (x, y, _) in enumerate(emplacements):
            numeros.setdefault((x, y), j)
        if not self._en_rangs():
            return {id(u): numeros[p] for u, p in assigner(self.unites, emplacements, self.role_de)}

        # regrouper les places par rang
        cx, cy = math.cos(self.cap), math.sin(self.cap)
        rangs = {}
        for e in emplacements:
            rangs.setdefault(round(e[0] * cx + e[1] * cy, 2), []).append(e)
        places, debut = {}, 0
        # remplir les rangs de l'avant vers l'arrière
        for avance in sorted(rangs, reverse=True):
            rang = rangs[avance]
            for u, p in assigner(self.unites[debut:debut + len(rang)], rang):
                places[id(u)] = numeros[p]
            debut += len(rang)
        return places

    def _copie_avec(self, unites):
        """Même groupe, avec d'autres unités."""
        copie = Groupe(unites, self.disposition, frein=self.frein, centre=barycentre(unites),
                       cap=self.cap, espacement=self.espacement_demande, role_de=self.role_de,
                       **self.options)
        copie.facteur_ecart, copie.graine = self.facteur_ecart, self.graine
        copie.rotation, copie.phase = self.rotation, self.phase
        copie.ancre, copie.but, copie.en_position = self.ancre, self.but, self.en_position
        return copie

    def part_en_place(self, tolerance=0.5):
        """Part des unités en place, de 0 à 1."""
        if not self._affectation:
            return 0.0
        return (sum(u.distance_to_coords(*p) <= tolerance for u, p in self._affectation)
                / len(self._affectation))

    def combattre(self, ennemis, laisse, ordres={}):
        """Attaque les ennemis proches, sinon reste en formation."""
        for unite, poste in self._affectation:
            proche = min(ennemis, key=unite.distance, default=None)
            if proche is None:
                continue
            unite.target = proche
            # l'ordre du général passe avant l'ennemi proche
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
        """Tire sur la première cible à portée."""
        for unite, poste in self._affectation:
            unite.target = next((c for c in cibles if c.is_alive() and unite.is_in_range(c)), None)
            if unite.target and unite.can_attack(t) and unite.distance_to_coords(*poste) <= laisse:
                unite.destination = None
