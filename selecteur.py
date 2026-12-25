"""
L'ecran de choix du plateau : tous les plateaux de cartes/, en vignettes.

Le deplacement dans la grille et le choix courant, plus le dessin de l'ecran.
Choisir un plateau ne touche ni a la campagne ni a ses scores.
"""
import os

import pygame

from carte import charger_carte
from reglages import *
import theme as T


class Selecteur:
    @staticmethod
    def nom_plateau(fichier):
        """cartes/niveau_2.txt -> NIVEAU 2."""
        base = os.path.splitext(os.path.basename(fichier))[0]
        base = base.replace('_', ' ').replace('-', ' ')
        sortie = ''
        for i, ch in enumerate(base):
            if ch.isdigit() and i and base[i - 1].isalpha():
                sortie += ' '
            sortie += ch
        return sortie.upper()

    def lister_plateaux(self):
        """Tous les plateaux de cartes/, lus une fois. Dessin seulement."""
        dossier = os.path.join(DOSSIER, 'cartes')
        titres = {os.path.basename(n['fichier']): n['titre'] for n in self.plan_campagne}
        vitesses = {os.path.basename(n['fichier']): n['delai'] for n in self.plan_campagne}
        liste = []
        for nom in sorted(os.listdir(dossier)):
            if not nom.endswith('.txt'):
                continue
            chemin = 'cartes/' + nom
            try:
                grille, infos = charger_carte(os.path.join(DOSSIER, chemin))
            except Exception:
                continue
            liste.append({'fichier': chemin,
                          'nom': self.nom_plateau(nom),
                          'titre': titres.get(nom, ''),
                          'delai': vitesses.get(nom, DELAI_FANTOME),
                          'grille': grille,
                          'infos': infos})
        return liste

    def index_plateau_actuel(self):
        actuel = self.plan[self.numero]['fichier'] if self.plan else ''
        for k, plateau in enumerate(self.selecteur['liste']):
            if plateau['fichier'] == actuel:
                return k
        return 0

    def ouvrir_selecteur(self):
        self.selecteur['retour'] = self.etat
        self.selecteur['choix'] = self.index_plateau_actuel()
        self.etat = 'selecteur'

    def fermer_selecteur(self):
        retour = self.selecteur['retour']
        if retour == 'selecteur':
            retour = 'jeu'
        self.etat = retour
        if retour == 'jeu':
            # petite reprise : personne ne bouge pendant les 250 ms qui suivent,
            # sinon un fantome gagne un pas pendant qu'on lisait le menu
            maintenant = pygame.time.get_ticks()
            self.prochain_mvt_joueur = max(self.prochain_mvt_joueur, maintenant + 250)
            for f in self.fantomes:
                f.prochain_pas = max(f.prochain_pas, maintenant + 250)

    def choisir_plateau(self, index):
        liste = self.selecteur['liste']
        if not liste:
            return
        plateau = liste[max(0, min(index, len(liste) - 1))]
        self.plan = [{'fichier': plateau['fichier'], 'delai': plateau['delai'],
                      'titre': plateau['titre'] or plateau['nom'], 'idee': ''}]
        self.libre = True
        self.numero = 0
        self.score = 0
        self.historique = []
        self.charger_niveau(0)
        self.etat = 'jeu'

    def deplacer_choix(self, dl, dc, colonnes=4):
        liste = self.selecteur['liste']
        if not liste:
            return
        k = self.selecteur['choix']
        if dc:
            k = (k + dc) % len(liste)
        if dl:
            cible = k + dl * colonnes
            if 0 <= cible < len(liste):
                k = cible
        self.selecteur['choix'] = k

    def dessiner_selecteur(self):
        """L'ecran de choix : tous les plateaux de cartes/, en vignettes."""
        self.ecran.fill(T.FOND)
        colonnes, cw, ch, ecart = 4, 252, 200, 24
        x0 = (self.ecran.get_width() - (colonnes * cw + (colonnes - 1) * ecart)) // 2
        y0 = 146
        self.texte_espace("MAPS", x0, 44, T.ACIDE, self.p_eyebrow, 3)
        self.ecran.blit(self.p_titre.render("CHOOSE A BOARD", True, T.BLANC), (x0, 60))
        self.ecran.blit(self.p_texte.render(
            "Every board in cartes/, played on its own, outside the campaign.",
            True, T.GRIS), (x0, 104))

        liste = self.selecteur['liste']
        if not liste:
            self.ecran.blit(self.p_texte.render("No board found in cartes/.", True, T.ERREUR),
                            (x0, 170))
            return
        for k, plateau in enumerate(liste):
            cx = x0 + (k % colonnes) * (cw + ecart)
            cy = y0 + (k // colonnes) * (ch + ecart)
            choisi = (k == self.selecteur['choix'])
            pygame.draw.rect(self.ecran, T.SLOT, (cx, cy, cw, ch))
            pygame.draw.rect(self.ecran, T.ACIDE if choisi else T.REGLE, (cx, cy, cw, ch),
                             2 if choisi else 1)
            lignes, colonnes_grille = len(plateau['grille']), len(plateau['grille'][0])
            t = max(2, min(6, (cw - 44) // colonnes_grille, (ch - 96) // lignes))
            lv, hv = colonnes_grille * t, lignes * t
            self.dessiner_vignette(plateau['grille'], plateau['infos'],
                                   cx + (cw - lv) // 2, cy + 16, t)
            ny = cy + 16 + hv + 14
            self.ecran.blit(self.p_nom.render(plateau['nom'], True,
                                              T.ACIDE if choisi else T.BLANC), (cx + 16, ny))
            if plateau['titre']:
                self.ecran.blit(self.p_label.render(plateau['titre'], True, T.GRIS),
                                (cx + 16, ny + 20))
                ny += 18
            meta = (f"{len(plateau['infos']['fantomes'])} GHOSTS"
                    f" · {len(plateau['infos']['pieces'])} COINS")
            self.ecran.blit(self.p_stat.render(meta, True, T.GRIS_FONCE), (cx + 16, ny + 20))

        y = self.ecran.get_height() - 56
        pygame.draw.line(self.ecran, T.REGLE, (x0, y - 18),
                         (self.ecran.get_width() - x0, y - 18))
        cx = x0
        cx = self.cle_cap("ARROWS / WASD", "select", cx, y) + 22
        cx = self.cle_cap("ENTER", "play", cx, y) + 22
        cx = self.cle_cap("ESC", "back", cx, y) + 22
        cx = self.cle_cap("L", "theme", cx, y)
