# The first step -- Plan

Status: done (2026-12-30). The tests and mypy pass, and the command was run on real
notes and games. Design: design.md.

One command prints the table of contents as text, from real notes and games.
No page is made, and the text of the notes is not used: only their names, and their
headers to check them (note-format-plan.md).

## The command

    python chess-scriptorium.py toc

It downloads the user's new games, counts the master games if their files have
changed, and prints:

- on the standard output, the table of contents: chapters, sections and
  subsections, indented, each with its notes' titles;
- on the standard error, the date of the notes' latest commit, and the notes left
  out because their position is in no finished game.

Without master games, the paths come from the user's alone. The notes are
those of the commit checked out in their repository, whatever branch or tag it is.

## What it reads

- **The notes' names and headers,** through Git (`git ls-tree`, `git cat-file`), never
  from the files on disk. Whatever is not in the format stops the tool.
- **The settings,** from `settings.toml`, in this folder and ignored by Git: where the
  notes and the master games are, the accounts, and optionally `finished_since`:
  games that ended before that day (UTC) do not count. `settings.example.toml` is
  committed, with placeholders. Because of `finished_since` the games are downloaded as JSON, since Lichess's PGN says only when they began. On
  Lichess the end is the last move: a later resignation does not show.

- **The user's games,** whole, kept in `data/`. Variants and other starting
  positions are skipped. Any failed download stops the tool. A correspondence game
  can end long after it began, so asking only for games begun since the last time
  would miss some:
  - Lichess: its documentation does not say whether "since" is a game's beginning
    or its end. The live games of more than a day ago are kept for good; the later
    ones, and all the correspondence ones, are asked for again each time.
  - Chess.com: the monthly archives, by the month of the game's end. The last two
    already there are asked for again, since the site can be a day late.
- **The master games,** from any PGN files. Each game counts up to its last position
  named by Lichess; one that has none counts for nothing. No minimum of games. The
  counts are kept in `data/`, and made again only when the files or the names
  change.
- **The openings' names,** Lichess's five files, copied here at a pinned commit,
  with a note of their source and license.

## The rules

Positions are told apart by the notes' key everywhere: pieces, side to move,
castling, en passant only when the capture is legal. A game counts once for a
move from a position, even if the position repeats.

1. **The way into a position** is the move most games came by: the master games' if
   they have the position, otherwise the user's.
2. **Ties:** the way from the position nearest to the start, in number of moves;
   then the move, alphabetically; then the key of the position it comes from.
3. **Circles:** if going back leads round, the circle's position nearest to the
   start (ties by key) may be reached only from positions nearer still, by the most
   played of those moves. Repeated until there are none. It always ends: a position
   so repaired is never again the nearest of a circle.
4. **Names, headings, order and titles:** as in design.md.

## The code

Python 3.14 or later (it reads `.pgn.zst` by itself), cloned and run from its folder, as lichess-bot is: the user
makes an environment, installs `requirements.txt`, and runs `chess-scriptorium.py`.
Nothing is packaged or installed. The modules are in `chess_scriptorium/`. Type hints
checked by mypy in strict mode, tests by pytest, both in the same `requirements.txt`. The only dependency of the tool itself is python-chess, its version and its
license checked and pinned at the start; downloads use the standard library.

- `keys.py`: a position's key, from a board and from a note's name.
- `openings.py`: the names by position, and each heading's ECO code.
- `settings.py`: the settings.
- `notes.py`: the notes' names, and their headers checked, through Git.
- `download.py`: the user's games, as the sites send them.
- `own_games.py`: those that count, from the files downloaded.
- `counts.py`: how many games played each move, from PGN, and the file that keeps
  the master games' ones.
- `paths.py`: the main paths, as a tree.
- `contents.py`: headings, order and titles.
- `cli.py`: the command.

## The tests

With invented games and notes only, and no network:

- keys: castling, en passant legal, pinned and absent; FENs that differ only in
  capitals; invalid names;
- names: all twenty first moves have one, so that every note but the starting
  position has a chapter; the lines leading to the same position are looked for,
  and the first wins;
- counts: a repeated position, a game cut at its last name, a name reached by
  transposition, variants skipped;
- paths: masters before the user's, a position only the user has, ties, a circle;
- contents: a note above the next headings, ECO order, depth-first order at a
  branch, equal titles made longer until they differ;
- downloads: made from saved, invented answers; a failure stops everything.

## The steps

1. The project: the requirements, the names' files, `keys.py`, `openings.py`.
2. `counts.py`, `paths.py`, `contents.py`.
3. `notes.py`, `download.py`, `cli.py`.
4. The developer runs it on the real notes. How long a large collection takes, and
   how much memory, is not known until then. The output is private: what is wrong
   is told as a rule, never by pasting it.

After each of the first three, the developer runs the tests and mypy.

## Independence from Aio64

The tool depends on a specification of the notes, not on the app that writes them.
This step needs only the files' names and headers. The rest, with the moves in square brackets,
becomes a public document, `docs/note-format.md`, before the pages are made.

CLAUDE.md says the same.
