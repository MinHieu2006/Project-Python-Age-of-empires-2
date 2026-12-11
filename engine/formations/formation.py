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


class Formation:
    def __init__(self, unites, disposition="ligne", centre=None, cap=0.0, espacement=None, role_de=None, **options):
        self.unites = list(unites) #liste d'unités à regrouper
        self.disposition = disposition #nom de la dispoition utilisé ("ligne", "cercle", "bloc"...).
        self.centre = centre
        self.cap = cap #angle en radians ; par défaut 0.
        self.espacement = espacement #par défaut espacement_minimal(unites); on le remonte s'il est trop petit.
        self.role_de = role_de #fonction unité -> role pour les formations mixtes (ex. anneau : trébuchet -> "centre", légionnaire -> "mur").
        self.options = options #passées telles quelles à la disposition.
        self.phase = 0.0
        self.but = None          # point que le centre cherche à atteindre
        self.en_position = False  # True = centre figé (ex. trébuchets qui tirent)

    # Mise à jour (appelée à chaque tick par le moteur / l'IA)
    def update(self, dt):
        """Fait vivre la formation pendant `dt` secondes de jeu.
        Voir la liste des 4 étapes en haut du fichier."""
        raise NotImplementedError  # TODO

    # Ordres de groupe
    def avancer_vers(self, point):
        """"Avance cette formation vers ce point."
        Change le but du centre ; le cap se met à jour vers ce point.
        La formation garde sa disposition en avançant."""
        raise NotImplementedError  # TODO

    def cercle(self, ancre, rayon=None, ouverture=360, rotation=0.0):
        """"Forme un cercle autour de ce point / cette unité."
        ancre     un point (x, y) OU une unité (le cercle la suit en bougeant).
        rayon     rayon en tuiles ; None = calculé selon le nombre d'unités.
        ouverture 360 = cercle complet, 180 = demi-cercle (encerclement partiel).
        rotation  angle ajouté à `phase` à chaque seconde : cercle tournant
                  (harcèlement des archers parthes).
        Revient à transformer("cercle", ...) avec ces options."""
        raise NotImplementedError  # TODO

    def bloquer(self, menace, protege, distance=3.0):
        """"Garde ces unités entre l'ennemi et cette unité, en bloquant le passage."
        Disposition "ecran" : les emplacements sont alignés sur un segment
        perpendiculaire à la droite (protégé -> menace), à `distance` du protégé,
        et recalculés à chaque tick car menace et protégé bougent."""
        raise NotImplementedError  # TODO

    def ecarter(self, facteur=2.0):
        """"Écarte cette formation." Multiplie l'espacement par `facteur`
        (sans descendre sous l'espacement minimal) ou passe en "dispersion"."""
        raise NotImplementedError  # TODO

    def transformer(self, nouvelle_disposition, **options):
        """"Transforme cette formation en une autre."
        Change la disposition active et réassigne les unités aux nouveaux
        emplacements ; le centre et les unités ne changent pas."""
        raise NotImplementedError  # TODO

    def scinder(self, critere):
        """"Scinde cette formation." Renvoie deux nouvelles Formation.
        critere : fonction unité -> True/False, ou un nombre (les N premières).
        Ex. séparer les cataphractaires des archers, ou une aile gauche."""
        raise NotImplementedError  # TODO


    def fusionner(self, autre):
        """"Fusionne ces deux formations." Absorbe les unités de `autre`
        (la formation `autre` n'est plus à utiliser ensuite) et recalcule."""
        raise NotImplementedError  # TODO


    def vitesse_groupe(self):
        """Vitesse du centre = vitesse de l'unité la plus lente du groupe."""
        raise NotImplementedError  # TODO

    def figer(self, actif=True):
        """Mode "en position" : le centre ne bouge plus. Sert quand les
        trébuchets se déploient (ils ne peuvent plus bouger pendant 11 s)."""
        raise NotImplementedError  # TODO