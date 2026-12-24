"""
formation.py : la classe Formation = un GROUPE d'unités qui se déplace et
se range ensemble.

RÔLE
    C'est l'objet que les IA manipulent. Une IA ne place JAMAIS les unités une
    par une : elle dit à la Formation quoi faire, et la Formation écrit une
    "destination" par unité (= une série d'ordres individuels).

    formation.py est commune aux deux IA : les Romains et les Parthes utilisent exactement la
    même classe, avec des dispositions différentes.

CE QUE LA FORMATION GARDE
    unites      liste des unités du groupe (les mortes sont retirées)
    disposition nom de la disposition active (donné par la fichier __init__.py)
    centre      (x, y), point autour duquel tout est placé
    cap         angle en radians, direction vers laquelle regarde le groupe
    espacement  distance entre unités (jamais sous espacement_minimal)
    phase       angle de rotation courant (pour le cercle tournant)
    options     paramètres propres à la disposition (rayon, rangs, ouverture...)

CE QU'ELLE FAIT À CHAQUE TICK (update)
    1. fait avancer le centre vers son but, à la vitesse de l'unité la PLUS
       LENTE (sinon la formation s'étire)
    2. demande les emplacements à la disposition active
    3. assigne chaque unité à un emplacement (geometrie.assigner)
    4. écrit unite.destination pour chacune
"""

import math
import random
from . import DISPOSITIONS
from .geometrie import assigner, barycentre, espacement_minimal

def _position(valeur):
    """Une unité (ou un bâtiment) -> son (x, y) actuel ; tout le reste est rendu tel quel.
    Permet à l'IA de passer une unité comme ancre, menace ou protégé : update
    relit sa position à jour à chaque appel."""
    if hasattr(valeur, "x") and hasattr(valeur, "y"):
        return (valeur.x, valeur.y)
    return valeur

class Formation:
    def __init__(self, unites, disposition="ligne", centre=None, cap=0.0, espacement=None, role_de=None, **options):
        self.unites = list(unites) #liste d'unités à regrouper
        self.disposition = disposition #nom de la dispoition utilisé ("ligne", "cercle", "bloc"...).
        self.centre = centre if centre is not None else (barycentre(self.unites) or (0.0, 0.0))
        self.cap = cap #angle en radians ; par défaut 0.
        self.espacement = espacement #par défaut espacement_minimal(unites); on le remonte s'il est trop petit.
        self.role_de = role_de #fonction unité -> role pour les formations mixtes (ex. anneau : trébuchet -> "centre", légionnaire -> "mur").
        self.options = options #passées telles quelles à la disposition.
        self.phase = 0.0
        self.but = None          # point que le centre cherche à atteindre
        self.en_position = False  # True = centre figé (ex. trébuchets qui tirent)
        self.espacement_demande = espacement
        self.facteur_ecart = 1.0 
        self.rotation = 0.0
        self.ancre = None
        self.graine = 0
        self._affectation = []

    # Mise à jour (appelée à chaque tick par le moteur / l'IA)

    def update(self, dt):
            """Fait vivre la formation pendant `dt` secondes de JEU (pas de temps réel,
            pour que ça marche à x2, x4...). En 5 étapes :

            1. retirer les unités mortes
            2. faire avancer le centre (vers le but, ou en suivant l'ancre)
            3. faire tourner la phase (cercle tournant)
            4. demander les emplacements à la disposition active
            5. assigner chaque unité à un emplacement et écrire sa destination
            """
            # 1. Les morts quittent la formation ; un groupe vide n'a plus rien à faire.
            self.retirer_morts()
            if not self.unites:
                self._affectation = []
                return
            # 2. Le centre
            self._avancer_centre(dt)
            # 3. La phase (reste à 0 tant qu'aucune rotation n'est demandée)
            self.phase += self.rotation * dt
            # 4. Les emplacements : appel de la disposition choisie.
            disposition = DISPOSITIONS[self.disposition]
            emplacements = disposition(len(self.unites), self.centre, self.cap, self.espacement_effectif(), **self._options_pour_disposition())
            # 5. Chaque unité reçoit un emplacement (celui qui lui évite de croiser les autres)
            #    et le moteur de déplacement s'occupe d'y aller.
            self._affectation = assigner(self.unites, emplacements, self.role_de)
            for unite, point in self._affectation:
                unite.destination = point

    #aide de pour update : retirer les morts, avancer le centre, calculer l'espacement, passer les options à la disposition.
    
    def _avancer_centre(self, dt):
        """Étape 2 : le centre suit l'ancre, ou marche vers le but à la vitesse du groupe."""
        if self.en_position:
            return                                      # centre figé
        if self.ancre is not None:
            if hasattr(self.ancre, "is_alive") and not self.ancre.is_alive():
                self.ancre = None                       # l'unité suivie est morte : on garde le dernier centre
            else:
                self.centre = _position(self.ancre)
                return
        if self.but is None:
            return
        dx, dy = self.but[0] - self.centre[0], self.but[1] - self.centre[1]
        distance = math.hypot(dx, dy)
        pas = self.vitesse_groupe() * dt                # distance parcourable pendant dt
        if distance <= pas:                             # on arrive : on se pose pile sur le but
            self.centre = self.but
            self.but = None
        else:
            self.centre = (self.centre[0] + dx / distance * pas, self.centre[1] + dy / distance * pas)

    def _options_pour_disposition(self):
        """Options à passer à la disposition : celles de l'IA, avec les unités
        remplacées par leur position actuelle, plus la phase et le hasard."""
        options = {cle: _position(valeur) for cle, valeur in self.options.items()}
        options["phase"] = self.phase                   # ignorée par les dispositions qui n'en ont pas besoin
        if self.disposition == "dispersion":
            options["rng"] = random.Random(self.graine)  # même graine = mêmes positions à chaque tick
        return options

    def espacement_effectif(self):
        """Espacement réellement utilisé : celui demandé, jamais sous le minimum.
        Le minimum est 2 x le plus grand rayon de collision, +0.01 de marge
        (pour des légionnaires : 0.41, ce qui garde le mur de boucliers).
        Pour les formations mixtes (anneau, coin), seul le rôle le plus nombreux
        compte : les trébuchets ont leur propre espacement dans la disposition.
        Recalculé à chaque appel : si le trébuchet meurt, le groupe se resserre."""
        minimum = espacement_minimal(self._unites_principales()) + 0.01
        demande = minimum if self.espacement_demande is None else self.espacement_demande
        return max(demande * self.facteur_ecart, minimum)

    def _unites_principales(self):
        if self.role_de is None:
            return self.unites
        par_role = {}
        for unite in self.unites:
            par_role.setdefault(self.role_de(unite), []).append(unite)
        return max(par_role.values(), key=len, default=[])

    # Ordres de groupe
    
    def avancer_vers(self, point):
        """"Avance cette formation vers ce point."
        Change le but du centre ; le cap se met à jour vers ce point.
        La formation garde sa disposition en avançant."""
        self.ancre = None                      # on ne suit plus personne (voir plus bas)
        self.but = point
        dx, dy = point[0] - self.centre[0], point[1] - self.centre[1]
        if math.hypot(dx, dy) > 1e-9:          # si on est déjà au but, atan2(0, 0) = 0 changerait le cap pour rien
            self.cap = math.atan2(dy, dx)

    def cercle(self, ancre, rayon=None, ouverture=360, rotation=0.0):
        """"Forme un cercle autour de ce point / cette unité."
        ancre     un point (x, y) OU une unité (le cercle la suit en bougeant).
        rayon     rayon en tuiles ; None = calculé selon le nombre d'unités.
        ouverture 360 = cercle complet, 180 = demi-cercle (encerclement partiel).
        rotation  angle ajouté à `phase` à chaque seconde : cercle tournant
                  (harcèlement des archers parthes).
        Revient à transformer("cercle", ...) avec ces options."""
        self.transformer("cercle", rayon=rayon, ouverture=ouverture)
        self.ancre = ancre                     # point (x, y) OU unité
        self.but = None                        # le centre ne marche plus vers un point
        self.rotation = rotation               # rad/s ; update fera phase += rotation * dt

    def bloquer(self, menace, protege, distance=3.0):
        """"Garde ces unités entre l'ennemi et cette unité, en bloquant le passage."
        Disposition "ecran" : les emplacements sont alignés sur un segment
        perpendiculaire à la droite (protégé -> menace), à `distance` du protégé,
        et recalculés à chaque tick car menace et protégé bougent."""
        self.transformer("ecran", menace=menace, protege=protege, distance=distance)
        self.ancre = protege                   # le centre suit le protégé
        self.but = None                        # le centre ne marche plus vers un point

    def ecarter(self, facteur=2.0):
        """"Écarte cette formation." Multiplie l'espacement par `facteur`
        (sans descendre sous l'espacement minimal) ou passe en "dispersion"."""
        self.facteur_ecart = facteur
        if facteur > 10.0:
            self.transformer("dispersion", rayon=None)  # rayon calculé selon le nombre d'unités
            self.ancre = None
            self.but = None

    def transformer(self, nouvelle_disposition, **options):
        """"Transforme cette formation en une autre."
        Change la disposition active et réassigne les unités aux nouveaux
        emplacements ; le centre et les unités ne changent pas."""
        self.ancre = None
        self.disposition = nouvelle_disposition
        self.options = options
        self.rotation = 0.0

    def scinder(self, critere):
        """"Scinde cette formation." Renvoie deux nouvelles Formation.
        critere : fonction unité -> True/False, ou un nombre (les N premières).
        Ex. séparer les cataphractaires des archers, ou une aile gauche."""
        if callable(critere):
            premier = [u for u in self.unites if critere(u)]
            reste = [u for u in self.unites if not critere(u)]
        else:                                   # un nombre : les N premières
            premier, reste = self.unites[:critere], self.unites[critere:]
        self.unites = []                        # cette formation est vidée
        return self._copie_avec(premier), self._copie_avec(reste)

    def _copie_avec(self, unites):
        """Même réglages, mais son centre est celui de SES unités."""
        copie = Formation(unites, self.disposition, centre=barycentre(unites), cap=self.cap,
                        espacement=self.espacement_demande, role_de=self.role_de,
                        graine=self.graine, **self.options)
        copie.facteur_ecart = self.facteur_ecart
        copie.rotation, copie.phase = self.rotation, self.phase
        copie.ancre, copie.but = self.ancre, self.but      # elles continuent vers le même but
        copie.en_position = self.en_position
        return copie

    def fusionner(self, autre):
        """"Fusionne ces deux formations." Absorbe les unités de `autre`
        (la formation `autre` n'est plus à utiliser ensuite) et recalcule."""
        self.unites += autre.unites
        autre.unites = []

    def vitesse_groupe(self):
        """Vitesse du centre = vitesse de l'unité la plus lente du groupe."""
        return min(unite.speed for unite in self.unites) if self.unites else 0.0

    def retirer_morts(self):
        """Retire de la liste les unités qui ne sont plus vivantes."""
        self.unites = [u for u in self.unites if u.is_alive()]

    def est_formee(self, tolerance=0.5):
        """True si chaque unité est à moins de `tolerance` tuile de son emplacement
        (au dernier update). Permet à l'IA d'attendre que le groupe soit en place."""
        return bool(self._affectation) and all(u.distance_to_coords(*point) <= tolerance for u, point in self._affectation)

    def figer(self, actif=True):
        """Mode "en position" : le centre ne bouge plus. Sert quand les
        trébuchets se déploient (ils ne peuvent plus bouger pendant 11 s)."""
        self.en_position = actif