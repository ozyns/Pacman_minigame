# The Haunted Labyrinth

A maze game where the ghosts hunt you with three different pathfinding
algorithms, so Dijkstra, Greedy Best-First and A* can be watched side by side
instead of compared on paper.

## Run it

    python run.py

That is the whole setup. The launcher checks for pygame, installs it if it is
missing, and starts the game. You need Python 3.8 or newer.

If you would rather do it by hand:

    python -m pip install -r requirements.txt
    python jeu.py

`python jeu.py cartes/manoir.txt` plays that one board instead of the campaign.

## The game

Collect every coin on the board, then reach the exit, without letting a ghost
touch you. The exit stays shut until the last coin is gone.

Five levels. Level 1 is the original board; levels 2 to 5 are mazes drawn so
the three algorithms visibly disagree, and each level's ghosts move faster
than the last.

Each ghost runs its own search from its own cell. The panel on the right shows
how many cells it explored, the cost of the path it found, and how long the
search took.

## Controls

| Key | What it does |
| --- | --- |
| Arrows / WASD | move |
| E | show the cells the ghosts explored |
| C | race mode: the three algorithms search side by side |
| Space | replay the race (in race mode), or continue after a level |
| H | A* with an inflated heuristic (weight 3) or the normal one (1) |
| P | pause |
| R | restart the level |
| L | light or dark theme |
| Alt+Enter | fullscreen |
| Esc | quit |

## The three algorithms

All three live in `algos.py` and take the same board and the same start and
goal cells.

- **Dijkstra** grows outward by cost. It always finds the cheapest path, and
  to be sure of it, it visits a lot of cells.
- **Greedy Best-First** only looks at the estimated distance left to go. It
  visits far fewer cells and moves fast, but it is blind to the wall, the mud
  and the water in front of it, so its path can be long and expensive.
- **A\*** adds the cost so far to that estimate. It finds the same path as
  Dijkstra while visiting fewer cells.

Press C to see the three side by side on the board you are on: the cells each
one explored, the path it found, its node count, its cost and its time.

The differences are built into the boards rather than into the algorithms. The
maze shapes and the terrain are chosen so that each weakness has somewhere to
show: pockets that Greedy walks into, a water band on the straight line, dead
ends on the direct route.

## Board files

A board is a plain text file in `cartes/`, one character per cell. The five
campaign boards are 17 rows by 25 columns; other sizes work too.

| Character | Meaning |
| --- | --- |
| `#` | wall |
| `.` | floor |
| `P` | where the player starts |
| `F` | where a ghost starts (one symbol per ghost) |
| `S` | the exit |
| `o` | a coin |
| `h` | grass |
| `b` | mud |
| `~` | water |

Entering a cell costs floor 1, grass 2, mud 5, water 10, for the player and for
the ghosts alike, so terrain slows everyone down. The ghosts take their
algorithms in board order: the first `F` is Dijkstra, the second Greedy
Best-First, the third A*.

## Score

100 per coin, 500 for clearing the level, plus a speed bonus that starts at 500
and drops 10 for every second spent on the level. A level's points only count
once you reach the exit, so being caught costs you the level.

## Tests and benchmark

    python tests_algos.py

checks the functions in `algos.py`: terrain costs, neighbours, path rebuilding,
that a path is walkable and runs from the start to the goal, and what each
search returns on a small board. Ten tests, each printing OK or FAILED.

    python course.py

is the benchmark: it runs the three algorithms on random start and goal pairs,
on the game's boards and on large generated ones, and prints a table.
`python course.py 50` runs 50 pairs per board instead of the default.

## Files

| File | What is in it |
| --- | --- |
| `algos.py` | the three searches and the helpers they share. This is the file the assignment asks you to write. |
| `jeu.py` | the game: levels, drawing, HUD, scoring, themes |
| `carte.py` | loads a board file |
| `course.py` | the benchmark |
| `tests_algos.py` | the tests |
| `cartes/` | the boards |
| `polices/` | the fonts, with their licences |

Comments and variable names are in French; everything on screen is in English.
