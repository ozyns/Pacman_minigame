"""
Tests automatiques du TP Le Labyrinthe hanté (fichier fourni).

    python tests_algos.py

Chaque test affiche OK ou ÉCHEC avec une explication. Les fonctions non encore
écrites sont signalées « à faire » sans arrêter les autres tests.
"""

import algos

# Petite carte de test : le chemin direct (ligne du milieu) traverse de la boue,
# le détour par le haut ne coûte que du sol.
#     0123456
CARTE = [
    "#######",   # 0
    "#.....#",   # 1
    "#.###.#",   # 2
    "#.bbb.#",   # 3
    "#######",   # 4
]
GRILLE = [list(l) for l in CARTE]
A, B = (3, 1), (3, 5)

resultats = {'ok': 0, 'echec': 0, 'a_faire': 0}


def test(nom, fonction):
    try:
        fonction()
        print(f"  OK      {nom}")
        resultats['ok'] += 1
    except NotImplementedError:
        print(f"  À FAIRE {nom}")
        resultats['a_faire'] += 1
    except AssertionError as e:
        print(f"  ÉCHEC   {nom} : {e}")
        resultats['echec'] += 1


def chemin_valide(grille, chemin, depart, arrivee):
    assert chemin, "aucun chemin renvoyé"
    assert chemin[0] == depart and chemin[-1] == arrivee, "le chemin doit aller de depart à arrivee (inclus)"
    for u, v in zip(chemin, chemin[1:]):
        assert abs(u[0] - v[0]) + abs(u[1] - v[1]) == 1, f"saut non autorisé entre {u} et {v}"
        assert grille[v[0]][v[1]] != '#', f"le chemin traverse un mur en {v}"


# --------------------------------------------------------------- Partie 1
def t_cout():
    assert algos.cout(GRILLE, (1, 1)) == 1, "le sol coûte 1"
    assert algos.cout(GRILLE, (3, 2)) == 5, "la boue coûte 5"


def t_voisins():
    v = set(algos.voisins(GRILLE, (1, 1)))
    assert v == {(1, 2), (2, 1)}, f"voisins de (1,1) attendus {{(1,2),(2,1)}}, obtenu {v}"
    v = set(algos.voisins(GRILLE, (3, 3)))
    assert v == {(3, 2), (3, 4)}, f"voisins de (3,3) attendus {{(3,2),(3,4)}}, obtenu {v}"


def t_reconstruire():
    parents = {(1, 2): (1, 1), (1, 3): (1, 2)}
    c = algos.reconstruire_chemin(parents, (1, 1), (1, 3))
    assert c == [(1, 1), (1, 2), (1, 3)], f"obtenu {c}"
    assert algos.reconstruire_chemin(parents, (1, 1), (9, 9)) == [], "case non atteinte -> []"


# --------------------------------------------------------------- Partie 2
def t_bfs():
    r = algos.bfs(GRILLE, A, B)
    chemin_valide(GRILLE, r.chemin, A, B)
    assert len(r.chemin) == 5, f"BFS doit prendre le chemin le plus COURT en cases (5), obtenu {len(r.chemin)}"
    assert r.cout == 16, f"coût attendu 5+5+5+1 = 16, obtenu {r.cout}"


def t_dijkstra():
    r = algos.dijkstra(GRILLE, A, B)
    chemin_valide(GRILLE, r.chemin, A, B)
    assert r.cout == 8, f"Dijkstra doit contourner la boue : coût 8 attendu, obtenu {r.cout}"
    assert r.explores and r.explores[0] == A, "explores doit commencer par la case de départ"


def t_dijkstra_impossible():
    g = [list(l) for l in ["#####", "#.#.#", "#####"]]
    r = algos.dijkstra(g, (1, 1), (1, 3))
    assert r.chemin == [] and r.cout == float('inf'), "sans chemin : chemin [] et coût inf"


def t_greedy():
    r = algos.greedy(GRILLE, A, B)
    chemin_valide(GRILLE, r.chemin, A, B)
    assert r.cout == 16, f"Greedy doit mesurer le coût réel du chemin choisi (16), obtenu {r.cout}"
    assert r.cout > algos.dijkstra(GRILLE, A, B).cout, "Greedy ne garantit pas l'optimalité"


# --------------------------------------------------------------- Partie 3
def t_manhattan():
    assert algos.manhattan((0, 0), (3, 4)) == 7
    assert algos.manhattan((5, 2), (1, 6)) == 8


def t_astar():
    r = algos.astar(GRILLE, A, B)
    chemin_valide(GRILLE, r.chemin, A, B)
    assert r.cout == 8, f"A* doit trouver le même coût optimal que Dijkstra (8), obtenu {r.cout}"


def t_astar_moins_de_noeuds():
    g = [list("#" * 30)] + [list("#" + "." * 28 + "#") for _ in range(20)] + [list("#" * 30)]
    d, a = (1, 1), (20, 28)
    nd = len(algos.dijkstra(g, d, a).explores)
    na = len(algos.astar(g, d, a).explores)
    assert na < nd / 2, f"sur un terrain dégagé A* devrait explorer bien moins que Dijkstra ({na} vs {nd})"


if __name__ == '__main__':
    print("Partie 1 — grille et graphe")
    test("cout", t_cout)
    test("voisins", t_voisins)
    test("reconstruire_chemin", t_reconstruire)
    print("Partie 2 — BFS, Dijkstra et Greedy Best-First")
    test("bfs", t_bfs)
    test("dijkstra", t_dijkstra)
    test("dijkstra sans chemin", t_dijkstra_impossible)
    test("greedy best-first", t_greedy)
    print("Partie 3 — A*")
    test("manhattan", t_manhattan)
    test("astar", t_astar)
    test("astar explore moins", t_astar_moins_de_noeuds)
    print(f"\n{resultats['ok']} OK, {resultats['echec']} échec(s), {resultats['a_faire']} à faire")
