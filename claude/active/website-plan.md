# The website -- Plan

Status: approved (2026-12-30). Steps 1 to 3 done, and the README; `sync` is next.
This document describes the tool as it is, but for `sync`. The reasons behind it are in
games-encyclopedia-design.md; what this plan adds to that is marked "new".

## The commands

    python chess-scriptorium.py site <folder>
    python chess-scriptorium.py sample <folder>
    python chess-scriptorium.py sync <site> <target>

- `site` makes the book from the settings; `sample` the one of invented games and notes, with
  no settings and no network. The folder is new or empty, otherwise they stop. Everything is
  made in memory first, and written at the end.
- `sync` is described below.
- `toc` and `pdf` go.

## No Quarto (new)

The tool writes the HTML itself. Quarto takes a moment for each page: with a page for each
game and each note, thousands of them, it would take hours. Our pages are a few lines each,
with one style sheet and no script.

One new dependency: `markdown-it-py` (MIT), for the author's introduction, which is in
Markdown. Its version is pinned.

## The games

- **The result, and how it came** (changed after the first sample): "0-1, timeout", since a
  game lost on time says little about its last position. A wrong resignation only the note
  on the last position, or on the one before, can tell. From Lichess's `winner` and
  `status`, from Chess.com's PGN and the word it has for each player. Lichess says only
  "draw" for repetition, 50 moves, insufficient material and agreement: the moves tell which.
- **Left out (new):** games without moves, and those aborted or never begun.
- **The same game twice is one (new):** two games are the same if their moves and
  their end are.

## The tables

- **Depth:** 12 moves by each side, a constant.
- **The code:** of the last position in Lichess's list, up to there.
- **One strip of moves and one table for each code, without headings** (changed after the
  first sample). The strip is the shortest of the lines that Lichess's list has for the code
  whose position all its games reach, by whatever order of moves. If there is none, as in
  A00, the page has only the code, and the table begins from move 1.
- **Games that come by another order of moves:** in the same table as the others, by its
  moves. A game that goes round the strip's position, but reaches a later line of the code
  that goes on from it, is in the table by that line's moves.
- **A note met only by another order of moves:** the game that met it is also, up to there,
  in the table of that position's own code.
- **This is not a database of games.** A game is in the book only if it goes on after its
  row, and is annotated to the end: there is a note on its last position or on the one
  before, since the author may write only where it is their turn. Its length is
  counted as its table has it: moves lost on the way to a known position do not count. The
  terminal lists the notes that no game of the book reaches.
- **One footnote for each row, as in ECO,** always in column 12: the number of the row. The
  footnotes are in the same page, under the table: all the games that go on from the row,
  each to its end. They have no board. Games have no pages.
- **The rows:** one for each different line, in a tree's order: at a branch the move of most
  games first, ties alphabetically. "..." for what the row above has. The games of one row
  are in the order of their moves.
- A table wider than the screen scrolls sideways, alone.

## The notes

- Published if their position is in at least one game that counts, as now. The others are
  said in the terminal only.
- **The code of a note (changed):** always that of the first game of the book that reaches it.
  The design proposed the position's own code first; but after 1. e4 e6 that is C00, and if no
  game stays there C00 has no table.
- Numbered from 1 through the whole book: code by code, along the table, row by row, then in
  the footnotes. The starting position is note 1. The title of the page is only "Note 7".
- **The way back:** at the top of the page, Home, the note's code, and the row or the footnote
  where it is first met: "Home > C01 > footnote 1". The other tables that have the position are not
  listed: that after 1. e4 is in a great many.
- The moves inside a note's text are printed as before, and are not links.

## The pages

    index.html            the title or the cover, the introduction, the contents, the credits
    codes/c01.html        a table and its footnotes
    notes/<base32>.html   a note
    style.css
    board.svg, pieces/    shared by all the boards
    files.txt             the list of all the files, for sync
    .nojekyll             tells GitHub Pages to serve the files as they are

- **The contents:** letters, openings, variations; dots; the code. A game is under the name
  it has where its row ends. A variation has all the codes of its games, each a link, so
  every table is in the contents. An opening is only a heading, unless some game is in none
  of its variations: then it has the codes of those games.
- **The starting position (new):** its note is the first line of the contents. Being reached
  by every game, it has no code: it is called by its name.
- **At the top of each page (new):** a link to the home page, and on a note's page one to
  its code.
- **The author's links:** at the top right of the home page alone, from `[book.links]` in the
  settings, each with an arrow that says it leaves the site.
- **The boards:** White at the bottom, coordinates, the mark of who is to move. Each is a few
  lines of SVG in its page, which refer to the shared drawings: with whole drawings inside, a
  hundred thousand pages would be over a gigabyte.
- Light only, one layout, in the palette of the settings, without scripts.

## sync

Copies a site into a folder of a Git repository, so that Git sees only what changed.

- It stops if the first folder is not a site (no `files.txt`), if the second is not in a Git
  repository, or if that has uncommitted changes in the target.
- It adds and changes files; it removes only those in the target's own `files.txt` that the
  new site no longer has. So whatever else is there is never touched.
- It stops, before writing anything, if a file of the site would replace one that is not in
  the target's `files.txt`.
- It says how many files it added, changed and removed. It never commits nor pushes.

## The code

- `openings.py`: names again, beside the codes, and all the lines of each code.
- `own_games.py`: the result. `counts.py` goes: what reads the PGN moves to `games.py`, which
  also plays the games and tells one from another.
- `tables.py`: codes, rows, numbers of games and notes. `contents.py`: the contents.
- `pages.py`: the pages, as HTML; `boards.py`: the drawings; `typeset.py`: a note's text as HTML.
- `site.py`: writes the folder. `sync.py`: not written yet.
- `settings.py`: `[masters]` goes. An old settings file that has it stops the tool with a
  clear message.
- Gone: `counts.py`, `paths.py`, `links.py`, `pdf.py`, `template/`, with their tests.
- `sample/`: games with a result; two that share a row; one by another order of moves; one
  shorter than a table; one long, with notes beyond the table; two that reach one position.
- README, `settings.example.toml` and the first line of CLAUDE.md: brought up to date.

## The tests

- Every page's links lead to a page or a row that exists. Every note published is reached by
  an underlined move, except the starting position's.
- The moves above a table, with a row, then with those in its footnote, are the whole game,
  for every game of the sample.
- No name, account, site, date or game ID in any page.
- The same input gives the same files.
- `site` refuses a folder that is not empty; `sync` stops in each of the cases above, and
  leaves alone what is not in `files.txt`.

## The steps

1. The games, the openings, the tables, the contents, with their tests.
2. The pages, `site`, `sample`.
3. The developer judges the sample in the browser.
4. `sync`, and the README.
5. The developer makes the real book. Publishing it is their decision.

## Later

- A button that copies a position's FEN: it needs a script.
- The exact license of the pieces' drawings, before publishing.
- Endings by material.
