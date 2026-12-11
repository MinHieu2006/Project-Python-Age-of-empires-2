"""
colonne.py : unités les unes derrière les autres, sur peu de largeur.

BUT
    Se DÉPLACER de façon ordonnée. Utilisée par les deux camps pour les longs
    trajets. Elle est peu protectrice (très exposée sur les flancs) : l'IA doit
    passer à une autre disposition (ligne, bloc, anneau...) dès qu'une menace
    approche.

OPTIONS
    largeur nombre d'unités de front (défaut 2)

RÔLES RENVOYÉS : "tous"
"""


from asyncio.windows_events import NULL


def emplacements(n, centre, cap, espacement, largeur=2, **options):
    return NULL  # TODO