"""
coin.py : formation en pointe de flèche (V), la pointe vers le cap.

BUT
    Romains : MARCHE EN POINTE. Légionnaires en pointe devant, trébuchets
    derrière : formation d'approche quand l'ennemi vient de face. Faiblesse :
    la cavalerie parthe (vitesse 1.35 à 1.44 contre 1.06) peut contourner et
    atteindre les trébuchets. L'IA doit passer en anneau avant.
    Parthes : pointe de charge des cataphractaires sur un trébuchet.

OPTIONS
    angle   ouverture du V en degrés (défaut 60)

RÔLES RENVOYÉS : "pointe" (les unités devant) et "arriere" (celles derrière,
par exemple les trébuchets), pour que la Formation y place les bonnes unités.
"""


from asyncio.windows_events import NULL


def emplacements(n, centre, cap, espacement, angle=60, **options):
    return NULL  # TODO