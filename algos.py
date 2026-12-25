"""
TP Le Labyrinthe hanté — algorithmes de recherche de chemin.
===========================================================

Vérifiez les algorithmes avec :   python tests_algos.py
Comparez-les dans le jeu :        touche C

Les trois algorithmes du jeu portent chacun une banniere, plus bas :
    DIJKSTRA ............ fantome rouge    optimal, par cout croissant
    GREEDY BEST-FIRST ... fantome orange   rapide, mais pas optimal
    A* .................. fantome violet   optimal, avec moins de cases vues

La carte est une grille : grille[ligne][colonne] contient un caractère.
Une case est repérée par un tuple (ligne, colonne).

    '#'  mur (infranchissable)
    '.'  sol        coût 1
    'h'  herbe      coût 2
    'b'  boue       coût 5
    '~'  eau        coût 10

Le coût d'un déplacement est le coût de la case dans laquelle on ENTRE.
Le coût d'un chemin [c0, c1, ..., cn] vaut donc cout(c1) + ... + cout(cn).
"""

import heapq
from collections import deque, namedtuple

MUR = '#'

COUTS = {
    '.': 1,
    'h': 2,
    'b': 5,
    '~': 10,
    'P': 1,
    'F': 1,
    'S': 1,
    'o': 1,
}

# Les 4 directions : haut, bas, gauche, droite.
DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]

# Résultat renvoyé par chaque algorithme :
#   chemin   : liste de cases de depart à arrivee (incluses), [] si aucun chemin
#   explores : liste des cases dans l'ordre où l'algorithme les a TRAITÉES
#              (sorties de la file / du tas). Sert à l'animation et aux statistiques.
#   cout     : coût total du chemin (float('inf') si aucun chemin)
# Exemple : return Resultat(chemin, explores, 12)
Resultat = namedtuple('Resultat', ['chemin', 'explores', 'cout'])


# ---------------------------------------------------------------------------
# Fonctions fournies
# ---------------------------------------------------------------------------

def cout_chemin(grille, chemin):
    """Coût total d'un chemin (fourni)."""
    if not chemin:
        return float('inf')
    return sum(cout(grille, c) for c in chemin[1:])


def dans_grille(grille, case):
    """Vrai si la case est à l'intérieur de la grille (fourni)."""
    l, c = case
    return 0 <= l < len(grille) and 0 <= c < len(grille[0])


def _cases_valides(grille, depart, arrivee):
    """Vérifie que les deux extrémités existent et ne sont pas des murs."""
    return all(
        dans_grille(grille, case) and grille[case[0]][case[1]] != MUR
        for case in (depart, arrivee)
    )


# ---------------------------------------------------------------------------
# Partie 1 — la grille vue comme un graphe
# ---------------------------------------------------------------------------

def cout(grille, case):
    """Renvoie le coût pour ENTRER dans la case (utilisez le dictionnaire COUTS)."""
    ligne, colonne = case
    return COUTS[grille[ligne][colonne]]


def voisins(grille, case):
    """Renvoie la liste des cases voisines franchissables (haut, bas, gauche, droite).

    Une voisine doit être dans la grille et ne pas être un mur.
    """
    ligne, colonne = case
    resultat = []
    for dl, dc in DIRECTIONS:
        voisin = (ligne + dl, colonne + dc)
        if (dans_grille(grille, voisin)
                and grille[voisin[0]][voisin[1]] != MUR):
            resultat.append(voisin)
    return resultat


def reconstruire_chemin(parents, depart, arrivee):
    """Reconstruit le chemin depart -> arrivee.

    parents[v] = la case d'où l'on vient quand on a atteint v.
    Renvoie [depart, ..., arrivee], ou [] si arrivee n'a jamais été atteinte.
    Indice : partez de arrivee, remontez les parents, puis inversez la liste.
    """
    if depart == arrivee:
        return [depart]
    if arrivee not in parents:
        return []

    chemin = [arrivee]
    while chemin[-1] != depart:
        precedent = parents.get(chemin[-1])
        if precedent is None:
            return []
        chemin.append(precedent)
    chemin.reverse()
    return chemin


# ---------------------------------------------------------------------------
# Partie 2 — BFS, Dijkstra et Greedy Best-First
# ---------------------------------------------------------------------------

def bfs(grille, depart, arrivee):
    """Parcours en largeur : trouve le chemin avec le moins de CASES (ignore les coûts).

    Utilisez une deque (file) : file.append(x) / file.popleft().
    Ajoutez chaque case à `explores` au moment où vous la sortez de la file.
    Le coût du chemin trouvé se calcule avec cout_chemin(grille, chemin).

    BFS traite les cases par nombre de déplacements depuis le départ. Il garantit
    donc le chemin le plus court en nombre de cases, mais pas le moins coûteux
    lorsque les terrains ont des coûts différents. Complexité : O(V + E).
    """
    if not _cases_valides(grille, depart, arrivee):
        return Resultat([], [], float('inf'))

    file = deque([depart])
    decouverts = {depart}
    parents = {}
    explores = []

    while file:
        case = file.popleft()
        explores.append(case)
        if case == arrivee:
            break
        for voisin in voisins(grille, case):
            if voisin not in decouverts:
                decouverts.add(voisin)
                parents[voisin] = case
                file.append(voisin)

    chemin = reconstruire_chemin(parents, depart, arrivee)
    return Resultat(
        chemin,
        explores,
        cout_chemin(grille, chemin) if chemin else float('inf'),
    )


# ===========================================================================
# DIJKSTRA - le fantome rouge
#   Explore par cout croissant depuis le depart : il traite toujours la case la
#   moins chere a atteindre, et s'arrete quand l'arrivee sort du tas.
#   Optimal : oui. Une case sortie du tas a son cout definitif, donc le chemin
#   trouve est le moins cher possible.
# ===========================================================================
def dijkstra(grille, depart, arrivee):
    """Dijkstra : trouve le chemin de coût total minimal.

    Utilisez un tas binaire : heapq.heappush(tas, (distance, case)) et
    distance, case = heapq.heappop(tas).
    Attention : une même case peut être plusieurs fois dans le tas ;
    ignorez-la si elle a déjà été traitée.
    Arrêtez-vous dès que l'arrivée sort du tas.

    Chaque priorité est le coût cumulé depuis le départ. Les coûts des cases
    devant être positifs, le premier retrait de l'arrivée du tas est optimal.
    Complexité : O((V + E) log V).
    """
    if not _cases_valides(grille, depart, arrivee):
        return Resultat([], [], float('inf'))

    distances = {depart: 0}
    parents = {}
    tas = [(0, depart)]
    explores = []
    traites = set()

    while tas:
        distance, case = heapq.heappop(tas)
        if case in traites:
            continue
        traites.add(case)
        explores.append(case)
        if case == arrivee:
            break

        for voisin in voisins(grille, case):
            nouvelle_distance = distance + cout(grille, voisin)
            if nouvelle_distance < distances.get(voisin, float('inf')):
                distances[voisin] = nouvelle_distance
                parents[voisin] = case
                heapq.heappush(tas, (nouvelle_distance, voisin))

    chemin = reconstruire_chemin(parents, depart, arrivee)
    return Resultat(
        chemin,
        explores,
        distances.get(arrivee, float('inf')),
    )


# ===========================================================================
# GREEDY BEST-FIRST - le fantome orange
#   Trie le tas sur la seule estimation du reste a parcourir : il fonce vers
#   l'arrivee sans regarder le cout deja paye.
#   Optimal : non. Il ignore les murs et les terrains chers qui sont sur la
#   ligne droite, donc son chemin peut etre long et couteux.
# ===========================================================================
def greedy(grille, depart, arrivee, h=None):
    """Greedy Best-First : développe d'abord la case la plus proche du but.

    Le tas est ordonné uniquement par h(case, arrivee), ici la distance de
    Manhattan. Le coût déjà parcouru n'influence pas le choix : cet algorithme
    est souvent rapide, mais ne garantit pas un chemin de coût minimal. Le coût
    retourné est néanmoins calculé avec les vrais coûts du terrain.
    """
    if not _cases_valides(grille, depart, arrivee):
        return Resultat([], [], float('inf'))
    if h is None:
        h = manhattan

    tas = [(h(depart, arrivee), depart)]
    decouverts = {depart}
    parents = {}
    couts_parcours = {depart: 0}
    explores = []

    while tas:
        _, case = heapq.heappop(tas)
        explores.append(case)
        if case == arrivee:
            break

        for voisin in voisins(grille, case):
            if voisin in decouverts:
                continue
            decouverts.add(voisin)
            parents[voisin] = case
            couts_parcours[voisin] = couts_parcours[case] + cout(grille, voisin)
            heapq.heappush(tas, (h(voisin, arrivee), voisin))

    chemin = reconstruire_chemin(parents, depart, arrivee)
    return Resultat(
        chemin,
        explores,
        couts_parcours.get(arrivee, float('inf')),
    )


# ---------------------------------------------------------------------------
# Partie 3 — A*
# ---------------------------------------------------------------------------

def manhattan(a, b):
    """Distance de Manhattan entre deux cases."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ===========================================================================
# A* - le fantome violet
#   Trie le tas sur g(n) + h(n) : le cout deja paye plus l'estimation du reste.
#   Optimal : oui avec le poids 1 et une heuristique admissible, parce qu'il ne
#   developpe jamais une case dont le cout ne peut plus s'ameliorer ; il voit
#   ainsi moins de cases que Dijkstra.
# ===========================================================================
def astar(grille, depart, arrivee, h=manhattan, poids=1.0):
    """A* : comme Dijkstra, mais le tas est trié par f(n) = g(n) + poids * h(n, arrivee).

    g(n) = coût du meilleur chemin connu de depart à n (comme dist dans Dijkstra).
    poids = 1 : heuristique normale ; poids = 3 : heuristique « gonflée » (partie bonus).

    Avec le poids 1 et une heuristique admissible (Manhattan multipliée par le
    coût minimum d'une case), A* reste optimal. Un poids supérieur favorise la
    direction du but et peut accélérer la recherche au prix de l'optimalité.
    En cas d'égalité sur f, le plus petit h est traité en premier pour départager
    les chemins en faveur de ceux qui avancent vers l'arrivée.
    Les entrées périmées du tas sont ignorées et une case peut être rouverte
    si un meilleur coût est découvert.
    """
    if not _cases_valides(grille, depart, arrivee):
        return Resultat([], [], float('inf'))

    distances = {depart: 0}
    parents = {}
    heuristique_depart = h(depart, arrivee)
    tas = [(poids * heuristique_depart, heuristique_depart, 0, depart)]
    explores = []

    while tas:
        _, _, distance, case = heapq.heappop(tas)
        if distance != distances.get(case):
            continue
        explores.append(case)
        if case == arrivee:
            break

        for voisin in voisins(grille, case):
            nouvelle_distance = distance + cout(grille, voisin)
            if nouvelle_distance < distances.get(voisin, float('inf')):
                distances[voisin] = nouvelle_distance
                parents[voisin] = case
                heuristique = h(voisin, arrivee)
                priorite = nouvelle_distance + poids * heuristique
                heapq.heappush(
                    tas,
                    (priorite, heuristique, nouvelle_distance, voisin),
                )

    chemin = reconstruire_chemin(parents, depart, arrivee)
    return Resultat(
        chemin,
        explores,
        distances.get(arrivee, float('inf')),
    )


# Table utilisee par le jeu et le banc d'essai (ne pas modifier).
# C'est ici que le jeu retrouve la fonction d'un fantome : le nom vient de
# ORDRE_ALGOS, et chaque fonction porte sa banniere plus haut dans ce fichier.
ALGORITHMES = {
    'Dijkstra': dijkstra,
    'Greedy Best-First': greedy,
    'A*': astar,
    'BFS': bfs,
}
