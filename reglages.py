"""
Toutes les valeurs du jeu : tailles, rythmes, points, noms de fichiers.

Rien d'autre que des constantes et un petit utilitaire de format. Un reglage
se change ici, et nulle part ailleurs.
"""
import math
import os

DOSSIER = os.path.dirname(os.path.abspath(__file__))
POLICES = os.path.join(DOSSIER, 'polices')

# --- fenetre et plateau
TAILLE = 36                 # cote d'une case, en pixels
HAUTEUR_HUD = 76
MARGE_PLATEAU = 24
LARGEUR_PANNEAU = 292

# --- rythme du jeu, en millisecondes
DELAI_JOUEUR = 110          # par unite de cout du terrain
DELAI_FANTOME = 230
ATTENTE_DEPART = 2000       # avant que les fantomes ne bougent
VITESSE_COURSE = 2          # cases explorees montrees par image, en comparaison

# --- score
PIECE_POINTS = 100          # par piece ramassee
NIVEAU_POINTS = 500         # niveau termine
BONUS_MAX = 500             # bonus de rapidite maximal
BONUS_PAR_SECONDE = 10      # ce que ce bonus perd par seconde
DUREE_TRANSITION = 3600     # ms de la carte entre deux niveaux

# Chaque niveau : sa carte, sa vitesse de fantome, et la ligne qui dit quoi
# regarder. Le nombre de fantomes vient de la carte (1, 2 puis 3 symboles F).
NIVEAUX = [
    {'fichier': 'cartes/niveau1.txt', 'delai': 340, 'titre': 'THE MANOR',
     'idee': "Your own board. Three ghosts: Dijkstra looks at 182 cells to be sure, "
             "A* at 131, Greedy at 24."},
    {'fichier': 'cartes/niveau2.txt', 'delai': 300, 'titre': 'THE WALL',
     'idee': "Greedy follows its nose into the pockets and loses four steps coming "
             "back out. Dijkstra and A* never backtrack."},
    {'fichier': 'cartes/niveau3.txt', 'delai': 280, 'titre': 'THE TRAP',
     'idee': "All three are here. Greedy loses eight steps in the dead ends while "
             "Dijkstra and A* walk straight in."},
    {'fichier': 'cartes/niveau4.txt', 'delai': 250, 'titre': 'THE MARSH',
     'idee': "Greedy crosses the water because it is the straight line: 92 against "
             "24. Dijkstra and A* take the dry route and still arrive first."},
    {'fichier': 'cartes/niveau5.txt', 'delai': 220, 'titre': 'THE HAUNTING',
     'idee': "All three at full speed, five coins, one-cell corridors. Greedy loses "
             "eight steps before it even sees you."},
]

# --- rythme des animations, en millisecondes. Dessin seulement : rien ici ne
#     touche a la logique, ni au moment ou un fantome decide de bouger.
RYTHME_BOUCHE = 320
RYTHME_FLOTTEMENT = 880
RYTHME_JUPON = 620
RYTHME_PIECE = 1150
RYTHME_SORTIE = 900
DUREE_ECLAT = 420

ANGLE_DIRECTION = {'droite': 0.0, 'bas': math.pi / 2,
                   'gauche': math.pi, 'haut': -math.pi / 2}

ORDRE_ALGOS = ['Dijkstra', 'Greedy Best-First', 'A*']

# Une ligne par algorithme sous l'ecran de comparaison.
LEGENDES_ALGO = {
    'Dijkstra': "Explores outward by cost. Always optimal, and it visits a lot "
                "of cells to be sure.",
    'Greedy Best-First': "Only looks at the distance left to go. Fast, and blind "
                         "to the wall in front of it.",
    'A*': "Cost so far plus an estimate of what is left. Optimal like Dijkstra, "
          "with fewer cells visited.",
}


def fmt(n):
    """1240 -> '1,240'."""
    return f"{int(n):,}"
