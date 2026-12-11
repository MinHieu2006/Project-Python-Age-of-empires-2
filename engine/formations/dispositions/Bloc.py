"""
bloc.py : bloc compact en quinconce = la TORTUE romaine.

BUT
    Romains : maximiser le mur de boucliers. Utile pour approcher du château
    sous ses flèches, ou pour tenir contre les archers à cheval (flèches de 6
    à ~1 dégât). Ne protège PAS du corps à corps.

CONTRAINTES (mesurées sur le code des légionnaires)
    - Le mur exige >= 4 voisins à 0.42 ou moins : espacement 0.41, pas plus.
      À 0.50, plus personne n'est protégé.
    - Quinconce obligatoire (réseau hexagonal, geometrie.reseau_hexagonal).
      Bloc 5x5 en quinconce : 18/25 protégés ; en grille carrée : 9/25.
    - Les unités des coins/bords ont moins de voisins : l'effet est maximal
      sur un bloc assez épais.

OPTIONS
    rangs     nombre de rangs
    colonnes  nombre de colonnes (par défaut calculé pour rester presque carré)

RÔLES RENVOYÉS : "tous"
"""


from asyncio.windows_events import NULL


def emplacements(n, centre, cap, espacement, rangs=None, colonnes=None, **options):
    return NULL  # TODO