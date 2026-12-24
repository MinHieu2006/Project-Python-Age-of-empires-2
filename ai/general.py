"""Ce que Crassus et Surena ont en commun.

Les deux généraux se règlent de la même façon (section 78.4 du sujet :
« Ideally, your variants will be parametrable, e.g. Crassus(aggressiveness=50,
blah=...) ») et tiennent le même journal. Seule la tactique les sépare, donc
seule la tactique est dans leur fichier.
"""


class General:

    # Nom de constante -> (valeur à agressivite=0, valeur à agressivite=100).
    # Chaque général remplit la sienne ; l'interpolation est linéaire.
    ECHELLE_AGRESSIVITE = {}

    PERIODE = 0.5                 # le général réfléchit toutes les 0.5 s

    def __init__(self, agressivite=50, **reglages):
        if not 0 <= agressivite <= 100:
            raise ValueError(f"agressivite doit etre entre 0 et 100, pas {agressivite}")
        for nom, (prudent, hardi) in self.ECHELLE_AGRESSIVITE.items():
            valeur = prudent + (hardi - prudent) * agressivite / 100.0
            setattr(self, nom, round(valeur) if isinstance(prudent, int) else valeur)
        for nom, valeur in reglages.items():
            if not nom.isupper() or not hasattr(type(self), nom):
                raise TypeError(f"{type(self).__name__} : réglage inconnu {nom!r}")
            # Un compte passé en flottant (PART_ECRAN=0.0) traverse sans bruit et
            # casse bien plus loin, dans un découpage de liste.
            attendu = type(getattr(type(self), nom))
            if not isinstance(valeur, attendu):
                raise TypeError(f"{type(self).__name__} : {nom} attend un "
                                f"{attendu.__name__}, pas {valeur!r}")
            setattr(self, nom, valeur)

        self.agressivite = agressivite
        self.prochaine_decision = 0.0
        self.journal = []
        self.dernier_plan = None

    def _noter(self, plan):
        """Une ligne de journal par changement de plan (lue par tests/visu_IA.py)."""
        if plan != self.dernier_plan:
            self.dernier_plan = plan
            self.journal.append(plan)
