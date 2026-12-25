"""
Le panneau de droite et le bandeau de touches.

Ce que le joueur lit pendant la partie : pieces, score, et pour chaque fantome
le nombre de cases explorees, le cout de son chemin et son temps.
"""
import pygame

from reglages import *
import theme as T


class Panneau:
    def dessiner_hud(self):
        px = self.x_plateau + self.largeur_plateau + MARGE_PLATEAU
        lw = LARGEUR_PANNEAU

        # --- titre, dans la colonne de droite
        y = 4
        if self.libre:
            # un plateau choisi ne fait pas partie de la campagne : on le dit
            self.texte_espace("FREE BOARD", px, y, T.ACIDE, self.p_eyebrow, 3)
            y += 13
            img = self.titre_colonne(self.plan[self.numero]['titre'])
            self.ecran.blit(img, (px, y))
            y += img.get_height() + 1
            pygame.draw.rect(self.ecran, T.ACIDE, (px, y, 44, 4))
            y += 16
            self.texte_espace("PLAYED ON ITS OWN", px, y, T.GRIS_FONCE, self.p_label, 2)
            y += 22
        else:
            self.texte_espace(f"LEVEL {self.numero + 1:02d} / {len(self.plan):02d}",
                              px, y, T.ACIDE, self.p_eyebrow, 3)
            y += 13
            img = self.titre_colonne("HAUNTED")
            self.ecran.blit(img, (px, y))
            y += img.get_height() + 1
            pygame.draw.rect(self.ecran, T.ACIDE, (px, y, 44, 4))
            y += 22

        # --- collecte
        self.texte_espace("COINS", px, y, T.GRIS_FONCE, self.p_label, 2)
        y += 14
        total = self.nb_pieces - len(self.pieces)
        img_n = self.p_compte.render(f"{total:02d}", True, T.BLANC)
        self.ecran.blit(img_n, (px, y))
        x_slash = px + img_n.get_width() + 8
        img_s = self.p_compte.render("/", True, T.ACIDE)
        self.ecran.blit(img_s, (x_slash, y))
        self.ecran.blit(self.p_compte.render(f"{self.nb_pieces:02d}", True, T.BLANC),
                        (x_slash + img_s.get_width() + 8, y))
        y += img_n.get_height() + 2

        # --- une barre par pièce
        for k in range(self.nb_pieces):
            pygame.draw.rect(self.ecran, T.ACIDE if k < total else T.SLOT,
                             (px + k * 26, y, 20, 5))
        y += 26

        # --- score
        self.texte_espace("SCORE", px, y, T.GRIS_FONCE, self.p_label, 2)
        y += 14
        img_sc = self.p_titre.render(fmt(self.score_affiche()), True, T.BLANC)
        self.ecran.blit(img_sc, (px, y))
        if self.flash and pygame.time.get_ticks() - self.flash[0] < 900:
            self.ecran.blit(self.p_moyen.render(f"+{self.flash[1]}", True, T.ACIDE),
                            (px + img_sc.get_width() + 12,
                             y + img_sc.get_height() - 21))
        y += img_sc.get_height() + 4
        y = max(y, 300)

        # --- table des algorithmes
        pygame.draw.line(self.ecran, T.REGLE, (px, y), (px + lw, y))
        y += 16
        self.texte_espace("WHY THEY FOLLOW YOU", px, y, T.GRIS_FONCE, self.p_label, 2)
        y += 24
        for f in self.fantomes:
            couleur = T.COULEURS_ALGO[f.nom_algo]
            pygame.draw.rect(self.ecran, couleur, (px, y + 4, 7, 7))
            if f.erreur:
                self.ecran.blit(self.p_texte.render(f"{f.nom_algo} : {f.erreur}", True, couleur), (px + 17, y))
            elif f.stats:
                n, c, ms = f.stats
                self.ecran.blit(self.p_nom.render(f.nom_algo, True, T.BLANC), (px + 17, y))
                self.ecran.blit(self.p_stat.render(f"{n} NODES · COST {c:g} · {ms:.1f} MS", True, T.GRIS),
                                (px + 17, y + 22))
            else:
                self.ecran.blit(self.p_texte.render(f"{f.nom_algo} : -", True, couleur), (px + 17, y))
            y += 46
            pygame.draw.line(self.ecran, T.REGLE, (px, y), (px + lw, y))
            y += 18

        if self.etat == 'pause':
            self.texte_espace("PAUSE", px, 600, T.ACIDE, self.p_moyen, 3)

        # --- bandeau de touches
        bas = self.lignes * TAILLE + self.y_plateau
        pygame.draw.rect(self.ecran, T.FOND, (0, bas, self.ecran.get_width(), HAUTEUR_HUD))
        pygame.draw.line(self.ecran, T.REGLE, (0, bas), (self.ecran.get_width(), bas))
        y_leg = bas + 32
        self.texte_espace("ARROWS / WASD", 24, y_leg + 1, T.BLANC, self.p_nom, 2)
        x = 24 + self.largeur_espace("ARROWS / WASD", self.p_nom, 2) + 26
        for i, (touche, libelle) in enumerate([("E", "explore"), ("C", "compare"),
                                               ("H", "heuristic"), ("P", "pause"),
                                               ("R", "restart"), ("M", "maps"),
                                               ("L", "theme"),
                                               ("ALT+ENTER", "fullscreen")]):
            if i:
                self.ecran.blit(self.p_stat.render("/", True, T.ACIDE), (x, y_leg + 2))
                x += 18
            x = self.cle_cap(touche, libelle, x, y_leg) + 20
