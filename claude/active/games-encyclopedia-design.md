# An encyclopedia of the user's games -- Design

Status: under discussion (2026-12-30). No plan and no code yet. Where it differs from
design.md and encyclopedia-plan.md, this one holds.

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
- **The levels:** volumes A to E, groups C0 to C9, codes C00 to C99.
- **A code's table:** rows of moves, as in ECO, with "..." for what the row above has already.
- **The numbers after the moves lead to footnotes,** as in ECO, not to notes.
- **A footnote has the rest of the game,** to its end, with the result where ECO has its
  evaluation. So a game's moves are printed once: the first in a row, the others in a
  footnote.
- **An underlined move leads to a note,** in rows and footnotes alike.
- **A note's page** has the board, the text and links back to where it is reached from. Not
  the moves of the game.
- **A website, and nothing else.** No PDF: it invites printing, and on paper the underlined
  moves lead nowhere. No EPUB: wide tables do not fit its readers' screens.
- Pieces are letters, and captures have their `x`.

## Proposed, to be confirmed

- Rows as deep as ECO's, to about move 12.
- Each different line within that depth has a row. The number after its last move leads to the
  footnote with the rest of the game.
- Games that share a whole row share its footnote, one after the other, with semicolons.
- A game that ends within the table has only its result in the footnote.

## Open

- Whether a note opens on a page of its own, or beside the table, so that the reader does
  not lose the place.
- Whether the site can also be downloaded, to be read offline.
- Where the cover goes: on the home page?
- What becomes of the code that makes the PDF, and whether Quarto is still needed.
- What a note is called, now that its number is not in the table.
- Whether many games in one code make a table too long to be read, and what to do then.
- Whether the main paths and the master games are still needed: the rows come from the games
  themselves. They may still give the order of the rows.
- Which code a game goes under when its moves pass through several, and what happens to one
  that transposes.
- Whether the notes' "Reached from" and "Leads to" are still needed.
- Whether endings need a place of their own, by material.
- The note on the starting position.

## The code as it is

The layout of encyclopedia-plan.md was written, but never run nor committed. The codes, the
small boards and the tables' look can serve again. What makes the rows cannot.
