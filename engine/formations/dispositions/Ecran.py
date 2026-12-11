"""
ecran.py : unités placées ENTRE une menace et une unité à protéger.

BUT
    Implémente "garde ces unités entre l'ennemi et cette unité, en bloquant le
    passage". Utilisée par les deux camps.
    Parthes : cataphractaires entre les trébuchets romains et le château.
    Romains : légionnaires entre les cavaliers et les trébuchets.

COMMENT
    Les emplacements sont alignés sur un segment PERPENDICULAIRE à la droite
    (protégé -> menace), à `distance` du protégé. La Formation recalcule tout à
    chaque tick, car la menace et le protégé bougent. Le `cap` passé est donc
    l'angle protégé -> menace (calculé par la Formation avec geometrie.cap_vers).

OPTIONS
    protege   (x, y) de l'unité ou du point protégé
    menace    (x, y) de l'ennemi à bloquer
    distance  distance entre le protégé et l'écran (défaut 3.0)

RÔLES RENVOYÉS : "tous"
"""


from asyncio.windows_events import NULL


def emplacements(n, centre, cap, espacement, protege=None, menace=None, distance=3.0, **options):
    return NULL  # TODO