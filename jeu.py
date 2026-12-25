"""
The Haunted Labyrinth — the game.
=================================================================

Run:   python jeu.py                    (five-level campaign)
       python jeu.py cartes/manoir.txt  (a single map)

Goal: collect every coin, then reach the exit without being caught.
Each ghost runs a different algorithm from algos.py:
    red    = Dijkstra
    orange = Greedy Best-First (estimated distance to the goal only)
    purple = A*

Five levels. Level 1 is the original board with all three ghosts; the four
after it are drawn as mazes, one faster than the last, each shaped so their
three ways of searching show. The score rewards coins, the cleared level and
speed. A level's points only count once you reach the exit.

Keys:
    Arrows / WASD    move (mud and water slow everyone down)
    E                show / hide the cells the ghosts explored
    C                RACE MODE: the three algorithms search side by side
    Space            (race mode) replay the animation
    H                A* with an inflated heuristic (weight 3) or normal (1)
    P                pause
    R                restart the level (restart the run after level 5)
    L                light / dark theme (live toggle)
    Alt+Enter        toggle fullscreen
    Esc              quit

Look: the "arcade" direction, in two palettes. Dark: #07070A page, white
walls, one acid accent. Light: #F2F2EC paper, ink walls, same accent darkened
so it stays readable. Fonts are bundled in polices/ : nothing to install.
Game logic is unchanged.
"""

import math
import os
import sys
import time
import pygame

import algos
from carte import charger_carte

TAILLE = 36                 # taille d'une case en pixels
HAUTEUR_HUD = 76
MARGE_PLATEAU = 24
LARGEUR_PANNEAU = 292
DELAI_JOUEUR = 110          # ms par unité de coût de terrain
DELAI_FANTOME = 230
ATTENTE_DEPART = 2000       # ms avant que les fantômes ne bougent
VITESSE_COURSE = 2          # cases explorées affichées par image en mode course

# --------------------------------------------------------------- palettes
# Deux palettes completes. Le dessin ne lit que les globales ci-dessous ;
# charger_palette() les reecrit, donc toute l'interface suit d'un coup.
THEMES = {
    'sombre': {
        'FOND': (7, 7, 10),              # #07070A
        'MUR': (242, 242, 236),          # #F2F2EC
        'ACIDE': (198, 255, 61),         # #C6FF3D
        'BLANC': (247, 247, 242),
        'GRIS': (154, 154, 164),         # #9A9AA4
        'GRIS_FONCE': (124, 124, 134),   # #7C7C86
        'REGLE': (27, 27, 35),           # #1B1B23
        'MUR_REMPLISSAGE': (26, 26, 34),
        'SLOT': (30, 30, 38),            # #1E1E26
        'ROUGE': (255, 59, 87),
        'OEIL': (247, 247, 242),
        'PUPILLE': (7, 7, 10),
        'SORTIE_FERMEE': (96, 100, 116),
        'ERREUR': (255, 120, 120),
        'TERRAIN': {
            'h': ((12, 24, 19), (34, 68, 52)),      # herbe : hachures 45 deg
            'b': ((22, 15, 12), (66, 42, 34)),      # boue  : hachures 135 deg
            '~': ((10, 18, 22), (32, 58, 68)),      # eau   : lignes horizontales
        },
        'COULEURS_ALGO': {
            'Dijkstra': (255, 59, 87),
            'Greedy Best-First': (255, 138, 43),
            'A*': (209, 79, 224),
        },
    },
    'clair': {
        'FOND': (242, 242, 236),         # #F2F2EC papier
        'MUR': (20, 20, 26),             # #14141A encre
        'ACIDE': (74, 117, 0),           # #4A7500 : l'acide pur est illisible sur papier
        'BLANC': (20, 20, 26),
        'GRIS': (107, 107, 116),         # #6B6B74
        'GRIS_FONCE': (138, 138, 146),   # #8A8A92
        'REGLE': (213, 213, 204),        # #D5D5CC
        'MUR_REMPLISSAGE': (20, 20, 26),
        'SLOT': (207, 207, 198),         # #CFCFC6
        'ROUGE': (196, 30, 58),          # #C41E3A
        'OEIL': (247, 247, 242),
        'PUPILLE': (20, 20, 26),
        'SORTIE_FERMEE': (107, 107, 116),   # la sortie fermee doit rester lisible sur papier
        'ERREUR': (176, 30, 40),
        'TERRAIN': {
            'h': ((226, 236, 226), (168, 190, 168)),
            'b': ((240, 228, 220), (200, 170, 152)),
            '~': ((222, 232, 238), (150, 176, 194)),
        },
        'COULEURS_ALGO': {
            'Dijkstra': (196, 30, 58),
            'Greedy Best-First': (198, 96, 8),
            'A*': (124, 47, 191),
        },
    },
}

THEME = 'sombre'


def charger_palette(nom):
    """Recopie une palette dans les globales lues par le dessin."""
    global THEME
    THEME = nom
    for cle, valeur in THEMES[nom].items():
        globals()[cle] = valeur


charger_palette('sombre')

# ------------------------------------------------------- campagne et score
PIECE_POINTS = 100          # par pièce ramassée
NIVEAU_POINTS = 500         # niveau terminé
BONUS_MAX = 500             # bonus de rapidité maximal
BONUS_PAR_SECONDE = 10      # ce que le bonus perd par seconde
DUREE_TRANSITION = 3600     # ms de la carte entre deux niveaux

# Chaque niveau : sa carte, sa vitesse de fantôme, et la ligne qui dit quoi
# regarder. Le nombre de fantômes vient de la carte (1, 2 puis 3 symboles F).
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


# Rythme des animations, en millisecondes. Dessin seulement : rien ici ne
# touche à la logique, ni au moment où un fantôme décide de bouger.
RYTHME_BOUCHE = 320
RYTHME_FLOTTEMENT = 880
RYTHME_JUPON = 620
RYTHME_PIECE = 1150
RYTHME_SORTIE = 900
DUREE_ECLAT = 420

ANGLE_DIRECTION = {'droite': 0.0, 'bas': math.pi / 2,
                   'gauche': math.pi, 'haut': -math.pi / 2}


def fmt(n):
    """1240 -> '1,240'."""
    return f"{int(n):,}"

ORDRE_ALGOS = ['Dijkstra', 'Greedy Best-First', 'A*']

# Une ligne par algorithme sous le panneau de course : ce que la carte montre.
LEGENDES_ALGO = {
    'Dijkstra': "Explores outward by cost. Always optimal, and it visits a lot "
                "of cells to be sure.",
    'Greedy Best-First': "Only looks at the distance left to go. Fast, and blind "
                         "to the wall in front of it.",
    'A*': "Cost so far plus an estimate of what is left. Optimal like Dijkstra, "
          "with fewer cells visited.",
}

DOSSIER = os.path.dirname(os.path.abspath(__file__))
POLICES = os.path.join(DOSSIER, 'polices')


class Fantome:
    def __init__(self, case, nom_algo):
        self.case = case
        self.nom_algo = nom_algo
        self.chemin = []
        self.explores = []
        self.prochain_pas = 0
        self.stats = None            # (noeuds explorés, coût, temps en ms)
        self.erreur = None


class Jeu:
    def __init__(self, fichier=None):
        if fichier is None:
            self.plan = [dict(n) for n in NIVEAUX]
        else:
            self.plan = [{'fichier': fichier, 'delai': DELAI_FANTOME,
                          'titre': 'CUSTOM MAP', 'idee': ''}]
        self.numero = 0
        self.fichier = self.plan[0]['fichier']
        pygame.init()
        pygame.display.set_caption("THE HAUNTED LABYRINTH  •  Arcade Pathfinding")
        grille, _ = charger_carte(self.fichier)
        self.lignes, self.colonnes = len(grille), len(grille[0])
        self.largeur_plateau = self.colonnes * TAILLE
        self.x_plateau = MARGE_PLATEAU
        self.y_plateau = 64
        self.taille_fenetre = (
            self.largeur_plateau + LARGEUR_PANNEAU + MARGE_PLATEAU * 3,
            self.lignes * TAILLE + self.y_plateau + HAUTEUR_HUD)
        self.plein_ecran = False
        self.fenetre = pygame.display.set_mode(self.taille_fenetre)
        self.ecran = pygame.Surface(self.taille_fenetre)
        self.charger_polices()
        self.horloge = pygame.time.Clock()
        self.poids_astar = 1.0
        self.theme = THEME
        self.voir_explores = False
        self._plateaux = {}
        self.maison = None
        self.score = 0
        self.historique = []
        self.charger_niveau(0)

    def charger_niveau(self, i):
        self.numero = i
        self.fichier = self.plan[i]['fichier']
        self.delai_fantome = self.plan[i]['delai']
        self.reinitialiser()

    def nouvelle_partie(self):
        self.score = 0
        self.historique = []
        self.charger_niveau(0)

    def score_affiche(self):
        return self.score + self.score_niveau

    def terminer_niveau(self):
        maintenant = pygame.time.get_ticks()
        secondes = max(0.0, (maintenant - self.debut_niveau) / 1000.0)
        bonus = max(0, BONUS_MAX - int(secondes) * BONUS_PAR_SECONDE)
        self.score_niveau += NIVEAU_POINTS + bonus
        self.score += self.score_niveau
        self.historique.append({'points': self.score_niveau, 'bonus': bonus,
                                'temps': secondes, 'pieces': self.nb_pieces})
        self.temps_transition = maintenant
        self.etat = 'fini' if self.numero + 1 >= len(self.plan) else 'transition'

    def basculer_theme(self):
        charger_palette('clair' if THEME == 'sombre' else 'sombre')
        self.theme = THEME
        self._plateaux = {}          # les plateaux sont pre-rendus : on vide le cache

    def basculer_plein_ecran(self):
        self.plein_ecran = not self.plein_ecran
        taille = (0, 0) if self.plein_ecran else self.taille_fenetre
        drapeaux = pygame.FULLSCREEN if self.plein_ecran else 0
        self.fenetre = pygame.display.set_mode(taille, drapeaux)

    def charger_polices(self):
        def p(nom, taille):
            return pygame.font.Font(os.path.join(POLICES, nom), taille)
        self.p_eyebrow = p('SpaceGrotesk-Bold.ttf', 10)
        self.p_titre = p('Anton-Regular.ttf', 34)
        self.p_label = p('SpaceGrotesk-Bold.ttf', 9)
        self.p_compte = p('Anton-Regular.ttf', 46)
        self.p_nom = p('SpaceGrotesk-Bold.ttf', 14)
        self.p_stat = p('JetBrainsMono-Regular.ttf', 11)
        self.p_cle = p('JetBrainsMono-Bold.ttf', 10)
        self.p_legende = p('SpaceGrotesk-Medium.ttf', 12)
        self.p_grand = p('Anton-Regular.ttf', 54)
        self.p_moyen = p('SpaceGrotesk-Bold.ttf', 15)
        self.p_texte = p('SpaceGrotesk-Medium.ttf', 13)
        self.p_colonne = p('SpaceGrotesk-Bold.ttf', 14)
        self.p_console = p('JetBrainsMono-Regular.ttf', 11)
        self.p_console_b = p('JetBrainsMono-Bold.ttf', 11)

    # ------------------------------------------------------------------ état
    def direction_ouverture(self):
        """Premiere direction ouverte depuis la case de depart : a droite, sinon en bas.

        Sert au dessin : le joueur ne doit pas commencer le nez dans un mur.
        """
        i, j = self.joueur
        for nom, (dl, dc) in (('droite', (0, 1)), ('bas', (1, 0)),
                              ('gauche', (0, -1)), ('haut', (-1, 0))):
            a, b = i + dl, j + dc
            if (0 <= a < self.lignes and 0 <= b < self.colonnes
                    and self.grille[a][b] != '#'):
                return nom
        return 'droite'

    def reinitialiser(self):
        self.grille, infos = charger_carte(self.fichier)
        self.maison = self.trouver_maison()
        self.joueur = infos['joueur']
        self.sortie = infos['sortie']
        self.pieces = set(infos['pieces'])
        self.nb_pieces = len(self.pieces)
        self.fantomes = [Fantome(c, ORDRE_ALGOS[i % len(ORDRE_ALGOS)])
                         for i, c in enumerate(infos['fantomes'])]
        self.t0 = pygame.time.get_ticks()
        self.prochain_mvt_joueur = 0
        self.etat = 'jeu'            # jeu, perdu, pause, course, transition, fini
        self.course = None
        self.derniere_case_joueur = None
        self.direction = self.direction_ouverture()
        self._plateaux = {}
        self.score_niveau = 0
        self.debut_niveau = self.t0
        self.flash = None
        self.temps_transition = 0

    def lancer_algo(self, nom, depart, arrivee):
        """Appelle l'algorithme de l'étudiant et mesure son temps."""
        fonction = algos.ALGORITHMES[nom]
        debut = time.perf_counter()
        if nom == 'A*':
            res = fonction(self.grille, depart, arrivee, poids=self.poids_astar)
        else:
            res = fonction(self.grille, depart, arrivee)
        ms = (time.perf_counter() - debut) * 1000
        return res, ms

    # -------------------------------------------------------------- fantômes
    def recalculer(self, f):
        try:
            res, ms = self.lancer_algo(f.nom_algo, f.case, self.joueur)
            f.chemin = list(res.chemin)
            f.explores = list(res.explores)
            f.stats = (len(res.explores), res.cout, ms)
            f.erreur = None
        except NotImplementedError as e:
            f.chemin, f.explores, f.stats = [], [], None
            f.erreur = str(e) or f"{f.nom_algo} à implémenter"

    def mettre_a_jour_fantomes(self, maintenant):
        changement = self.joueur != self.derniere_case_joueur
        self.derniere_case_joueur = self.joueur
        for f in self.fantomes:
            if changement or not f.chemin:
                self.recalculer(f)
            if maintenant - self.t0 < ATTENTE_DEPART or maintenant < f.prochain_pas:
                continue
            if len(f.chemin) >= 2 and f.chemin[0] == f.case:
                f.case = f.chemin[1]
                f.chemin = f.chemin[1:]
                f.prochain_pas = maintenant + self.delai_fantome * algos.COUTS[
                    self.grille[f.case[0]][f.case[1]]]
            if f.case == self.joueur:
                self.etat = 'perdu'

    # ---------------------------------------------------------------- joueur
    def mettre_a_jour_joueur(self, maintenant):
        if maintenant < self.prochain_mvt_joueur:
            return
        touches = pygame.key.get_pressed()
        dl = dc = 0
        if touches[pygame.K_UP] or touches[pygame.K_z] or touches[pygame.K_w]:
            dl = -1
        elif touches[pygame.K_DOWN] or touches[pygame.K_s]:
            dl = 1
        elif touches[pygame.K_LEFT] or touches[pygame.K_q] or touches[pygame.K_a]:
            dc = -1
        elif touches[pygame.K_RIGHT] or touches[pygame.K_d]:
            dc = 1
        if dl == dc == 0:
            return
        l, c = self.joueur[0] + dl, self.joueur[1] + dc
        if self.grille[l][c] == '#':
            return
        self.joueur = (l, c)
        self.direction = ('haut' if dl < 0 else 'bas' if dl > 0 else
                          'gauche' if dc < 0 else 'droite')
        self.prochain_mvt_joueur = maintenant + DELAI_JOUEUR * algos.COUTS[self.grille[l][c]]
        if self.joueur in self.pieces:
            self.pieces.discard(self.joueur)
            self.score_niveau += PIECE_POINTS
            self.flash = (maintenant, PIECE_POINTS, self.joueur)
        if self.joueur == self.sortie and not self.pieces:
            self.terminer_niveau()
        if self.etat == 'jeu' and any(f.case == self.joueur for f in self.fantomes):
            self.etat = 'perdu'

    # ---------------------------------------------------------- mode course
    def demarrer_course(self):
        depart = self.fantomes[0].case if self.fantomes else self.sortie
        resultats = []
        for nom in ORDRE_ALGOS:
            try:
                res, ms = self.lancer_algo(nom, depart, self.joueur)
                resultats.append((nom, res, ms, None))
            except NotImplementedError as e:
                resultats.append((nom, None, 0, str(e) or "à implémenter"))
        self.course = {'depart': depart, 'arrivee': self.joueur,
                       'resultats': resultats, 'k': 0}
        self.etat = 'course'

    # -------------------------------------------------------------- dessin
    def trouver_maison(self):
        """Repere la maison des fantomes : un bloc de 3x2 ferme, ouvert en haut."""
        g = self.grille
        for i in range(self.lignes - 3):
            for j in range(self.colonnes - 4):
                if not (g[i][j] == '#' and g[i][j + 1] == '#' and g[i][j + 2] == '.'
                        and g[i][j + 3] == '#' and g[i][j + 4] == '#'):
                    continue
                if g[i + 3][j] != '#' or g[i + 3][j + 4] != '#':
                    continue
                if any(g[i + 3][j + k] != '#' for k in range(5)):
                    continue
                ok = True
                for k in (1, 2):
                    if g[i + k][j] != '#' or g[i + k][j + 4] != '#':
                        ok = False
                    if any(g[i + k][j + m] == '#' for m in (1, 2, 3)):
                        ok = False
                if ok:
                    return (i, i + 2, j, j + 4)
        return None

    def construire_plateau(self, t):
        """Dessine une fois le fond du plateau (terrain + murs) à l'échelle t."""
        w, h = self.colonnes * t, self.lignes * t
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))

        # --- sols de terrain
        for i in range(self.lignes):
            for j in range(self.colonnes):
                ch = self.grille[i][j]
                if ch in TERRAIN:
                    surf.fill(TERRAIN[ch][0], pygame.Rect(j * t, i * t, t, t))

        # --- hachures, phase continue d'une case a l'autre
        pas = max(6, int(t * 0.23))
        for i in range(self.lignes):
            for j in range(self.colonnes):
                ch = self.grille[i][j]
                if ch not in TERRAIN:
                    continue
                couleur = TERRAIN[ch][1]
                x0, y0 = j * t, i * t
                surf.set_clip(pygame.Rect(x0, y0, t, t))
                if ch == '~':
                    c = (y0 // pas) * pas
                    while c <= y0 + t:
                        pygame.draw.line(surf, couleur, (x0, c), (x0 + t, c), 1)
                        c += pas
                elif ch == 'b':
                    c = ((x0 + y0 - t) // pas) * pas
                    while c <= x0 + y0 + t:
                        pygame.draw.line(surf, couleur, (x0, c - x0), (x0 + t, c - x0 - t), 1)
                        c += pas
                else:
                    c = ((x0 - y0 - t) // pas) * pas
                    while c <= x0 - y0 + t:
                        pygame.draw.line(surf, couleur, (x0, x0 - c), (x0 + t, x0 + t - c), 1)
                        c += pas
                surf.set_clip(None)

        # --- liseré du bloc de terrain : une ligne seulement sur les bords
        for i in range(self.lignes):
            for j in range(self.colonnes):
                ch = self.grille[i][j]
                if ch not in TERRAIN:
                    continue
                couleur = TERRAIN[ch][1]
                x0, y0 = j * t, i * t
                if i == 0 or self.grille[i - 1][j] != ch:
                    pygame.draw.line(surf, couleur, (x0, y0), (x0 + t, y0), 1)
                if i == self.lignes - 1 or self.grille[i + 1][j] != ch:
                    pygame.draw.line(surf, couleur, (x0, y0 + t - 1), (x0 + t, y0 + t - 1), 1)
                if j == 0 or self.grille[i][j - 1] != ch:
                    pygame.draw.line(surf, couleur, (x0, y0), (x0, y0 + t), 1)
                if j == self.colonnes - 1 or self.grille[i][j + 1] != ch:
                    pygame.draw.line(surf, couleur, (x0 + t - 1, y0), (x0 + t - 1, y0 + t), 1)

        # --- murs : blocs arrondis. On dessine deux fois l'union des cases :
        #     une fois gonflee pour le liseré, une fois pleine pour la masse.
        ep = max(2, int(round(t * 0.06)))
        rayon = max(3, int(round(t * 0.16)))
        cases_mur = [(i, j) for i in range(self.lignes) for j in range(self.colonnes)
                     if self.grille[i][j] == '#']
        for (i, j) in cases_mur:
            x, y = j * t, i * t
            pygame.draw.rect(surf, MUR, (x - ep, y - ep, t + 2 * ep, t + 2 * ep),
                             border_radius=rayon + ep)
        for (i, j) in cases_mur:
            x, y = j * t, i * t
            if j + 1 < self.colonnes and self.grille[i][j + 1] == '#':
                pygame.draw.rect(surf, MUR, (x + t - ep, y - ep, 2 * ep, t + 2 * ep))
            if i + 1 < self.lignes and self.grille[i + 1][j] == '#':
                pygame.draw.rect(surf, MUR, (x - ep, y + t - ep, t + 2 * ep, 2 * ep))
        if MUR_REMPLISSAGE:
            for (i, j) in cases_mur:
                x, y = j * t, i * t
                pygame.draw.rect(surf, MUR_REMPLISSAGE, (x, y, t, t), border_radius=rayon)
            for (i, j) in cases_mur:
                x, y = j * t, i * t
                if j + 1 < self.colonnes and self.grille[i][j + 1] == '#':
                    pygame.draw.rect(surf, MUR_REMPLISSAGE, (x + t - rayon, y, 2 * rayon, t))
                if i + 1 < self.lignes and self.grille[i + 1][j] == '#':
                    pygame.draw.rect(surf, MUR_REMPLISSAGE, (x, y + t - rayon, t, 2 * rayon))

        # --- porte de la maison des fantomes : une barre en travers du trou
        maison = self.maison
        if maison:
            (h0, h1, d0, d1) = maison
            milieu = (d0 + d1) // 2
            pygame.draw.rect(surf, SORTIE_FERMEE,
                             (milieu * t + t // 4, h0 * t + t // 2 - 2,
                              t // 2, 4), border_radius=2)

        # --- cadre
        pygame.draw.rect(surf, MUR, (1, 1, w - 2, h - 2), ep + 1)
        return surf

    def fond_plateau(self, t):
        if t not in self._plateaux:
            self._plateaux[t] = self.construire_plateau(t)
        return self._plateaux[t]

    def dessiner_grille(self, x0, y0, t, explores=None, chemins=None, entites=True):
        self.ecran.blit(self.fond_plateau(t), (x0, y0))

        if explores:
            voile = pygame.Surface((t, t), pygame.SRCALPHA)
            for couleur, cases in explores:
                voile.fill((*couleur, 62))
                for (i, j) in cases:
                    self.ecran.blit(voile, (x0 + j * t, y0 + i * t))
        if chemins:
            for couleur, chemin in chemins:
                if len(chemin) >= 2:
                    pts = [(x0 + j * t + t // 2, y0 + i * t + t // 2) for i, j in chemin]
                    pygame.draw.lines(self.ecran, couleur, False, pts, max(2, t // 10))
        if not entites:
            return

        # --- pièces : elles respirent, chacune à son rythme
        for (i, j) in self.pieces:
            centre = (x0 + j * t + t // 2, y0 + i * t + t // 2)
            souffle = math.sin(self.phase(RYTHME_PIECE, i * 0.9 + j * 0.6))
            r = max(3, int(t * 0.2 + souffle * t * 0.035))
            pygame.draw.circle(self.ecran, ACIDE, centre, r, max(2, int(t * 0.055)))

        # --- éclat de la pièce qu'on vient de ramasser
        if self.flash and len(self.flash) > 2:
            age = pygame.time.get_ticks() - self.flash[0]
            if 0 <= age < DUREE_ECLAT:
                k = age / DUREE_ECLAT
                fi, fj = self.flash[2]
                centre = (x0 + fj * t + t // 2, y0 + fi * t + t // 2)
                pygame.draw.circle(self.ecran, ACIDE, centre,
                                   int(t * (0.2 + 0.5 * k)), max(1, int(3 * (1 - k))))

        # --- sortie
        si, sj = self.sortie
        ouvert = not self.pieces
        couleur_sortie = ACIDE if ouvert else SORTIE_FERMEE
        marge = int(t * 0.22)
        sortie = pygame.Rect(x0 + sj * t + marge, y0 + si * t + marge, t - 2 * marge, t - 2 * marge)
        pygame.draw.rect(self.ecran, couleur_sortie, sortie, 2, border_radius=2)
        pygame.draw.circle(self.ecran, couleur_sortie, sortie.center, max(2, int(t * 0.07)))
        if ouvert:
            souffle = int(round(4 + 4 * math.sin(self.phase(RYTHME_SORTIE))))
            pygame.draw.rect(self.ecran, ACIDE, sortie.inflate(souffle, souffle), 1,
                             border_radius=3)

        # --- fantômes
        for k, f in enumerate(self.fantomes):
            self.dessiner_fantome(x0, y0, t, f.case, COULEURS_ALGO[f.nom_algo], k,
                                  self.regard_fantome(f))

        # --- joueur
        pi, pj = self.joueur
        self.dessiner_joueur(x0, y0, t, pi, pj)

    def regard_fantome(self, f):
        """Direction vers laquelle le fantome se dirige, pour ses yeux. Lecture seule."""
        if len(f.chemin) >= 2:
            a, b = f.chemin[0], f.chemin[1]
            d = (b[0] - a[0], b[1] - a[1])
            if d != (0, 0):
                return d
        return (0, 0)

    def dessiner_fantome(self, x0, y0, t, case, couleur, rang=0, regard=(0, 0)):
        i, j = case
        x, y = x0 + j * t, y0 + i * t
        cx = x + t // 2
        cy = y + t // 2 + int(round(math.sin(self.phase(RYTHME_FLOTTEMENT, rang * 2.1))
                                    * t * 0.045))
        r = max(6, int(round(t * 0.30)))
        jupon = math.sin(self.phase(RYTHME_JUPON, rang * 1.3))
        ss = 4                                  # suréchantillonnage : bords nets
        m = 2 * r + 6
        surf = pygame.Surface((m * ss, m * ss), pygame.SRCALPHA)
        c = m * ss / 2.0
        rr = r * ss
        # corps : dôme + bas, puis la jupe en dents
        pygame.draw.circle(surf, couleur, (c, c - rr * 0.10), rr)
        pygame.draw.rect(surf, couleur, (c - rr, c - rr * 0.10, 2 * rr, rr * 1.10))
        pas = (2 * rr) / 3.0
        for k in range(3):
            gauche = c - rr + k * pas
            creux = c + rr + (rr * 0.30 if k % 2 == 0 else rr * 0.08) + jupon * rr * 0.10 * (1 if k % 2 == 0 else -1)
            pygame.draw.polygon(surf, couleur, [
                (gauche, c + rr * 0.98),
                (gauche + pas / 2, creux),
                (gauche + pas, c + rr * 0.98)])
        # yeux : ils regardent devant eux
        dx, dy = regard
        for ex in (c - rr * 0.40, c + rr * 0.40):
            pygame.draw.circle(surf, OEIL, (ex, c - rr * 0.18), rr * 0.30)
            pygame.draw.circle(surf, PUPILLE,
                               (ex + dx * rr * 0.16, c - rr * 0.18 + dy * rr * 0.16),
                               rr * 0.15)
        surf = pygame.transform.smoothscale(surf, (m, m))
        self.ecran.blit(surf, (int(cx - m / 2), int(cy - m / 2)))

    # ------------------------------------------------------------- animation
    def phase(self, periode, decalage=0.0):
        """Position dans un cycle, en radians. Ne sert qu'au dessin."""
        return 2 * math.pi * (pygame.time.get_ticks() % periode) / periode + decalage

    def joueur_bouge(self):
        """Vrai si le joueur vient de bouger. Comptabilite de dessin seulement."""
        maintenant = pygame.time.get_ticks()
        vue = (self.numero, self.joueur)
        if getattr(self, '_vue', None) != vue:
            if getattr(self, '_vue', None) is not None and self._vue[0] == vue[0]:
                self._dernier_pas = maintenant      # vraie case franchie
            self._vue = vue
        try:
            cout = algos.cout(self.grille, self.joueur) if self.joueur else 1
        except KeyError:
            cout = 1
        return maintenant - getattr(self, '_dernier_pas', -10 ** 9) < max(
            170, DELAI_JOUEUR * cout + 40)

    def ouverture_bouche(self):
        """Demi-angle de la bouche, en radians : il bat en marchant, se ferme a l'arret."""
        if not self.joueur_bouge():
            return 0.17
        return 0.17 + 0.45 * abs(math.sin(self.phase(RYTHME_BOUCHE)))

    def dessiner_joueur(self, x0, y0, t, i, j):
        cx = x0 + j * t + t // 2
        cy = y0 + i * t + t // 2
        r = max(6, int(round(t * 0.40)))
        base = ANGLE_DIRECTION[self.direction]
        ouverture = self.ouverture_bouche()
        ss = 4                                  # suréchantillonnage : bords nets
        m = 2 * r + 4
        surf = pygame.Surface((m * ss, m * ss), pygame.SRCALPHA)
        c = m * ss / 2.0
        rr = r * ss
        pts = [(c, c)]
        n = 48
        for k in range(n + 1):
            a = base + ouverture + (2 * math.pi - 2 * ouverture) * k / n
            pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
        pygame.draw.polygon(surf, BLANC, pts)
        surf = pygame.transform.smoothscale(surf, (m, m))
        self.ecran.blit(surf, (int(cx - m / 2), int(cy - m / 2)))

    # ------------------------------------------------------------- typographie
    def texte(self, s, x, y, couleur=BLANC, police=None):
        img = (police or self.p_texte).render(s, True, couleur)
        self.ecran.blit(img, (x, y))

    def texte_espace(self, s, x, y, couleur, police, esp=0):
        cx = x
        for ch in s:
            if ch != ' ':
                img = police.render(ch, True, couleur)
                self.ecran.blit(img, (cx, y))
                cx += img.get_width() + esp
            else:
                cx += police.size(' ')[0] + esp
        return cx

    def largeur_espace(self, s, police, esp=0):
        total = 0
        for ch in s:
            total += police.size(ch)[0] + esp
        return max(0, total - esp)

    # ------------------------------------------------------------------- HUD
    def dessiner_hud(self):
        px = self.x_plateau + self.largeur_plateau + MARGE_PLATEAU
        lw = LARGEUR_PANNEAU

        # --- titre, dans la colonne de droite
        y = 4
        self.texte_espace(f"LEVEL {self.numero + 1:02d} / {len(self.plan):02d}",
                          px, y, ACIDE, self.p_eyebrow, 3)
        y += 13
        img = self.p_titre.render("HAUNTED", True, BLANC)
        self.ecran.blit(img, (px, y))
        y += img.get_height() + 1
        pygame.draw.rect(self.ecran, ACIDE, (px, y, 44, 4))
        y += 22

        # --- collecte
        self.texte_espace("COINS", px, y, GRIS_FONCE, self.p_label, 2)
        y += 14
        total = self.nb_pieces - len(self.pieces)
        img_n = self.p_compte.render(f"{total:02d}", True, BLANC)
        self.ecran.blit(img_n, (px, y))
        x_slash = px + img_n.get_width() + 8
        img_s = self.p_compte.render("/", True, ACIDE)
        self.ecran.blit(img_s, (x_slash, y))
        self.ecran.blit(self.p_compte.render(f"{self.nb_pieces:02d}", True, BLANC),
                        (x_slash + img_s.get_width() + 8, y))
        y += img_n.get_height() + 2

        # --- une barre par pièce
        for k in range(self.nb_pieces):
            pygame.draw.rect(self.ecran, ACIDE if k < total else SLOT,
                             (px + k * 26, y, 20, 5))
        y += 26

        # --- score
        self.texte_espace("SCORE", px, y, GRIS_FONCE, self.p_label, 2)
        y += 14
        img_sc = self.p_titre.render(fmt(self.score_affiche()), True, BLANC)
        self.ecran.blit(img_sc, (px, y))
        if self.flash and pygame.time.get_ticks() - self.flash[0] < 900:
            self.ecran.blit(self.p_moyen.render(f"+{self.flash[1]}", True, ACIDE),
                            (px + img_sc.get_width() + 12,
                             y + img_sc.get_height() - 21))
        y += img_sc.get_height() + 4
        y = max(y, 300)

        # --- table des algorithmes
        pygame.draw.line(self.ecran, REGLE, (px, y), (px + lw, y))
        y += 16
        self.texte_espace("WHY THEY FOLLOW YOU", px, y, GRIS_FONCE, self.p_label, 2)
        y += 24
        for f in self.fantomes:
            couleur = COULEURS_ALGO[f.nom_algo]
            pygame.draw.rect(self.ecran, couleur, (px, y + 4, 7, 7))
            if f.erreur:
                self.ecran.blit(self.p_texte.render(f"{f.nom_algo} : {f.erreur}", True, couleur), (px + 17, y))
            elif f.stats:
                n, c, ms = f.stats
                self.ecran.blit(self.p_nom.render(f.nom_algo, True, BLANC), (px + 17, y))
                self.ecran.blit(self.p_stat.render(f"{n} NODES · COST {c:g} · {ms:.1f} MS", True, GRIS),
                                (px + 17, y + 22))
            else:
                self.ecran.blit(self.p_texte.render(f"{f.nom_algo} : -", True, couleur), (px + 17, y))
            y += 46
            pygame.draw.line(self.ecran, REGLE, (px, y), (px + lw, y))
            y += 18

        if self.etat == 'pause':
            self.texte_espace("PAUSE", px, 600, ACIDE, self.p_moyen, 3)

        # --- bandeau de touches
        bas = self.lignes * TAILLE + self.y_plateau
        pygame.draw.rect(self.ecran, FOND, (0, bas, self.ecran.get_width(), HAUTEUR_HUD))
        pygame.draw.line(self.ecran, REGLE, (0, bas), (self.ecran.get_width(), bas))
        y_leg = bas + 32
        self.texte_espace("ARROWS / WASD", 24, y_leg + 1, BLANC, self.p_nom, 2)
        x = 24 + self.largeur_espace("ARROWS / WASD", self.p_nom, 2) + 26
        for i, (touche, libelle) in enumerate([("E", "explore"), ("C", "compare"),
                                               ("H", "heuristic"), ("P", "pause"),
                                               ("R", "restart"), ("L", "theme"),
                                               ("ALT+ENTER", "fullscreen")]):
            if i:
                self.ecran.blit(self.p_stat.render("/", True, ACIDE), (x, y_leg + 2))
                x += 18
            img = self.p_cle.render(touche, True, FOND)
            w = img.get_width() + 12
            h = img.get_height() + 7
            pygame.draw.rect(self.ecran, BLANC, (x, y_leg - 3, w, h), border_radius=1)
            self.ecran.blit(img, (x + 6, y_leg))
            x += w + 8
            img2 = self.p_legende.render(libelle, True, GRIS)
            self.ecran.blit(img2, (x, y_leg))
            x += img2.get_width() + 20

    # ---------------------------------------------------------------- course
    def dessiner_course(self):
        self.ecran.fill(FOND)
        c = self.course
        marge = 12
        t = max(4, (self.ecran.get_width() - 4 * marge) // (3 * self.colonnes))
        largeur = t * self.colonnes
        termines = []
        for idx, (nom, res, ms, err) in enumerate(c['resultats']):
            x0 = marge + idx * (largeur + marge)
            y0 = 58
            couleur = COULEURS_ALGO[nom]
            titre = nom if nom != 'A*' else f"A* · WEIGHT {self.poids_astar:g}"
            self.ecran.blit(self.p_colonne.render(titre, True, couleur), (x0, 22))
            pygame.draw.line(self.ecran, REGLE, (x0, 46), (x0 + largeur, 46))
            if err:
                self.dessiner_grille(x0, y0, t, entites=False)
                self.ecran.blit(self.p_console.render(err, True, ERREUR),
                                (x0, y0 + t * self.lignes + 12))
                continue
            k = min(c['k'], len(res.explores))
            fini = k >= len(res.explores)
            chemins = [(couleur, res.chemin)] if fini else None
            self.dessiner_grille(x0, y0, t, explores=[(couleur, res.explores[:k])],
                                 chemins=chemins, entites=False)
            for case, coul in ((c['depart'], couleur), (c['arrivee'], ACIDE)):
                pygame.draw.circle(self.ecran, coul,
                                   (x0 + case[1] * t + t // 2, y0 + case[0] * t + t // 2),
                                   max(3, t // 2))
            yt = y0 + t * self.lignes + 14
            self.ecran.blit(self.p_console.render(f"NODES  {k:>4}", True, BLANC), (x0, yt))
            if fini:
                termines.append((len(res.explores), nom))
                self.ecran.blit(self.p_console.render(f"COST   {res.cout:g}", True, GRIS), (x0, yt + 18))
                self.ecran.blit(self.p_console.render(f"PATH   {len(res.chemin)}", True, GRIS), (x0, yt + 36))
                self.ecran.blit(self.p_console.render(f"TIME   {ms:.2f} MS", True, GRIS), (x0, yt + 54))
                yc = yt + 78
                for ligne in self.couper_texte(LEGENDES_ALGO[nom], self.p_texte, largeur):
                    self.ecran.blit(self.p_texte.render(ligne, True, GRIS), (x0, yc))
                    yc += 20
        if termines:
            n, nom = min(termines)
            self.ecran.blit(self.p_moyen.render(f"FEWEST NODES EXPLORED · {nom.upper()} · {n}", True, ACIDE),
                            (marge, self.ecran.get_height() - 64))
        self.ecran.blit(self.p_stat.render("SPACE RESTART    C BACK TO GAME    H A* WEIGHT", True, GRIS),
                        (marge, self.ecran.get_height() - 34))

    # -------------------------------------------------------------- overlays
    def voile(self, alpha):
        v = pygame.Surface(self.ecran.get_size(), pygame.SRCALPHA)
        v.fill((*FOND, alpha))
        self.ecran.blit(v, (0, 0))

    def dessiner_overlay(self, titre, sous_titre, couleur, alpha=222):
        self.voile(alpha)
        img = self.p_grand.render(titre, True, couleur)
        x = (self.ecran.get_width() - img.get_width()) // 2
        y = self.y_plateau + (self.lignes * TAILLE) // 2 - img.get_height() // 2
        self.ecran.blit(img, (x, y))
        hint = self.p_stat.render(sous_titre, True, GRIS)
        self.ecran.blit(hint, ((self.ecran.get_width() - hint.get_width()) // 2,
                               y + img.get_height() + 12))

    def couper_texte(self, texte, police, largeur):
        lignes, courante = [], ''
        for mot in texte.split():
            essai = (courante + ' ' + mot).strip()
            if police.size(essai)[0] <= largeur:
                courante = essai
            else:
                if courante:
                    lignes.append(courante)
                courante = mot
        if courante:
            lignes.append(courante)
        return lignes

    def dessiner_apercu(self, fichier, x, y, t):
        """Vignette d'un plateau : murs, terrain, pieces, sortie. Dessin seul."""
        grille, infos = charger_carte(os.path.join(DOSSIER, fichier))
        for i, rangee in enumerate(grille):
            for j, ch in enumerate(rangee):
                case = pygame.Rect(x + j * t, y + i * t, t, t).inflate(-1, -1)
                if ch == '#':
                    pygame.draw.rect(self.ecran, MUR, case)
                elif ch in TERRAIN:
                    pygame.draw.rect(self.ecran, TERRAIN[ch][1], case)
        for (i, j) in infos['pieces']:
            pygame.draw.rect(self.ecran, ACIDE,
                             (x + j * t + t // 2 - 1, y + i * t + t // 2 - 1, 2, 2))
        si, sj = infos['sortie']
        pygame.draw.rect(self.ecran, ACIDE, (x + sj * t + 1, y + si * t + 1, t - 2, t - 2), 1)
        pi, pj = infos['joueur']
        pygame.draw.circle(self.ecran, BLANC,
                           (x + pj * t + t // 2, y + pi * t + t // 2), max(2, t // 2 - 1))
        for (i, j) in infos['fantomes']:
            pygame.draw.circle(self.ecran, ROUGE,
                               (x + j * t + t // 2, y + i * t + t // 2), max(2, t // 3))

    def dessiner_interlude(self):
        self.ecran.fill(FOND)
        x = 220
        largeur = self.ecran.get_width() - 2 * x
        bas = self.ecran.get_height()

        if self.etat == 'transition':
            d = self.historique[-1]
            suivant = self.plan[self.numero + 1]
            y = 92
            self.texte_espace(f"LEVEL {self.numero + 1:02d} CLEARED", x, y, ACIDE,
                              self.p_eyebrow, 3)
            y += 34
            img = self.p_grand.render(fmt(d['points']), True, BLANC)
            self.ecran.blit(img, (x, y))
            self.ecran.blit(self.p_nom.render("POINTS", True, GRIS),
                            (x + img.get_width() + 14, y + img.get_height() - 24))
            y += img.get_height() + 10
            detail = (f"TIME {int(d['temps']) // 60:02d}:{int(d['temps']) % 60:02d}"
                      f"   ·   BONUS {fmt(d['bonus'])}   ·   TOTAL {fmt(self.score)}")
            self.ecran.blit(self.p_stat.render(detail, True, GRIS), (x, y))
            y += 44
            pygame.draw.line(self.ecran, REGLE, (x, y), (x + largeur, y))
            y += 26
            self.texte_espace("NEXT LEVEL", x, y, GRIS_FONCE, self.p_label, 2)
            y += 20
            self.ecran.blit(self.p_grand.render(f"{self.numero + 2:02d}", True, ACIDE),
                            (x, y))
            self.ecran.blit(self.p_titre.render(suivant['titre'], True, BLANC),
                            (x + 84, y + 14))
            y += 76
            for ligne in self.couper_texte(suivant['idee'], self.p_texte, largeur - 60):
                self.ecran.blit(self.p_texte.render(ligne, True, GRIS), (x, y))
                y += 22
            # --- le plateau suivant en vignette, et qui le garde
            yp = 466
            self.texte_espace("NEXT BOARD", x, yp - 24, GRIS_FONCE, self.p_label, 2)
            self.dessiner_apercu(suivant['fichier'], x, yp, 8)
            _, infos = charger_carte(os.path.join(DOSSIER, suivant['fichier']))
            cx = x + 25 * 8 + 40
            for k, case in enumerate(infos['fantomes']):
                algo = ORDRE_ALGOS[k]
                pygame.draw.rect(self.ecran, COULEURS_ALGO[algo], (cx, yp + 6 + k * 34, 9, 9))
                self.ecran.blit(self.p_nom.render(algo, True, BLANC), (cx + 20, yp + k * 34))
                self.ecran.blit(self.p_label.render(f"GHOST {k + 1}", True, GRIS_FONCE),
                                (cx + 20, yp + 18 + k * 34))
        else:
            y = 92
            self.texte_espace("RUN COMPLETE", x, y, ACIDE, self.p_eyebrow, 3)
            y += 34
            img = self.p_grand.render(fmt(self.score), True, BLANC)
            self.ecran.blit(img, (x, y))
            self.ecran.blit(self.p_nom.render("POINTS", True, GRIS),
                            (x + img.get_width() + 14, y + img.get_height() - 24))
            y += img.get_height() + 18
            pygame.draw.line(self.ecran, REGLE, (x, y), (x + largeur, y))
            y += 14
            for k, d in enumerate(self.historique):
                self.ecran.blit(self.p_stat.render(f"LEVEL {k + 1:02d}", True,
                                                   GRIS_FONCE), (x, y + 4))
                self.ecran.blit(self.p_nom.render(self.plan[k]['titre'], True, BLANC),
                                (x + 96, y))
                pts = self.p_nom.render(fmt(d['points']), True, ACIDE)
                self.ecran.blit(pts, (x + largeur - pts.get_width(), y))
                y += 28
                pygame.draw.line(self.ecran, REGLE, (x, y - 6), (x + largeur, y - 6))
            y += 16
            self.ecran.blit(self.p_stat.render("R PLAY AGAIN", True, GRIS), (x, y))
            # --- trois chiffres pour la course entiere
            y = 470
            total_temps = sum(d['temps'] for d in self.historique)
            total_pieces = sum(d.get('pieces', 0) for d in self.historique)
            stats = [("TOTAL TIME", f"{int(total_temps) // 60:02d}:{int(total_temps) % 60:02d}"),
                     ("COINS", fmt(total_pieces)),
                     ("LEVELS", f"{len(self.historique)} / {len(self.plan)}")]
            for k, (etiquette, valeur) in enumerate(stats):
                cx = x + k * 210
                self.texte_espace(etiquette, cx, y, GRIS_FONCE, self.p_label, 2)
                self.ecran.blit(self.p_titre.render(valeur, True, BLANC), (cx, y + 18))

        # --- progression de la campagne, sur toute la largeur
        n = len(self.plan)
        ecart = 8
        seg = (largeur - ecart * (n - 1)) // n
        for k in range(n):
            pygame.draw.rect(self.ecran, ACIDE if k <= self.numero else SLOT,
                             (x + k * (seg + ecart), bas - 104, seg, 6))
        # --- compte à rebours : la ligne se vide
        if self.etat == 'transition':
            reste = 1 - min(1.0, (pygame.time.get_ticks() - self.temps_transition)
                            / DUREE_TRANSITION)
            self.texte_espace("SPACE CONTINUE", x, bas - 76, GRIS_FONCE, self.p_label, 2)
            restant = DUREE_TRANSITION * reste / 1000.0
            img = self.p_stat.render(f"{restant:.1f}S", True, GRIS)
            self.ecran.blit(img, (x + largeur - img.get_width(), bas - 80))
            pygame.draw.rect(self.ecran, REGLE, (x, bas - 56, largeur, 3))
            pygame.draw.rect(self.ecran, ACIDE, (x, bas - 56, int(largeur * reste), 3))

    def dessiner(self):
        if self.etat == 'course':
            self.dessiner_course()
            return
        if self.etat in ('transition', 'fini'):
            self.dessiner_interlude()
            return
        self.ecran.fill(FOND)
        explores = None
        if self.voir_explores:
            explores = [(COULEURS_ALGO[f.nom_algo], f.explores) for f in self.fantomes]
        chemins = [(COULEURS_ALGO[f.nom_algo], f.chemin) for f in self.fantomes] if self.voir_explores else None
        self.dessiner_grille(self.x_plateau, self.y_plateau, TAILLE, explores, chemins)
        self.dessiner_hud()
        if self.etat == 'pause':
            self.dessiner_overlay("PAUSE", "P RESUME    R RESTART", BLANC, 190)
        elif self.etat == 'perdu':
            self.dessiner_overlay("CAUGHT", "R RESTART LEVEL", ROUGE)

    # -------------------------------------------------------------- boucle
    def gerer_evenement(self, ev):
        if ev.type == pygame.QUIT:
            return False
        if ev.type != pygame.KEYDOWN:
            return True
        if ev.key == pygame.K_RETURN and ev.mod & pygame.KMOD_ALT:
            self.basculer_plein_ecran()
            return True
        if ev.key == pygame.K_ESCAPE:
            return False
        if ev.key == pygame.K_l:
            self.basculer_theme()
            return True
        if self.etat in ('transition', 'fini'):
            if ev.key == pygame.K_SPACE and self.etat == 'transition':
                self.charger_niveau(self.numero + 1)
            elif ev.key == pygame.K_r:
                self.nouvelle_partie()
            return True
        if ev.key == pygame.K_r:
            self.reinitialiser()
        elif ev.key == pygame.K_e:
            self.voir_explores = not self.voir_explores
        elif ev.key == pygame.K_h:
            self.poids_astar = 3.0 if self.poids_astar == 1.0 else 1.0
            for f in self.fantomes:
                self.recalculer(f)
            if self.etat == 'course':
                self.demarrer_course()
        elif ev.key == pygame.K_c:
            if self.etat == 'course':
                self.etat = 'jeu'
                self.prochain_mvt_joueur = pygame.time.get_ticks() + 300
            elif self.etat in ('jeu', 'pause'):
                self.demarrer_course()
        elif ev.key == pygame.K_SPACE and self.etat == 'course':
            self.course['k'] = 0
        elif ev.key == pygame.K_p and self.etat in ('jeu', 'pause'):
            self.etat = 'pause' if self.etat == 'jeu' else 'jeu'
        return True

    def tour(self):
        maintenant = pygame.time.get_ticks()
        if self.etat == 'jeu':
            self.mettre_a_jour_joueur(maintenant)
            if self.etat == 'jeu':
                self.mettre_a_jour_fantomes(maintenant)
        elif self.etat == 'course':
            self.course['k'] += VITESSE_COURSE
        elif self.etat == 'transition':
            if maintenant - self.temps_transition > DUREE_TRANSITION:
                self.charger_niveau(self.numero + 1)
        self.dessiner()
        largeur, hauteur = self.fenetre.get_size()
        facteur = min(largeur / self.ecran.get_width(),
                      hauteur / self.ecran.get_height())
        taille = (max(1, int(self.ecran.get_width() * facteur)),
                  max(1, int(self.ecran.get_height() * facteur)))
        image = (self.ecran if taille == self.ecran.get_size()
                 else pygame.transform.smoothscale(self.ecran, taille))
        self.fenetre.fill(FOND)
        self.fenetre.blit(image, ((largeur - taille[0]) // 2,
                                  (hauteur - taille[1]) // 2))
        pygame.display.flip()

    def lancer(self):
        continuer = True
        while continuer:
            for ev in pygame.event.get():
                continuer = self.gerer_evenement(ev) and continuer
            self.tour()
            self.horloge.tick(60)
        pygame.quit()


if __name__ == '__main__':
    fichier = sys.argv[1] if len(sys.argv) > 1 else 'cartes/manoir.txt'
    Jeu(fichier).lancer()
