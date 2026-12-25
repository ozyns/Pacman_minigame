"""
Start the game.

    python run.py                  the five-level campaign
    python run.py cartes/manoir.txt  one board

Checks for pygame, installs it if it is missing, then hands over to jeu.py.
Nothing else is needed: the fonts are in polices/ and the boards in cartes/.
"""

import os
import subprocess
import sys

MINIMUM = (3, 8)


def manque_pygame():
    try:
        import pygame  # noqa: F401
    except ImportError:
        return True
    return False


def main():
    if sys.version_info < MINIMUM:
        print("This game needs Python %d.%d or newer; this is %d.%d."
              % (MINIMUM[0], MINIMUM[1], sys.version_info[0], sys.version_info[1]))
        return 1

    if manque_pygame():
        print("pygame is not installed. Installing it now...")
        code = subprocess.call([sys.executable, "-m", "pip", "install", "pygame"])
        if code != 0 or manque_pygame():
            print()
            print("Could not install pygame automatically. Run this yourself:")
            print("    %s -m pip install pygame" % sys.executable)
            return 1
        print()

    # The game reads cartes/ and polices/ relative to its own folder, so run
    # from there whatever the current directory is.
    ici = os.path.dirname(os.path.abspath(__file__))
    if os.getcwd() != ici:
        os.chdir(ici)

    import jeu
    fichier = sys.argv[1] if len(sys.argv) > 1 else None
    jeu.Jeu(fichier).lancer()
    return 0


if __name__ == "__main__":
    sys.exit(main())
