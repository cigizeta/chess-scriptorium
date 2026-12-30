# Chess Scriptorium -- Design

Status: discussed and decided with the developer (2026-12-30), but for the last
section. The first step is done: a command that prints the table of contents as text
(first-step-plan.md). No page is made yet.

## What it is

A command-line tool that turns notes on chess positions into a book: a website, a
PDF and an EPUB. There is one note for each position, written to a specification
that this repository will have (`docs/note-format.md`). Aio64 is one program that
writes such notes: nothing here depends on it. They are printed as they are, word
for word.

It is for anyone, with their own notes and their own games. The developer's book,
"A Chess Zibaldone", is the first one made with it: a proof of concept of a
method, a note before every move, not a treatise. It is published only when the
developer says so.

## The repositories

- **`chess-scriptorium`, public:** this one, only the tool. Never a note, not even
  in finished pages; its tests use invented ones. Nothing of the developer's.
- **The notes' repository, private:** the notes, and nothing else. Each user
  sets one up by hand, names it as they like, and has a local clone.
  The tool is told where it is, and never assumes a name. The developer's is
  `chess-notes`.
- **The finished book,** only the pages, wherever the user publishes it. The
  developer's will be in `chess-zibaldone`, public, on GitHub Pages, at
  `cigizeta.github.io/chess-zibaldone/`.

## What comes in

### The notes

- `notes/<name>.md` in the notes' repository. The name is the FEN in Base32: RFC 4648's
  alphabet, in lower case, without the final `=`. The FEN is without its two counters:
  pieces, side to move, castling, en passant only when the capture is legal.
  `4k3/8/8/8/8/8/8/4K3 w - -` gives `grvtglzyf44c6obphaxtqlzyf42ewmzao4qc2ibn`.
- UTF-8, `\n`. A header between two lines `---`, with exactly one line
  `fen: <the same FEN>`. Fields the tool does not know are ignored.
- **The format is required:** a file in `notes/` that is not a note, or a header
  without its `fen:` or with one that contradicts the name, stops the tool. Skipped,
  it would never be noticed.
- The text is plain, not Markdown: every character is printed as typed, line
  breaks kept. So whatever means something to Markdown or Typst is escaped.

### The moves in the text

- In square brackets, each line from the note's position, without numbers:
  `[e4 e5; Nf3 (f4 exf4;) Nc6;]`. The full rules will be in the specification.
- A semicolon right after every Black move. `x` may be left out, and a pawn's
  capture may be only its two files (`fg`); `+` and `#` are always there; castling
  with letters or zeros; `!`, `?` and the like touch the move.
- A variation, in round brackets, replaces the move just before it, as in PGN.
  They can be nested.
- An evaluation can come last, in a line or in a variation: `+-` (with a hyphen or
  a true minus, printed as the latter) `±` `⩲` `=` `⩱` `∓` `-+` `∞`. They are the
  author's own.
- The parser follows the specification, whatever program wrote the note, and stops
  with the file's name at a line it cannot read.
- Printed with move numbers, which nobody types, and without the semicolons:
  `1.e4 e5 2.Nf3 (2.f4 exf4) 2...Nc6`. Without the square brackets too: the line is in
  bold, its variations in normal type. It stays inside the sentence where it was
  typed. Pieces are letters, not figures.

### The book's settings

In `settings.toml`, in the clone of this repository, ignored by Git;
`settings.example.toml` is committed, with placeholders. Where the notes and the
master games are, the accounts whose games count and from which day; then title,
subtitle, author, language, cover, palette, the introduction, the book's license.
What is the author's own is there, never in what is committed: the warning that the
author is a club player is in the developer's introduction.

### The games

- The user's finished games, downloaded from Lichess and Chess.com by the accounts
  in the settings, without a token. They are kept on the computer, and only the
  new ones are asked for the next time.
- A game in progress is ignored. Variants and custom starting positions are
  skipped.
- If a download fails, the tool stops: never a book from an incomplete list.

### The master games

- Any PGN files the user prefers; the developer uses Lumbra's collection. The tool
  counts, for each position, the games that played each move, transpositions
  pooled. No minimum of games.
- Each game counts up to its last position named by Lichess, no further.
- An aid for the main paths and the order of the notes, nothing else: it never
  adds anything to the book.
- Neither the collection nor what is made from it is ever committed.

### The openings' codes

- Lichess's list (`lichess-org/chess-openings`, CC0), copied here at a pinned
  commit. Used exactly as it is: no corrections, nothing to curate. Only its codes and
  moves are printed, not its names.
- A position never has two codes: if two lines lead to the same one, the first
  wins. A test looks for such lines.

## Which notes are published

Those whose position occurs in at least one finished game of the user's. Ongoing
games play no part: they are never fetched, and nothing is held back because of
them. A setting, `finished_since`, leaves out the games that ended before a day: for
the main paths and the order too, as if they had not been played. Whatever is left out is said only in the terminal, never in the book.

## The main path to a position

One for each position, found step by step: from the position, back to the one most
games came from, and so on to the start.

- **The master games first.** The user's own only where those have nothing: such a
  position is followed back through the user's games to the first one the masters
  have, and from there by the masters.
- Not the most common whole sequence of moves: that would not give a tree, and
  would need the games themselves.

The paths form a tree, and each gives its position:

- **the move number:** the length of the path;
- **the opening's code,** as C01: the one of the last position on the path that has one,
  itself included;
- **the place in the book,** by that code.

## The table of contents

As in the old Encyclopaedia of Chess Openings: its layout only, never its content. The
details are in encyclopedia-plan.md. The first design had chapters made from the openings'
names, and notes titled "French Defense, after 2...d5": those titles said nothing.

- **Volumes A to E, groups C0 to C9, codes C00 to C99,** only those that have notes. The
  starting position, which has no code, comes before everything.
- **For each code a table** of the lines that lead to its notes. A move is a link when
  there is a note on the position after it: a note's place in the table is its title.
- **In one code, the notes come depth-first,** in preorder, along the tree of
  the main paths: a line to its end, then the alternatives. At a branch, the move
  most played by the masters first, then those only in the user's games, by how
  often they were played; ties alphabetically. They are numbered in this order.

## A note on the page

1. **Its name,** "C01, note 2", then all the moves of its main path. The number can change
   when notes are added: never recorded.
2. **The board,** from the FEN, always with White at the bottom. Proposed: a small
   white or black square beside it, at that side's edge, says who is to move.
   Under it, neither the FEN nor a link to analyze the position elsewhere. At most,
   on the website, a button that copies the FEN: to be decided with the website.
3. **The text.**
4. **The links,** "Reached from" and "Leads to", the notes' names with all their moves: the
   moves between, in brackets, were tried and were confusing. They follow only moves played in the user's finished games, to the nearest notes, through positions
   without one, stopping at the first that has it. They show the transpositions,
   since the table of contents puts each note in one place only. They are there from
   the first version.

## The order of the book

1. The title page: title, subtitle, author, with the user's cover if there is one.
2. The contents: the introduction, the starting position, the volumes, the credits.
3. The introduction, the user's, in Markdown, unlike the notes: a file named in the
   settings, never in this repository. Then the tool's disclaimer, which is there also
   without an introduction.
4. The notes.
5. The credits, by the tool, with the book's license.

The tool adds a disclaimer after the user's introduction: the codes and the moves
follow the most common path to each position, and there may be others.

Algebraic notation only. A switch to the descriptive one may come later, or never.

## The website's addresses

A note's address is its file's name, with `.html` instead of `.md`: the FEN without its
two counters, in Base32, made by the same function for both. It never changes. An encoding, not a hash: two notes can never share
one, so there is nothing to check. Not Base64, nor the FEN itself: Windows, where
the pages are written, ignores upper and lower case.

## The look

Quarto, starting from Fattorini's `docs/`, its design settled there point by point:

- Two profiles over the same pages: the website; the PDF and the EPUB.
- **The PDF** by Typst, never LaTeX: 17 x 24 cm, text at 12 pt, chapter titles in a
  closed box. It is made first, and its look judged on a sample book of invented
  notes, committed.
- **The PDF is for the screen,** not to be printed: each note starts on a page of its
  own, and so does each heading. A page is a heading's or a note's, never both.
- **The contents, level by level:** the book's table of contents lists the volumes only. A
  volume's page lists its groups, and a group's page its codes: for each a small board, its
  moves and its page, five to a page. Every entry is a link.
- **The running head, in the PDF:** at the top of the page, the name of what the page is
  under, "C01", as a link one level up, and the page's number. A volume's
  page has only the number. No trail and no link to the contents: books have none, and the
  PDF's bookmarks show the whole tree.
- Proposed: the PDF's bookmarks and the EPUB's own menu show the whole tree.
- **The website:** light only; no search, no menu, no sidebar; one layout at every
  width; a fixed bar with the name, leading home. The homepage has the
  introduction, then the whole table of contents. Above a note, a small trail:
  Home, volume, group, code.
- **The EPUB's cover:** a PNG made from the cover's SVG, never taller than the
  screen.
- **The palette** is a setting, neutral if none is given. The Zibaldone's, from its
  cover: cream `#F2E9D5`, dark brown `#241C15`, brick red `#A93220`.
- **The credits,** printed by the tool at the end of every book: Lichess's names,
  the drawings of the pieces, python-chess.

## The code

- **Python,** with python-chess: it reads PGN, and draws the boards. Type hints
  everywhere, checked in strict mode. Few dependencies, pinned.
- **AGPL-3.0,** as Aio64 and Fattorini. python-chess is under the GPL: its version
  to be confirmed when the project is set up. The Zibaldone itself is CC BY-NC-SA
  4.0, a setting of its own.

## Proposed, not settled

- The starting position is titled "The starting position".
- In the clone, the notes are read through Git, not from the files on disk:
  only what is committed counts, exactly as it was committed. The commit checked out
  (decided), whatever branch or tag it is: the user chooses with Git, and the tool
  knows no branch's name. The date of the latest commit is printed, so that an old
  clone is noticed.
- The master games are optional: without them, the main paths come from the user's
  games alone.
- Without a cover, a plain title page.
- The book is written to a local folder; publishing it is a separate step, by hand.
- PGN files as another source of the user's own games, later.
- Ties and circles in the main paths: the rules are in first-step-plan.md.
