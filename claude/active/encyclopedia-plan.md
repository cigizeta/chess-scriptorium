# The book as an encyclopedia -- Plan

Status: to be approved (2026-12-30). It replaces, in design.md, the chapters made from the
openings' names, the notes' titles and their lists; in pdf-plan.md, "The pages".

Why: a note's title, "French Defense, after 2...d5", said nothing to the reader. In a table
of moves a note needs no title: its place says it.

## The model

The layout of the old Encyclopaedia of Chess Openings (ECO), followed wherever we can. Only
its layout: no line, evaluation or text of its own is copied, nor its title.

Decided:

- **Three steps to a table:** the volumes A to E, the groups C0 to C9, the codes C00 to C09.
- **A contents page is a list of boards,** five to a page: board, code, moves, page number.
  No openings' names.
- **A code's table:** the code in a box, the shared moves beside it between two lines; the
  numbers of the moves across the top; numbered rows, White's move above Black's; "..." for
  what the row above has already; a line at the end.
- **A move is a link** when the position after it has a note: underlined, with the note's
  small number after it.
- **Only the lines that lead to notes** are in a table. The variations stay in the notes,
  as ECO's are in its footnotes.
- **The page is upright,** 17 x 24 cm, as now.

Where it differs from ECO, decided too:

- Each note has a page of its own, not a footnote under the table.
- Volumes, groups and codes without notes are left out.
- No lines of exclusions ("anything but 2. d4").
- No evaluation at the end of a row, for now.
- Pieces are letters, and captures have their `x`: `Nf3`, `exd5`.

## Where a note goes

Its code is that of the last position on its main path that Lichess's list has, as its
name was until now. If two lines of the list reach the same position, the first gives the
code. The main paths and the order of the notes do not change.

**The starting position** has no code. Proposed: its note comes before the first volume, and
is the first line of the book's contents.

## The moves of a code and of a group

Lichess's list has many lines for each code, and none is marked as the one that defines it.

- **A code's moves:** its shortest line in the list; if several are as short, the moves they
  share. C01 gives 1. e4 e6 2. d4 d5 3. exd5. A00, any odd first move, gives none, and its
  board is the starting position.
- **Then cut to what the main paths of all its notes share,** or the rows could not be read
  on from them: a note may reach C01 by 3. Nc3 Nf6 4. exd5.
- **A group's moves:** those that the moves of all its codes share, before any cut, with or
  without notes. They may be fewer than ECO's.
- **A volume's moves:** a short line for each of the five, written by hand in our words.

## The rows

- A row for each note that no other of the same code continues. The others are met along the
  way. The order is the book's: a line to its end, then the alternatives.
- Notes are numbered from 1 in each code, in that order. Those in the shared moves come
  first. The numbers can change when a note is added: never to be cited.
- A move into a note of another code is a link too, without a number.
- What is "..." in a row has its link in the row above.
- If all the notes are within the shared moves, there are no rows: only the box and the
  moves with their links.
- A line longer than the page's width, some nine moves, goes on in a second table under the
  first, with the same row numbers.

## The pages

1. The title page or the cover.
2. The contents: introduction, starting position, volumes with their moves, credits.
3. The introduction, with the disclaimer, changed: it speaks of the codes and the moves, no
   more of titles.
4. The note on the starting position.
5. For each volume: its groups; then for each group: its codes; then for each code: its
   table, and its notes in order, one to a page.
6. The credits.

**A note's page:** "C01, note 2", then all the moves of its main path, the board, the text,
"Reached from" and "Leads to".

**In "Reached from" and "Leads to"** (proposed): the note's name followed by all its moves,
"C02, note 1: 1. e4 e6 2. d4 d5 3. e5". The name alone would say nothing.

**The running head:** as decided, one level up, as a link: a note's page has its code, a
code's its group, a group's its volume; at the right the page's number.

**The bookmarks:** volume, group, code, note, the last two with their moves.

## The code

- `openings.py`: the code of each named position, and the moves of codes and groups. The
  headings made from the names go.
- `contents.py`: written again: volumes, groups, codes, rows, numbered notes, as frozen
  dataclasses. `toc` prints them as text.
- `pages.py` and `template/`: the pages above. The boards of the contents are drawn by
  `boards.py`, without coordinates.
- `paths.py`, `links.py`, `notes.py`, `moves.py`, `typeset.py`, `pdf.py`: as they are, or
  nearly.
- `sample/`: notes added where a case is missing: a row wider than the page, a note in a
  shared move, one reached by an unusual order of moves, two groups in a volume.

## The tests

- Every code of the list has its moves, and every group: none stops the tool. The groups'
  moves are printed once, for the developer to compare with ECO's.
- The shared moves followed by a row give the main path of each note, for every note.
- "..." only for what the row above has; the numbers; a move into another code; a code
  with one note; A00; a row in two tables.
- Every link leads somewhere.

## The steps

1. `openings.py` and `contents.py`, with their tests, and `toc`. design.md rewritten where
   this plan changes it.
2. `pages.py`, the template, the sample.
3. The developer judges the sample's PDF.
4. `pdf` on the real notes. The output is private.

After each of the first two, the developer runs the tests and mypy.

## Later

- The EPUB: a table nine moves wide does not fit a phone. To be decided with its own plan.
- The website: the same tables, as wide as they need.
