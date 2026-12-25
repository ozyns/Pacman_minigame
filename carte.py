"""
Chargement et génération des cartes (fichier fourni, rien à modifier).
"""

import random

SYMBOLES_SPECIAUX = {'P', 'F', 'S', 'o'}


def charger_carte(nom_fichier):
    """Lit une carte texte.

    Renvoie (grille, infos) où :
      grille : liste de listes de caractères ; les symboles P, F, S, o sont remplacés par '.'
      infos  : dict avec 'joueur' (case), 'fantomes' (liste de cases),
               'sortie' (case), 'pieces' (ensemble de cases)
    """
    with open(nom_fichier, encoding='utf-8') as f:
        lignes = [ligne.rstrip('\n') for ligne in f if ligne.strip()]
    largeur = max(len(l) for l in lignes)
    grille = []
    infos = {'joueur': None, 'fantomes': [], 'sortie': None, 'pieces': set()}
    for i, ligne in enumerate(lignes):
        rangee = list(ligne.ljust(largeur, '#'))
        for j, ch in enumerate(rangee):
            if ch == 'P':
                infos['joueur'] = (i, j)
            elif ch == 'F':
                infos['fantomes'].append((i, j))
            elif ch == 'S':
                infos['sortie'] = (i, j)
            elif ch == 'o':
                infos['pieces'].add((i, j))
            if ch in SYMBOLES_SPECIAUX:
                rangee[j] = '.'
        grille.append(rangee)
    return grille, infos


def generer_carte(lignes, colonnes, graine=0, prop_murs=0.20):
    """Carte aléatoire entourée de murs, avec des zones d'herbe, de boue et d'eau.

    Sert au banc d'essai (course.py) pour tester sur de grandes grilles.
    """
    rnd = random.Random(graine)
    grille = [['.' for _ in range(colonnes)] for _ in range(lignes)]
    # Taches de terrain : on pose des « blobs » rectangulaires.
    for terrain, nb in (('h', 12), ('b', 10), ('~', 6)):
        for _ in range(nb * lignes * colonnes // 2500 + 1):
            hl, hc = rnd.randint(2, lignes // 5 + 2), rnd.randint(2, colonnes // 5 + 2)
            l0, c0 = rnd.randrange(lignes), rnd.randrange(colonnes)
            for i in range(l0, min(lignes, l0 + hl)):
                for j in range(c0, min(colonnes, c0 + hc)):
                    grille[i][j] = terrain
    # Murs isolés.
    for i in range(lignes):
        for j in range(colonnes):
            if rnd.random() < prop_murs:
                grille[i][j] = '#'
    # Bordure.
    for i in range(lignes):
        grille[i][0] = grille[i][colonnes - 1] = '#'
    for j in range(colonnes):
        grille[0][j] = grille[lignes - 1][j] = '#'
    return grille


def cases_libres(grille):
    return [(i, j) for i, r in enumerate(grille) for j, ch in enumerate(r) if ch != '#']
