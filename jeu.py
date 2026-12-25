"""
TP Le Labyrinthe hanté — le jeu.
=================================================================

Lancer :   python jeu.py                     (carte par défaut : cartes/manoir.txt)
           python jeu.py cartes/marais.txt

But : ramasser toutes les pièces puis atteindre la sortie sans être attrapé.
Chaque fantôme utilise un algorithme différent de algos.py :
    rouge  = Dijkstra
    orange = Greedy Best-First (priorité à la distance estimée au but)
    violet = A*

Touches :
    Flèches / ZQSD   se déplacer (la boue et l'eau ralentissent tout le monde)
    E                afficher / masquer les cases explorées par les fantômes
    C                MODE COURSE : les 3 algorithmes cherchent le joueur côte à côte
    Espace           (mode course) relancer l'animation
    H                A* avec heuristique gonflée (poids 3) ou normale (poids 1)
    P                pause
    R                recommencer
    L                thème clair / thème sombre (bascule en direct)
    Alt+Entrée        basculer en plein écran
    Échap            quitter

Habillage : direction « arcade », en deux palettes. Sombre : fond #07070A,
murs blancs, un seul accent acide. Clair : fond papier #F2F2EC, murs encre,
même accent assombri pour rester lisible. Les polices sont embarquées dans
polices/ : rien à installer. La logique du jeu est inchangée.
"""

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
        'SORTIE_FERMEE': (150, 150, 140),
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

ORDRE_ALGOS = ['Dijkstra', 'Greedy Best-First', 'A*']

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
    def __init__(self, fichier):
        self.fichier = fichier
        pygame.init()
        pygame.display.set_caption("LE LABYRINTHE HANTÉ  •  Arcade Pathfinding")
        grille, _ = charger_carte(fichier)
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
        self.reinitialiser()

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
    def reinitialiser(self):
        self.grille, infos = charger_carte(self.fichier)
        self.joueur = infos['joueur']
        self.sortie = infos['sortie']
        self.pieces = set(infos['pieces'])
        self.nb_pieces = len(self.pieces)
        self.fantomes = [Fantome(c, ORDRE_ALGOS[i % len(ORDRE_ALGOS)])
                         for i, c in enumerate(infos['fantomes'])]
        self.t0 = pygame.time.get_ticks()
        self.prochain_mvt_joueur = 0
        self.etat = 'jeu'            # 'jeu', 'gagne', 'perdu', 'pause', 'course'
        self.course = None
        self.derniere_case_joueur = None
        self._plateaux = {}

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
                f.prochain_pas = maintenant + DELAI_FANTOME * algos.COUTS[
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
        self.prochain_mvt_joueur = maintenant + DELAI_JOUEUR * algos.COUTS[self.grille[l][c]]
        self.pieces.discard(self.joueur)
        if self.joueur == self.sortie and not self.pieces:
            self.etat = 'gagne'
        if any(f.case == self.joueur for f in self.fantomes):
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

        # --- murs : masse pleine + contour
        ep = max(2, int(round(t * 0.054)))
        if MUR_REMPLISSAGE:
            for i in range(self.lignes):
                for j in range(self.colonnes):
                    if self.grille[i][j] == '#':
                        surf.fill(MUR_REMPLISSAGE, pygame.Rect(j * t, i * t, t, t))
        segments, sommets = [], set()
        for i in range(self.lignes):
            for j in range(self.colonnes):
                if self.grille[i][j] != '#':
                    continue
                x, y = j * t, i * t
                if i == 0 or self.grille[i - 1][j] != '#':
                    segments.append(((x, y), (x + t, y)))
                if i == self.lignes - 1 or self.grille[i + 1][j] != '#':
                    segments.append(((x, y + t), (x + t, y + t)))
                if j == 0 or self.grille[i][j - 1] != '#':
                    segments.append(((x, y), (x, y + t)))
                if j == self.colonnes - 1 or self.grille[i][j + 1] != '#':
                    segments.append(((x + t, y), (x + t, y + t)))
        for a, b in segments:
            pygame.draw.line(surf, MUR, a, b, ep)
            sommets.add(a)
            sommets.add(b)
        for p in sommets:
            pygame.draw.circle(surf, MUR, p, max(1, ep // 2))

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

        # --- pièces
        for (i, j) in self.pieces:
            centre = (x0 + j * t + t // 2, y0 + i * t + t // 2)
            pygame.draw.circle(self.ecran, ACIDE, centre, max(3, int(t * 0.2)), max(2, int(t * 0.055)))

        # --- sortie
        si, sj = self.sortie
        ouvert = not self.pieces
        couleur_sortie = ACIDE if ouvert else SORTIE_FERMEE
        marge = int(t * 0.22)
        sortie = pygame.Rect(x0 + sj * t + marge, y0 + si * t + marge, t - 2 * marge, t - 2 * marge)
        pygame.draw.rect(self.ecran, couleur_sortie, sortie, 2, border_radius=2)
        pygame.draw.circle(self.ecran, couleur_sortie, sortie.center, max(2, int(t * 0.07)))

        # --- fantômes
        for f in self.fantomes:
            self.dessiner_fantome(x0, y0, t, f.case, COULEURS_ALGO[f.nom_algo])

        # --- joueur
        pi, pj = self.joueur
        centre = (x0 + pj * t + t // 2, y0 + pi * t + t // 2)
        r = max(4, int(t * 0.21))
        pygame.draw.circle(self.ecran, ACIDE, centre, r + 2, 2)
        pygame.draw.circle(self.ecran, BLANC, centre, r)

    def dessiner_fantome(self, x0, y0, t, case, couleur):
        i, j = case
        x, y = x0 + j * t, y0 + i * t
        cx, cy = x + t // 2, y + t // 2
        r = max(5, int(t * 0.27))
        pygame.draw.circle(self.ecran, couleur, (cx, cy), r)
        pygame.draw.rect(self.ecran, couleur, (cx - r, cy, 2 * r, r))
        pas = (2 * r) / 3.0
        for k in range(3):
            gauche = cx - r + k * pas
            pygame.draw.polygon(self.ecran, couleur, [
                (gauche, cy + r - 1),
                (gauche + pas / 2, cy + r + max(2, r // 3)),
                (gauche + pas, cy + r - 1)])
        for ex in (cx - r // 2, cx + r // 2):
            pygame.draw.circle(self.ecran, FOND, (ex, cy - r // 4), max(2, r // 4))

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
        self.texte_espace("LE LABYRINTHE", px, y, ACIDE, self.p_eyebrow, 3)
        y += 13
        img = self.p_titre.render("HANTÉ", True, BLANC)
        self.ecran.blit(img, (px, y))
        y += img.get_height() + 1
        pygame.draw.rect(self.ecran, ACIDE, (px, y, 44, 4))
        y += 22

        # --- collecte
        self.texte_espace("COLLECTE DES PIÈCES", px, y, GRIS_FONCE, self.p_label, 2)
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
        y = max(y + 26, 300)

        # --- table des algorithmes
        pygame.draw.line(self.ecran, REGLE, (px, y), (px + lw, y))
        y += 16
        self.texte_espace("POURQUOI ILS TE SUIVENT", px, y, GRIS_FONCE, self.p_label, 2)
        y += 24
        for f in self.fantomes:
            couleur = COULEURS_ALGO[f.nom_algo]
            pygame.draw.rect(self.ecran, couleur, (px, y + 4, 7, 7))
            if f.erreur:
                self.ecran.blit(self.p_texte.render(f"{f.nom_algo} : {f.erreur}", True, couleur), (px + 17, y))
            elif f.stats:
                n, c, ms = f.stats
                self.ecran.blit(self.p_nom.render(f.nom_algo, True, BLANC), (px + 17, y))
                self.ecran.blit(self.p_stat.render(f"{n} NŒUDS · COÛT {c:g} · {ms:.1f} MS", True, GRIS),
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
        self.texte_espace("FLÈCHES / ZQSD", 24, y_leg + 1, BLANC, self.p_nom, 2)
        x = 24 + self.largeur_espace("FLÈCHES / ZQSD", self.p_nom, 2) + 26
        for i, (touche, libelle) in enumerate([("E", "explorer"), ("C", "comparer"),
                                               ("H", "heuristique"), ("P", "pause"),
                                               ("R", "rejouer"), ("L", "thème"),
                                               ("ALT+ENTRÉE", "plein écran")]):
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
            titre = nom if nom != 'A*' else f"A* · POIDS {self.poids_astar:g}"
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
            self.ecran.blit(self.p_console.render(f"NŒUDS  {k:>4}", True, BLANC), (x0, yt))
            if fini:
                termines.append((len(res.explores), nom))
                self.ecran.blit(self.p_console.render(f"COÛT   {res.cout:g}", True, GRIS), (x0, yt + 18))
                self.ecran.blit(self.p_console.render(f"CHEMIN {len(res.chemin)}", True, GRIS), (x0, yt + 36))
                self.ecran.blit(self.p_console.render(f"TEMPS  {ms:.2f} MS", True, GRIS), (x0, yt + 54))
        if termines:
            n, nom = min(termines)
            self.ecran.blit(self.p_moyen.render(f"PREMIER ARRIVÉ · {nom.upper()} · {n} NŒUDS", True, ACIDE),
                            (marge, self.ecran.get_height() - 64))
        self.ecran.blit(self.p_stat.render("ESPACE RELANCER    C RETOUR AU JEU    H POIDS DE A*", True, GRIS),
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

    def dessiner(self):
        if self.etat == 'course':
            self.dessiner_course()
            return
        self.ecran.fill(FOND)
        explores = None
        if self.voir_explores:
            explores = [(COULEURS_ALGO[f.nom_algo], f.explores) for f in self.fantomes]
        chemins = [(COULEURS_ALGO[f.nom_algo], f.chemin) for f in self.fantomes] if self.voir_explores else None
        self.dessiner_grille(self.x_plateau, self.y_plateau, TAILLE, explores, chemins)
        self.dessiner_hud()
        if self.etat == 'pause':
            self.dessiner_overlay("PAUSE", "P REPRENDRE    R REJOUER", BLANC, 190)
        elif self.etat == 'gagne':
            self.dessiner_overlay("GAGNÉ", "R REJOUER", ACIDE)
        elif self.etat == 'perdu':
            self.dessiner_overlay("ATTRAPÉ", "R REJOUER", ROUGE)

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
