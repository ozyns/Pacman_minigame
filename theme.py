"""
Les deux palettes du jeu, et les polices.

Tout le dessin lit les couleurs ici, par leur nom : `T.ACIDE`, `T.MUR`...
charger_palette() remplit la palette active, donc un changement de theme suit
partout d'un coup, sans rien recharger ailleurs.
"""
import os

import pygame

from reglages import POLICES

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
PALETTE = dict(THEMES['sombre'])


def charger_palette(nom):
    """Rend une palette active : c'est elle que lit tout le dessin."""
    global THEME
    THEME = nom
    PALETTE.clear()
    PALETTE.update(THEMES[nom])


def __getattr__(nom):
    """T.ACIDE -> la couleur acide de la palette active."""
    try:
        return PALETTE[nom]
    except KeyError:
        raise AttributeError(nom) from None


def charger_polices(jeu):
    """Charge les polices livrees dans polices/ sur l'objet du jeu."""
    def police(nom, taille):
        return pygame.font.Font(os.path.join(POLICES, nom), taille)

    jeu.p_eyebrow = police('SpaceGrotesk-Bold.ttf', 10)
    jeu.p_titre = police('Anton-Regular.ttf', 34)
    jeu.p_label = police('SpaceGrotesk-Bold.ttf', 9)
    jeu.p_compte = police('Anton-Regular.ttf', 46)
    jeu.p_nom = police('SpaceGrotesk-Bold.ttf', 14)
    jeu.p_stat = police('JetBrainsMono-Regular.ttf', 11)
    jeu.p_cle = police('JetBrainsMono-Bold.ttf', 10)
    jeu.p_legende = police('SpaceGrotesk-Medium.ttf', 12)
    jeu.p_grand = police('Anton-Regular.ttf', 54)
    jeu.p_moyen = police('SpaceGrotesk-Bold.ttf', 15)
    jeu.p_texte = police('SpaceGrotesk-Medium.ttf', 13)
    jeu.p_colonne = police('SpaceGrotesk-Bold.ttf', 14)
    jeu.p_console = police('JetBrainsMono-Regular.ttf', 11)


charger_palette('sombre')
