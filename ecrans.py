"""
Les cartes plein cadre : la comparaison des trois algorithmes, la fin d'un
plateau de campagne, la fin de la course, et la fin d'un plateau joue seul.
"""
import pygame

from carte import charger_carte
from reglages import *
import theme as T


class Ecrans:
    def dessiner_course(self):
        self.ecran.fill(T.FOND)
        c = self.course
        marge = 12
        t = max(4, (self.ecran.get_width() - 4 * marge) // (3 * self.colonnes))
        largeur = t * self.colonnes
        termines = []
        for idx, (nom, res, ms, err) in enumerate(c['resultats']):
            x0 = marge + idx * (largeur + marge)
            y0 = 58
            couleur = T.COULEURS_ALGO[nom]
            titre = nom if nom != 'A*' else f"A* · WEIGHT {self.poids_astar:g}"
            self.ecran.blit(self.p_colonne.render(titre, True, couleur), (x0, 22))
            pygame.draw.line(self.ecran, T.REGLE, (x0, 46), (x0 + largeur, 46))
            if err:
                self.dessiner_grille(x0, y0, t, entites=False)
                self.ecran.blit(self.p_console.render(err, True, T.ERREUR),
                                (x0, y0 + t * self.lignes + 12))
                continue
            k = min(c['k'], len(res.explores))
            fini = k >= len(res.explores)
            chemins = [(couleur, res.chemin)] if fini else None
            self.dessiner_grille(x0, y0, t, explores=[(couleur, res.explores[:k])],
                                 chemins=chemins, entites=False)
            for case, coul in ((c['depart'], couleur), (c['arrivee'], T.ACIDE)):
                pygame.draw.circle(self.ecran, coul,
                                   (x0 + case[1] * t + t // 2, y0 + case[0] * t + t // 2),
                                   max(3, t // 2))
            yt = y0 + t * self.lignes + 14
            self.ecran.blit(self.p_console.render(f"NODES  {k:>4}", True, T.BLANC), (x0, yt))
            if fini:
                termines.append((len(res.explores), nom))
                self.ecran.blit(self.p_console.render(f"COST   {res.cout:g}", True, T.GRIS), (x0, yt + 18))
                self.ecran.blit(self.p_console.render(f"PATH   {len(res.chemin)}", True, T.GRIS), (x0, yt + 36))
                self.ecran.blit(self.p_console.render(f"TIME   {ms:.2f} MS", True, T.GRIS), (x0, yt + 54))
                yc = yt + 78
                for ligne in self.couper_texte(LEGENDES_ALGO[nom], self.p_texte, largeur):
                    self.ecran.blit(self.p_texte.render(ligne, True, T.GRIS), (x0, yc))
                    yc += 20
        if termines:
            n, nom = min(termines)
            self.ecran.blit(self.p_moyen.render(f"FEWEST NODES EXPLORED · {nom.upper()} · {n}", True, T.ACIDE),
                            (marge, self.ecran.get_height() - 64))
        self.ecran.blit(self.p_stat.render("SPACE RESTART    C BACK TO GAME    H A* WEIGHT", True, T.GRIS),
                        (marge, self.ecran.get_height() - 34))

    def dessiner_fin_plateau(self, x, largeur, bas):
        """Fin d'un plateau joue seul : ni suite, ni progression de campagne."""
        d = self.historique[-1]
        y = 92
        self.texte_espace("BOARD CLEARED", x, y, T.ACIDE, self.p_eyebrow, 3)
        y += 34
        img = self.p_grand.render(fmt(d['points']), True, T.BLANC)
        self.ecran.blit(img, (x, y))
        self.ecran.blit(self.p_nom.render("POINTS", True, T.GRIS),
                        (x + img.get_width() + 14, y + img.get_height() - 24))
        y += img.get_height() + 10
        detail = (f"TIME {int(d['temps']) // 60:02d}:{int(d['temps']) % 60:02d}"
                  f"   ·   BONUS {fmt(d['bonus'])}   ·   TOTAL {fmt(self.score)}")
        self.ecran.blit(self.p_stat.render(detail, True, T.GRIS), (x, y))
        y += 44
        pygame.draw.line(self.ecran, T.REGLE, (x, y), (x + largeur, y))
        y += 26
        self.texte_espace("FREE BOARD", x, y, T.GRIS_FONCE, self.p_label, 2)
        y += 20
        self.ecran.blit(self.p_titre.render(self.plan[0]['titre'], True, T.BLANC), (x, y))
        y += 46
        self.ecran.blit(self.p_texte.render(
            "Played on its own, not as part of the campaign.", True, T.GRIS), (x, y))
        plateau = next((b for b in self.selecteur['liste']
                        if b['fichier'] == self.plan[0]['fichier']), None)
        if plateau:
            yp = 400
            self.texte_espace("THE BOARD", x, yp - 24, T.GRIS_FONCE, self.p_label, 2)
            self.dessiner_vignette(plateau['grille'], plateau['infos'], x, yp, 8)
        cx = x
        cx = self.cle_cap("R", "play again", cx, bas - 56) + 24
        cx = self.cle_cap("M", "another board", cx, bas - 56) + 24
        cx = self.cle_cap("L", "theme", cx, bas - 56)

    def dessiner_interlude(self):
        self.ecran.fill(T.FOND)
        x = 220
        largeur = self.ecran.get_width() - 2 * x
        bas = self.ecran.get_height()

        if self.libre:
            self.dessiner_fin_plateau(x, largeur, bas)
            return

        if self.etat == 'transition':
            d = self.historique[-1]
            suivant = self.plan[self.numero + 1]
            y = 92
            self.texte_espace(f"LEVEL {self.numero + 1:02d} CLEARED", x, y, T.ACIDE,
                              self.p_eyebrow, 3)
            y += 34
            img = self.p_grand.render(fmt(d['points']), True, T.BLANC)
            self.ecran.blit(img, (x, y))
            self.ecran.blit(self.p_nom.render("POINTS", True, T.GRIS),
                            (x + img.get_width() + 14, y + img.get_height() - 24))
            y += img.get_height() + 10
            detail = (f"TIME {int(d['temps']) // 60:02d}:{int(d['temps']) % 60:02d}"
                      f"   ·   BONUS {fmt(d['bonus'])}   ·   TOTAL {fmt(self.score)}")
            self.ecran.blit(self.p_stat.render(detail, True, T.GRIS), (x, y))
            y += 44
            pygame.draw.line(self.ecran, T.REGLE, (x, y), (x + largeur, y))
            y += 26
            self.texte_espace("NEXT LEVEL", x, y, T.GRIS_FONCE, self.p_label, 2)
            y += 20
            self.ecran.blit(self.p_grand.render(f"{self.numero + 2:02d}", True, T.ACIDE),
                            (x, y))
            self.ecran.blit(self.p_titre.render(suivant['titre'], True, T.BLANC),
                            (x + 84, y + 14))
            y += 76
            for ligne in self.couper_texte(suivant['idee'], self.p_texte, largeur - 60):
                self.ecran.blit(self.p_texte.render(ligne, True, T.GRIS), (x, y))
                y += 22
            # --- le plateau suivant en vignette, et qui le garde
            yp = 466
            self.texte_espace("NEXT BOARD", x, yp - 24, T.GRIS_FONCE, self.p_label, 2)
            self.dessiner_apercu(suivant['fichier'], x, yp, 8)
            _, infos = charger_carte(os.path.join(DOSSIER, suivant['fichier']))
            cx = x + 25 * 8 + 40
            for k, case in enumerate(infos['fantomes']):
                algo = ORDRE_ALGOS[k]
                pygame.draw.rect(self.ecran, T.COULEURS_ALGO[algo], (cx, yp + 6 + k * 34, 9, 9))
                self.ecran.blit(self.p_nom.render(algo, True, T.BLANC), (cx + 20, yp + k * 34))
                self.ecran.blit(self.p_label.render(f"GHOST {k + 1}", True, T.GRIS_FONCE),
                                (cx + 20, yp + 18 + k * 34))
        else:
            y = 92
            self.texte_espace("RUN COMPLETE", x, y, T.ACIDE, self.p_eyebrow, 3)
            y += 34
            img = self.p_grand.render(fmt(self.score), True, T.BLANC)
            self.ecran.blit(img, (x, y))
            self.ecran.blit(self.p_nom.render("POINTS", True, T.GRIS),
                            (x + img.get_width() + 14, y + img.get_height() - 24))
            y += img.get_height() + 18
            pygame.draw.line(self.ecran, T.REGLE, (x, y), (x + largeur, y))
            y += 14
            for k, d in enumerate(self.historique):
                self.ecran.blit(self.p_stat.render(f"LEVEL {k + 1:02d}", True,
                                                   T.GRIS_FONCE), (x, y + 4))
                self.ecran.blit(self.p_nom.render(self.plan[k]['titre'], True, T.BLANC),
                                (x + 96, y))
                pts = self.p_nom.render(fmt(d['points']), True, T.ACIDE)
                self.ecran.blit(pts, (x + largeur - pts.get_width(), y))
                y += 28
                pygame.draw.line(self.ecran, T.REGLE, (x, y - 6), (x + largeur, y - 6))
            y += 16
            self.ecran.blit(self.p_stat.render("R PLAY AGAIN", True, T.GRIS), (x, y))
            # --- trois chiffres pour la course entiere
            y = 470
            total_temps = sum(d['temps'] for d in self.historique)
            total_pieces = sum(d.get('pieces', 0) for d in self.historique)
            stats = [("TOTAL TIME", f"{int(total_temps) // 60:02d}:{int(total_temps) % 60:02d}"),
                     ("COINS", fmt(total_pieces)),
                     ("LEVELS", f"{len(self.historique)} / {len(self.plan)}")]
            for k, (etiquette, valeur) in enumerate(stats):
                cx = x + k * 210
                self.texte_espace(etiquette, cx, y, T.GRIS_FONCE, self.p_label, 2)
                self.ecran.blit(self.p_titre.render(valeur, True, T.BLANC), (cx, y + 18))

        # --- progression de la campagne, sur toute la largeur
        n = len(self.plan)
        ecart = 8
        seg = (largeur - ecart * (n - 1)) // n
        for k in range(n):
            pygame.draw.rect(self.ecran, T.ACIDE if k <= self.numero else T.SLOT,
                             (x + k * (seg + ecart), bas - 104, seg, 6))
        # --- compte à rebours : la ligne se vide
        if self.etat == 'transition':
            reste = 1 - min(1.0, (pygame.time.get_ticks() - self.temps_transition)
                            / DUREE_TRANSITION)
            self.texte_espace("SPACE CONTINUE", x, bas - 76, T.GRIS_FONCE, self.p_label, 2)
            restant = DUREE_TRANSITION * reste / 1000.0
            img = self.p_stat.render(f"{restant:.1f}S", True, T.GRIS)
            self.ecran.blit(img, (x + largeur - img.get_width(), bas - 80))
            pygame.draw.rect(self.ecran, T.REGLE, (x, bas - 56, largeur, 3))
            pygame.draw.rect(self.ecran, T.ACIDE, (x, bas - 56, int(largeur * reste), 3))
