"""Ce que Crassus et Surena ont en commun : réglages, rythme et journal.

Un général dit QUOI faire à des groupes (`ai/shared/groupe.py`), jamais où placer
chaque unité. Il réfléchit deux fois par seconde (`_planifier`) et ses groupes
sont mis à jour à chaque pas du moteur (`_executer`).
"""


class General:

    PERIODE = 0.5                 # le général réfléchit toutes les 0.5 s

    def __init__(self, **reglages):
        for nom, valeur in reglages.items():
            if not nom.isupper() or not hasattr(type(self), nom):
                raise TypeError(f"{type(self).__name__} : réglage inconnu {nom!r}")
            attendu = type(getattr(type(self), nom))
            if not isinstance(valeur, attendu):
                raise TypeError(f"{type(self).__name__} : {nom} attend un "
                                f"{attendu.__name__}, pas {valeur!r}")
            setattr(self, nom, valeur)

        self.phase = None
        self.journal = []             # (temps, décision), lu par tests/visu_IA.py
        self.prochaine_decision = 0.0
        self._derniers_ordres = {}
        self._temps = None

    def decide(self, engine):
        t = engine.current_time
        if self._temps is None or t < self._temps:      # première bataille, ou une nouvelle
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
        """Choisir la phase et donner leurs ordres aux groupes."""
        raise NotImplementedError

    def _executer(self, engine, t, dt):
        """À chaque pas : faire vivre les groupes et désigner les cibles."""
        raise NotImplementedError

    def _noter(self, t, sujet, ordre):
        """Une ligne de journal quand l'ordre donné à `sujet` change."""
        if self._derniers_ordres.get(sujet) != ordre:
            self._derniers_ordres[sujet] = ordre
            self.journal.append((round(t, 1), f"{sujet} : {ordre}"))
