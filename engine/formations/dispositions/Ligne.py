"""
ligne.py : unités côte à côte sur un ou plusieurs rangs, face au cap.

BUT
    Front large. Utilisée par les deux camps.
    Romains : ligne de bataille à 2 ou 3 rangs EN QUINCONCE pour garder le
    mur de boucliers. ATTENTION : une ligne simple (1 rang) ou 2 rangs en
    grille carrée donnent 0 légionnaire protégé (mesuré). Pour le mur, il faut
    rangs >= 2 ET quinconce=True ET espacement ~ 0.41.
    Parthes : ligne de charge, pour que les cataphractaires arrivent ensemble.

OPTIONS
    rangs     nombre de rangs (défaut 1)
    quinconce décaler un rang sur deux d'un demi-espacement (défaut False)

RÔLES RENVOYÉS : "tous"
"""


from asyncio.windows_events import NULL


def emplacements(n, centre, cap, espacement, rangs=1, quinconce=False, **options):
    return NULL  # TODO