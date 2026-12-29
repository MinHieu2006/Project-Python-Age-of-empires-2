"""Ce que Crassus et Surena ont en commun."""

class General:
    """Base des deux généraux : réglages, rythme et journal."""

    PERIODE = 0.5                 # le général réfléchit toutes les 0.5 s

    def __init__(self, **reglages):
        """Modifie les réglages demandés, par exemple SORTIES=3."""
        for nom, valeur in reglages.items():
            # refuser un réglage qui n'existe pas
            if not nom.isupper() or not hasattr(type(self), nom):
                raise TypeError(f"{type(self).__name__} : réglage inconnu {nom!r}")
            attendu = type(getattr(type(self), nom))
            # refuser une valeur du mauvais type
            if not isinstance(valeur, attendu):
                raise TypeError(f"{type(self).__name__} : {nom} attend un "
                                f"{attendu.__name__}, pas {valeur!r}")
            setattr(self, nom, valeur)

        self.phase = None             # étape en cours, ex. marche ou charge
        self.journal = []             # (temps, décision)
        self.prochaine_decision = 0.0
        self._derniers_ordres = {}    # évite de noter deux fois le même ordre
        self._temps = None            # heure du dernier appel

    def decide(self, engine):
        """Appelée à chaque pas de la bataille."""
        t = engine.current_time
        if self._temps is None or t < self._temps:      # nouvelle bataille
            self.journal, self._derniers_ordres, self.prochaine_decision = [], {}, t
            self._deployer(engine)
            self._temps = t
        dt, self._temps = t - self._temps, t
        if t >= self.prochaine_decision:
            self.prochaine_decision = t + self.PERIODE
            self._planifier(engine, t)
        self._executer(engine, t, dt)

    def _deployer(self, engine):
        """Une seule fois, au début : former les groupes."""
        raise NotImplementedError

    def _planifier(self, engine, t):
        """Toutes les 0.5 s : donner les ordres."""
        raise NotImplementedError

    def _executer(self, engine, t, dt):
        """À chaque pas : déplacer les groupes et attaquer."""
        raise NotImplementedError

    def _noter(self, t, sujet, ordre):
        """Écrit dans le journal si l'ordre a changé."""
        if self._derniers_ordres.get(sujet) != ordre:
            self._derniers_ordres[sujet] = ordre
            self.journal.append((round(t, 1), f"{sujet} : {ordre}"))
