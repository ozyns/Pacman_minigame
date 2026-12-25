"""
Tout ce qui se dessine sur le plateau.

Murs, terrain, pieces, sortie, Pac-Man, fantomes et leurs yeux, vignettes.
Aucune regle du jeu ici : ce module ne lit que des positions et des couleurs.
"""
import math

import pygame

import algos
from carte import charger_carte
from reglages import *
import theme as T


class DessinPlateau:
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
        pygame.draw.polygon(surf, T.BLANC, pts)
        surf = pygame.transform.smoothscale(surf, (m, m))
        self.ecran.blit(surf, (int(cx - m / 2), int(cy - m / 2)))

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
            pygame.draw.circle(surf, T.OEIL, (ex, c - rr * 0.18), rr * 0.30)
            pygame.draw.circle(surf, T.PUPILLE,
                               (ex + dx * rr * 0.16, c - rr * 0.18 + dy * rr * 0.16),
                               rr * 0.15)
        surf = pygame.transform.smoothscale(surf, (m, m))
        self.ecran.blit(surf, (int(cx - m / 2), int(cy - m / 2)))

    def construire_plateau(self, t):
        """Dessine une fois le fond du plateau (terrain + murs) à l'échelle t."""
        w, h = self.colonnes * t, self.lignes * t
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))

        # --- sols de terrain
        for i in range(self.lignes):
            for j in range(self.colonnes):
                ch = self.grille[i][j]
                if ch in T.TERRAIN:
                    surf.fill(T.TERRAIN[ch][0], pygame.Rect(j * t, i * t, t, t))

        # --- hachures, phase continue d'une case a l'autre
        pas = max(6, int(t * 0.23))
        for i in range(self.lignes):
            for j in range(self.colonnes):
                ch = self.grille[i][j]
                if ch not in T.TERRAIN:
                    continue
                couleur = T.TERRAIN[ch][1]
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
                if ch not in T.TERRAIN:
                    continue
                couleur = T.TERRAIN[ch][1]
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
            pygame.draw.rect(surf, T.MUR, (x - ep, y - ep, t + 2 * ep, t + 2 * ep),
                             border_radius=rayon + ep)
        for (i, j) in cases_mur:
            x, y = j * t, i * t
            if j + 1 < self.colonnes and self.grille[i][j + 1] == '#':
                pygame.draw.rect(surf, T.MUR, (x + t - ep, y - ep, 2 * ep, t + 2 * ep))
            if i + 1 < self.lignes and self.grille[i + 1][j] == '#':
                pygame.draw.rect(surf, T.MUR, (x - ep, y + t - ep, t + 2 * ep, 2 * ep))
        if T.MUR_REMPLISSAGE:
            for (i, j) in cases_mur:
                x, y = j * t, i * t
                pygame.draw.rect(surf, T.MUR_REMPLISSAGE, (x, y, t, t), border_radius=rayon)
            for (i, j) in cases_mur:
                x, y = j * t, i * t
                if j + 1 < self.colonnes and self.grille[i][j + 1] == '#':
                    pygame.draw.rect(surf, T.MUR_REMPLISSAGE, (x + t - rayon, y, 2 * rayon, t))
                if i + 1 < self.lignes and self.grille[i + 1][j] == '#':
                    pygame.draw.rect(surf, T.MUR_REMPLISSAGE, (x, y + t - rayon, t, 2 * rayon))

        # --- porte de la maison des fantomes : une barre en travers du trou
        maison = self.maison
        if maison:
            (h0, h1, d0, d1) = maison
            milieu = (d0 + d1) // 2
            pygame.draw.rect(surf, T.SORTIE_FERMEE,
                             (milieu * t + t // 4, h0 * t + t // 2 - 2,
                              t // 2, 4), border_radius=2)

        # --- cadre
        pygame.draw.rect(surf, T.MUR, (1, 1, w - 2, h - 2), ep + 1)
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
            pygame.draw.circle(self.ecran, T.ACIDE, centre, r, max(2, int(t * 0.055)))

        # --- éclat de la pièce qu'on vient de ramasser
        if self.flash and len(self.flash) > 2:
            age = pygame.time.get_ticks() - self.flash[0]
            if 0 <= age < DUREE_ECLAT:
                k = age / DUREE_ECLAT
                fi, fj = self.flash[2]
                centre = (x0 + fj * t + t // 2, y0 + fi * t + t // 2)
                pygame.draw.circle(self.ecran, T.ACIDE, centre,
                                   int(t * (0.2 + 0.5 * k)), max(1, int(3 * (1 - k))))

        # --- sortie
        si, sj = self.sortie
        ouvert = not self.pieces
        couleur_sortie = T.ACIDE if ouvert else T.SORTIE_FERMEE
        marge = int(t * 0.22)
        sortie = pygame.Rect(x0 + sj * t + marge, y0 + si * t + marge, t - 2 * marge, t - 2 * marge)
        pygame.draw.rect(self.ecran, couleur_sortie, sortie, 2, border_radius=2)
        pygame.draw.circle(self.ecran, couleur_sortie, sortie.center, max(2, int(t * 0.07)))
        if ouvert:
            souffle = int(round(4 + 4 * math.sin(self.phase(RYTHME_SORTIE))))
            pygame.draw.rect(self.ecran, T.ACIDE, sortie.inflate(souffle, souffle), 1,
                             border_radius=3)

        # --- fantômes
        for k, f in enumerate(self.fantomes):
            self.dessiner_fantome(x0, y0, t, f.case, T.COULEURS_ALGO[f.nom_algo], k,
                                  self.regard_fantome(f))

        # --- joueur
        pi, pj = self.joueur
        self.dessiner_joueur(x0, y0, t, pi, pj)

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

    def titre_colonne(self, texte):
        """Titre du panneau, reduit s'il est plus large que la colonne."""
        img = self.p_titre.render(texte, True, T.BLANC)
        if img.get_width() > LARGEUR_PANNEAU:
            k = LARGEUR_PANNEAU / img.get_width()
            img = pygame.transform.smoothscale(
                img, (LARGEUR_PANNEAU, max(1, int(img.get_height() * k))))
        return img

    def cle_cap(self, touche, libelle, x, y):
        """Une touche dans un cartouche blanc, puis son libelle. Renvoie le x suivant."""
        img = self.p_cle.render(touche, True, T.FOND)
        w = img.get_width() + 12
        h = img.get_height() + 7
        pygame.draw.rect(self.ecran, T.BLANC, (x, y - 3, w, h), border_radius=1)
        self.ecran.blit(img, (x + 6, y))
        x += w + 8
        img2 = self.p_legende.render(libelle, True, T.GRIS)
        self.ecran.blit(img2, (x, y))
        return x + img2.get_width()

    def voile(self, alpha):
        v = pygame.Surface(self.ecran.get_size(), pygame.SRCALPHA)
        v.fill((*T.FOND, alpha))
        self.ecran.blit(v, (0, 0))

    def dessiner_overlay(self, titre, sous_titre, couleur, alpha=222):
        self.voile(alpha)
        img = self.p_grand.render(titre, True, couleur)
        x = (self.ecran.get_width() - img.get_width()) // 2
        y = self.y_plateau + (self.lignes * TAILLE) // 2 - img.get_height() // 2
        self.ecran.blit(img, (x, y))
        hint = self.p_stat.render(sous_titre, True, T.GRIS)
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

    def dessiner_vignette(self, grille, infos, x, y, t):
        fente = 1 if t > 6 else 0          # petits vignettes : murs pleins
        for i, rangee in enumerate(grille):
            for j, ch in enumerate(rangee):
                case = pygame.Rect(x + j * t, y + i * t, t, t).inflate(-fente, -fente)
                if ch == '#':
                    pygame.draw.rect(self.ecran, T.MUR, case)
                elif ch in T.TERRAIN:
                    pygame.draw.rect(self.ecran, T.TERRAIN[ch][1], case)
        for (i, j) in infos['pieces']:
            pygame.draw.rect(self.ecran, T.ACIDE,
                             (x + j * t + t // 2 - 1, y + i * t + t // 2 - 1, 2, 2))
        si, sj = infos['sortie']
        pygame.draw.rect(self.ecran, T.ACIDE, (x + sj * t + 1, y + si * t + 1, t - 2, t - 2), 1)
        pi, pj = infos['joueur']
        pygame.draw.circle(self.ecran, T.BLANC,
                           (x + pj * t + t // 2, y + pi * t + t // 2), max(2, t // 2 - 1))
        for (i, j) in infos['fantomes']:
            pygame.draw.circle(self.ecran, T.ROUGE,
                               (x + j * t + t // 2, y + i * t + t // 2), max(2, t // 3))

    def dessiner_apercu(self, fichier, x, y, t):
        """Vignette d'un plateau : murs, terrain, pieces, sortie. Dessin seul."""
        grille, infos = charger_carte(os.path.join(DOSSIER, fichier))
        self.dessiner_vignette(grille, infos, x, y, t)
