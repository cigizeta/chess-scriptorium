# An encyclopedia of the user's games -- Design

Status: superseded by website-plan.md (2026-12-30), which is written and holds wherever the two
differ. Kept for the reasons behind the decisions. What changed after it: games have no pages,
but footnotes under their table; only games annotated to the end are in the book; notes are
numbered through the whole book; there is no "Found in".

## The idea

The old Encyclopaedia of Chess Openings, no more and no less, but made from the user's games
instead of the grandmasters'. The one thing added: a move is underlined, and is a link, when
there is a note on the position after it.

Only ECO's layout is followed: none of its content, nor its title.

## Why not the plan before

encyclopedia-plan.md made the tables only from the lines that lead to notes, and put all the
moves of its main path above each note. The notes go on to the endgame: the same long line of
moves would have been printed again and again.

## Decided

- **The games:** all the finished ones that count by the settings, with or without notes. The
  accounts can be several, and of anyone.
- **The games are anonymous:** no name, account, site or date, and no link to them. The book
  speaks of White and Black only, as the notes do. (Whoever searches for a game's moves on
  the sites may still find it.)
- **A code's table:** rows of moves, as in ECO, with "..." for what the row above has already.
  Only for the opening: up to a maximum number of moves. One table for each code, never
  split: ECO splits its own only because paper ends.
- **Three kinds of page after the contents, all small:** a code with its table, a game, a
  note. Only links
  between them: nothing folds, nothing is loaded later.
- **The numbers after the moves lead to games:** they are ECO's footnotes, each on a page of
  its own.
- **A game's page** begins with a position, the one where the table stops, as a board (the
  FEN itself is not printed). Then the moves from there to the end of the game, and the
  result where ECO has its evaluation. Not the moves before: they are in the table, and no
  move is printed twice.
- **A game's code** is that of the position where the table stops, the first on the game's
  page: its own, if Lichess's list has it, or that of the last position before it that the
  list has. What comes later in the game does not count.
- **The names:** "C01, game N" and "C01, note M".
- **An underlined move leads to a note,** in tables and games alike.
- **No master games any more,** and so no main paths: the rows come from the games themselves.
  The tool needs only the games, the notes, and Lichess's list of the openings' names and
  codes.
- **The order of the book:** the table of contents, the tables, the games, the notes.
- **A traditional table of contents,** the only one: the name, dots, and at the end the ECO
  code in the place of a page number. Three levels: the letters A to E, Lichess's opening,
  its variation. ECO's own contents, with the boards of groups and codes, are left out. A name belongs to a position and a code to
  a table, so elsewhere they do not match: C00 has many names, and the Ruy Lopez many codes.
- **The size to think of:** from a few games to a hundred thousand.
- **A note's page** has the board, the text and links back to where it is reached from. Not
  the moves that lead to the board.
- **A website, and nothing else.** No PDF: it invites printing, and on paper the underlined
  moves lead nowhere. No EPUB: wide tables do not fit its readers' screens.
- **The target folder is an argument of the command,** not a setting. The tool creates it, or
  finds it empty: otherwise it stops. It never deletes anything there, and never runs Git
  there. It is outside the repository where the book is published.
- **A helper script syncs that folder into the book's repository,** as a separate step. It
  ships with the tool, and both folders are its arguments: no repository is named in it.
  Committing and pushing stay by hand. No `rm -r` anywhere in the process.
- Pieces are letters, and captures have their `x`.

## Proposed, to be confirmed

- Rows as deep as ECO's, to about move 12.
- Each different line within that depth has a row. The number after its last move leads to
  the game. A row that several games share ends with several numbers.
- The order of the rows: at a branch, the move played in most of the games comes first; ties
  alphabetically.
- The details of the table of contents: in the order of the codes; only the names that the
  games reach; each line a link to its code's table. A name with codes under several letters
  is under each of them. It is the home page, or comes just after the introduction.
- A game's page has a link back to its row. A game that ended within the table shows its last
  position and the result.
- Under a note's text, "Found in" lists the tables and the games that reach it. It shows the
  transpositions too, so "Reached from" and "Leads to" go.
- The numbers of games and notes can change as the book grows; the addresses of their pages
  never do. A note's is its position in Base32, as before. A game's is computed from its
  moves, never from its ID on a site, which would tell who played.
- A note's code: that of its position, if Lichess's list has it; otherwise that of the first
  game of the book that reaches it. In a code, the notes are numbered as they are met: along
  the table, row by row, then game by game.
- The site is made whole before anything is written to the target folder, so that an error
  leaves it empty.

## Open

- How the helper script syncs. Proposed: it is a command of the tool, `sync`; it lists
  what it adds, changes and removes, removes only pages that are no longer in the site, and
  stops if there are uncommitted changes.
- Whether the site can also be downloaded, to be read offline.
- Where the cover goes: on the home page?
- What becomes of the code that makes the PDF, and whether Quarto is still needed.
- Whether thousands of rows in one code are ever a problem: to be seen if it happens. A lower
  maximum of moves makes the tables shorter.
- "Found in" for a position that very many games reach, as the one after 1. e4: perhaps only
  the tables, when the position is within them.
- Whether endings need a place of their own, by material.
- The note on the starting position.

## The code as it is

The layout of encyclopedia-plan.md was written, but never run nor committed. The codes, the
small boards and the tables' look can serve again. What makes the rows cannot.
