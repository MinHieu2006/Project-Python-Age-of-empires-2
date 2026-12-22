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

import math
from ..geometrie import HAUTEUR_RANG_HEXA, repere_vers_carte, reseau_hexagonal

def emplacements(n, centre, cap, espacement, rangs=None, colonnes=None, **options):
    """Renvoie n emplacements (x, y, "tous") en bloc hexagonal compact."""
    if n <= 0:
        return []

    # --- 1. Dimensions du bloc -------------------------------------------
    # Les rangs sont plus rapprochés que les colonnes (x 0.866), donc un bloc
    # "carré" a un peu plus de rangs que ce que n suggère : rangs ~ sqrt(n/0.866).
    if colonnes is None:
        if rangs is None:
            rangs = max(1, round(math.sqrt(n / HAUTEUR_RANG_HEXA)))
        colonnes = math.ceil(n / rangs)
    colonnes = max(1, min(colonnes, n))
    rangs = math.ceil(n / colonnes)            # juste assez de rangs pour n unités

    # --- 2. Le réseau hexagonal complet ----------------------------------
    # rangs * colonnes points, rang 0 devant, chaque rang décalé d'un demi-pas.
    points = reseau_hexagonal(rangs, colonnes, espacement)

    # --- 3. Retirer les places en trop -----------------------------------
    # Elles sont toutes dans le dernier rang. On garde un bloc CONTIGU au
    # milieu de ce rang (on enlève des deux bouts) : il reste sur le réseau,
    # donc ses unités gardent leurs voisins et leur mur de boucliers.
    en_trop = rangs * colonnes - n
    if en_trop:
        dernier = points[-colonnes:]
        debut = en_trop // 2
        points = points[:-colonnes] + dernier[debut:debut + colonnes - en_trop]

    # --- 4. Recentrage sur le barycentre ---------------------------------
    moy_avant = sum(a for a, _ in points) / n
    moy_cote = sum(c for _, c in points) / n
    points = [(a - moy_avant, c - moy_cote) for a, c in points]

    # --- 5. Conversion vers la carte et rôle -----------------------------
    return [(x, y, "tous") for x, y in repere_vers_carte(points, centre, cap)]