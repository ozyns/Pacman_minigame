"""
The Haunted Labyrinth - the game.
=================================================================

Run:   python run.py                    (opens the map picker)
       python run.py cartes/manoir.txt  (one board, straight away)

Goal: collect every coin, then reach the exit without being caught. Each ghost
runs a different algorithm from algos.py:
    red    = Dijkstra
    orange = Greedy Best-First (estimated distance to the goal only)
    purple = A*

Five levels, or any single board picked from the map screen. The panel on the
right shows, for each ghost, how many cells its search explored, the cost of
the path it found, and how long the search took. A level's points only count
once you reach the exit.

Keys:
    Arrows / WASD    move (mud and water slow everyone down)
    E                show / hide the cells the ghosts explored
    C                compare: the three algorithms search side by side
    Space            (compare) replay the animation, (between levels) continue
    H                A* with an inflated heuristic (weight 3) or normal (1)
    P                pause
    R                restart
    M                map picker: choose a board
    L                light / dark theme (live toggle)
    Alt+Enter        toggle fullscreen
    Esc              quit, or leave the map picker

Where things live: reglages.py holds every constant, theme.py the two palettes
and the fonts, dessin.py everything drawn on the board, hud.py the right-hand
panel, ecrans.py the full-screen cards, selecteur.py the map picker. This file
is the game loop: state, input, score. The searches in algos.py are the
assignment's and nothing here changes how they work.
"""

import sys
import time

import pygame

import algos
import dessin
import ecrans
import hud
import selecteur
import theme
from carte import charger_carte
from reglages import *

class Fantome:
    def __init__(self, case, nom_algo):
        self.case = case
        self.nom_algo = nom_algo
        self.chemin = []
        self.explores = []
        self.prochain_pas = 0
        self.stats = None            # (noeuds explorés, coût, temps en ms)
        self.erreur = None


class Jeu(dessin.DessinPlateau, hud.Panneau, ecrans.Ecrans, selecteur.Selecteur):
    def __init__(self, fichier=None):
        self.plan_campagne = [dict(n) for n in NIVEAUX]
        self.libre = fichier is not None      # un plateau choisi, pas la campagne
        if fichier is None:
            self.plan = [dict(n) for n in self.plan_campagne]
        else:
            self.plan = [{'fichier': fichier, 'delai': DELAI_FANTOME,
                          'titre': self.nom_plateau(fichier), 'idee': ''}]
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
        theme.charger_polices(self)
        self.horloge = pygame.time.Clock()
        self.poids_astar = 1.0
        self.voir_explores = False
        self._plateaux = {}
        self.maison = None
        self.score = 0
        self.historique = []
        self.charger_niveau(0)
        # --- selecteur de plateau
        self.selecteur = {'liste': self.lister_plateaux(), 'choix': 0, 'retour': 'jeu'}
        if fichier is None:
            self.etat = 'selecteur'           # on choisit avant de jouer

    def charger_niveau(self, i):
        self.numero = i
        self.fichier = self.plan[i]['fichier']
        self.delai_fantome = self.plan[i]['delai']
        self.reinitialiser()

    def nouvelle_partie(self):
        self.plan = [dict(n) for n in self.plan_campagne]
        self.libre = False
        self.score = 0
        self.historique = []
        self.charger_niveau(0)

    def rejouer(self):
        """Rejoue ce qui est charge : la campagne, ou le plateau choisi."""
        if self.libre:
            self.score = 0
            self.historique = []
            self.charger_niveau(0)
        else:
            self.nouvelle_partie()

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
        theme.charger_palette('clair' if theme.THEME == 'sombre' else 'sombre')
        self._plateaux = {}          # le plateau est pre-rendu : on vide le cache

    def basculer_plein_ecran(self):
        self.plein_ecran = not self.plein_ecran
        taille = (0, 0) if self.plein_ecran else self.taille_fenetre
        drapeaux = pygame.FULLSCREEN if self.plein_ecran else 0
        self.fenetre = pygame.display.set_mode(taille, drapeaux)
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
        # Chaque fantome prend son algorithme dans l'ordre de la carte :
        # 1er F = Dijkstra (rouge), 2e = Greedy Best-First (orange),
        # 3e = A* (violet). Les trois fonctions portent une banniere dans
        # algos.py, et sa table ALGORITHMES fait le lien nom -> fonction.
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

    # --------------------------------------------------------------- boucle
    def dessiner(self):
        if self.etat == 'selecteur':
            self.dessiner_selecteur()
            return
        if self.etat == 'course':
            self.dessiner_course()
            return
        if self.etat in ('transition', 'fini'):
            self.dessiner_interlude()
            return
        self.ecran.fill(theme.FOND)
        explores = chemins = None
        if self.voir_explores:
            explores = [(theme.COULEURS_ALGO[f.nom_algo], f.explores) for f in self.fantomes]
            chemins = [(theme.COULEURS_ALGO[f.nom_algo], f.chemin) for f in self.fantomes]
        self.dessiner_grille(self.x_plateau, self.y_plateau, TAILLE, explores, chemins)
        self.dessiner_hud()
        if self.etat == 'pause':
            self.dessiner_overlay("PAUSE", "P RESUME    R RESTART", theme.BLANC, 190)
        elif self.etat == 'perdu':
            self.dessiner_overlay("CAUGHT", "R RESTART LEVEL", theme.ROUGE)

    def gerer_evenement(self, ev):
        if ev.type == pygame.QUIT:
            return False
        if ev.type != pygame.KEYDOWN:
            return True
        if ev.key == pygame.K_RETURN and ev.mod & pygame.KMOD_ALT:
            self.basculer_plein_ecran()
            return True
        if ev.key == pygame.K_ESCAPE:
            if self.etat == 'selecteur':
                self.fermer_selecteur()
                return True
            return False
        if ev.key == pygame.K_l:
            self.basculer_theme()
            return True
        if self.etat == 'selecteur':
            if ev.key in (pygame.K_LEFT, pygame.K_a, pygame.K_q):
                self.deplacer_choix(0, -1)
            elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                self.deplacer_choix(0, 1)
            elif ev.key in (pygame.K_UP, pygame.K_w, pygame.K_z):
                self.deplacer_choix(-1, 0)
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.deplacer_choix(1, 0)
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.choisir_plateau(self.selecteur['choix'])
            return True
        if ev.key == pygame.K_m:
            self.ouvrir_selecteur()
            return True
        if self.etat in ('transition', 'fini'):
            if ev.key == pygame.K_SPACE and self.etat == 'transition':
                self.charger_niveau(self.numero + 1)
            elif ev.key == pygame.K_r:
                self.rejouer()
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
        self.afficher()

    def afficher(self):
        """Met l'ecran a l'echelle de la fenetre, puis l'envoie a l'affichage."""
        largeur, hauteur = self.fenetre.get_size()
        facteur = min(largeur / self.ecran.get_width(),
                      hauteur / self.ecran.get_height())
        taille = (max(1, int(self.ecran.get_width() * facteur)),
                  max(1, int(self.ecran.get_height() * facteur)))
        image = (self.ecran if taille == self.ecran.get_size()
                 else pygame.transform.smoothscale(self.ecran, taille))
        self.fenetre.fill(theme.FOND)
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
    fichier = sys.argv[1] if len(sys.argv) > 1 else None
    Jeu(fichier).lancer()
