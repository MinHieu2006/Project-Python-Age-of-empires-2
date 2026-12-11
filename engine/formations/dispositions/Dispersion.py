"""
dispersion.py : unités éparpillées dans une zone, sans se toucher.

BUT
    Parthes : LEURRE. Les légionnaires de BEDLAM chassent chacun l'ennemi le
    plus proche, ce qui disloque leur formation et supprime leur mur de
    boucliers. À tester en simulation contre un Crassus plus malin.
    Sert aussi à écarter un groupe tassé qui se bloque lui-même.

ALÉATOIRE
    Les positions sont tirées au hasard. On NE PREND JAMAIS le module `random`
    global : on utilise le générateur `rng` passé en option (celui du moteur,
    engine.rng). Même graine = même bataille, ce qui permet de rejouer un
    résultat surprenant.

OPTIONS
    rayon  rayon de la zone (défaut : selon n et espacement)
    rng    random.Random du moteur

RÔLES RENVOYÉS : "tous"
"""


from asyncio.windows_events import NULL


def emplacements(n, centre, cap, espacement, rayon=None, rng=None, **options):
    return NULL  # TODO