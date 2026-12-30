# The PDF -- Plan

Status: approved (2026-12-30). Steps 1 and 2 done; step 3 written, its tests, mypy and
the first PDF still to be run.
Design: design.md.
The notes' format: `docs/note-format.md`.

Two commands make a PDF: one from the user's notes and games, one from a small sample
book that is in this repository. The EPUB and the website come later, each with its plan.

## The commands

    python chess-scriptorium.py pdf
    python chess-scriptorium.py sample

- `pdf` does what `toc` does, then writes `data/book/book.pdf`. If no finished game
  counts, there is no note to print: it stops, and says so.
- `sample` needs no settings, no network and no master games: it writes
  `data/sample/book.pdf`.
- Both need Quarto, which carries Typst and Pandoc inside. Missing, the command stops and
  says how to install it. The version is checked and written in the README when there
  is one.

## The way to the PDF

The tool writes a Quarto book, as Fattorini's `docs/` is one: a Markdown file for each
chapter, the boards as SVG files beside them, and the settings of Quarto. Quarto makes the
PDF by Typst.

- **Fattorini's setup** (decided): Quarto's own book template, orange-book, with
  Fattorini's changes: 17 x 24 cm, 12 pt, chapter titles in a closed box,
  contents that list the chapters only. Its links' footnotes are not taken: they are for
  paper.
- **Our changes to it:** our running head instead of its header, and a page of their own for
  sections, subsections and notes.
- **Blank pages before chapters** are accepted in version 1 (decided): orange-book starts
  each on an odd page, with no option.
- **A file for each chapter,** its notes inside; the introduction, the starting position
  and the credits are files of their own, and so entries of the contents.
- **Inside a chapter's file, Typst's code,** not Markdown: the notes are in strings, where no
  character means anything, neither to Pandoc nor to Typst. So the EPUB will need its own
  writer of the pages, from the same data.
- **Side margins** of 2 cm, to be judged on the sample. Fattorini's 1.3 cm are for code.
- **The same input gives the same book:** the PDF has no date of its own.

## The pages

In order: the title page, the contents, the introduction with the disclaimer, the note on
the starting position, the chapters, the credits.

- **A heading's page:** the running head, the title, then the links: its own notes, then the
  headings of the next level. Each level's title has its own look: a closed box for a
  chapter, two lines for a section, a bar at the left for a subsection. A note's is plain.
- **A note's page:** the running head, the title, the board, the text, "Reached from" and "Leads
  to". What does not fit goes on to the next page. A link's title is not printed when
  there is nothing under it.
- **The board:** drawn by python-chess, White at the bottom, with coordinates, its squares
  plain (decided: not hatched) in the palette's colors, some 9 cm wide, centered. The mark of the side to move is drawn in the same
  SVG. The FEN is its description for screen readers, never printed.
- **The bookmarks:** the whole tree, down to the notes.
- **The title page,** without a cover: title, subtitle, author. A cover replaces it: the
  image whole, never cropped nor stretched, on a page all in the palette's paper color. The
  developer's is 2:3, a little narrower than the page. PNG first; whether Quarto's Typst
  takes a PDF as an image, sharper, is to be checked.

## The text

- Everything outside brackets is escaped, so that neither Pandoc nor Typst reads anything
  in it. Line breaks are kept, and so are the spaces at the beginning of a line.
- The lines of moves: numbers from the main path, no brackets, no semicolons; the line in
  bold, variations in normal type. The moves are written in full, whatever was typed: `ed`
  is printed `exd5`, `0-0` is `O-O`. A line never breaks between a number and its move.
- Black's number is written only where needed: at the beginning, and after a variation.
- Evaluations with the true minus. The book's font may lack `⩲` and `⩱`: to be seen on the
  sample, and a second font named if so.

## The settings

New, all under `[book]`: `title` (required by `pdf` only), `subtitle`, `author`, `language`
(`en` if not given), `introduction` (a Markdown file), `cover` (an image), `license` (one
line of text), `[book.palette]` with `paper`, `text` and `accent`. Neutral colors if none is
given. `toc` goes on working without `[book]`.

## The code

- `moves.py`: the parser. The text and the position in; prose and lines of moves out, as
  frozen dataclasses. It follows the specification, and stops at the first mistake with the
  file's name, the line and the reason. Written again, not translated: python-chess has
  the rules of chess.
- `notes.py`: gives the notes with their text, not only the keys. A note without text
  is an error.
- `links.py`: the nearest notes before and after each, by the moves in the user's games.
  Circles in the moves are walked once.- `typeset.py`: the text of a note as Typst's code, the moves with their numbers.
- `pages.py`: the files of the book, from the contents, the notes and the links.
- `boards.py`: the SVG.
- `pdf.py`: writes the folder and runs Quarto; a failure is shown as Quarto says it.
- `template/`: Quarto's settings and the Typst files changed, from Fattorini's.
- `settings.py`, `cli.py`: the above.

`toc` checks the text of the notes too, since the notes are read by the same code. All the
wrong notes are listed at once, each with its FEN, its first mistake and its file; then the
tool stops.

## The sample book

In `sample/`: some ten invented notes, a few invented games in PGN, an introduction, and
settings (`sample.py` reads them). Its notes are files in a folder, not in a Git repository of
their own: they are read from there. Their names say what each is for, and the position is only
in the header. It must have at least: the starting position; a chapter with its own
note and a section; a subsection; two equal titles made longer; a transposition; a
note longer than a page; nested variations; every evaluation; Markdown's and Typst's
characters in the prose.

Its sources are committed, its PDF is not.

## The tests

- The moves: every example of the specification, right and wrong, and Aio64's own cases.
- The printed line: numbers when Black begins, after a variation, in a nested one; short
  captures written in full.
- The text: characters that mean something to Markdown or Typst; line breaks.
- Links: nearest only, through positions without notes, transposed, in a circle.
- Pages: the order, each heading's links; the sample book whole, as Markdown.
- Quarto itself is not run by the tests: the developer looks at the sample's PDF.

## To check while writing

Not known yet, each could change a detail above:

- how orange-book's header is replaced, and whether links between chapters and the
  bookmarks work down to the notes;
- the exact license of the pieces' drawings in python-chess, before publishing: they are Colin
  M.L. Burnett's, the same as on the developer's cover (orange-book is MIT-0);
- which of Typst's built-in fonts have all the evaluations' signs.

## The steps

1. `moves.py` and `notes.py`, with their tests.
2. `links.py`, with its tests.
3. The sample book, `boards.py`, `pages.py`, the settings, the template, `pdf.py`.
4. The developer reads the sample's PDF, and the look is adjusted.
5. The developer runs `pdf` on the real notes. The output is private.

After each of the first three, the developer runs the tests and mypy.
