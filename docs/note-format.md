# The format of the notes

Chess Scriptorium makes a book from notes on chess positions, one note for each
position. This is how their files are written.

The author of this repository writes notes with
[Aio64](https://github.com/cigizeta/aio64), which follows this format. Nothing here
depends on it: you can use a program of your own, or a plain text editor.

The format is strict. Whatever does not follow it is an error, never skipped or
guessed: a mistake left out of the book without a word would not be noticed.

## An example

An invented note, on the position `4k3/8/8/8/8/8/4P3/4K3 w - -`. Its file is
`notes/grvtglzyf44c6obphaxtqlzukazs6nclgmqhoibneawq.md`:

```
---
fen: 4k3/8/8/8/8/8/4P3/4K3 w - -
---

The king goes first, and the pawn waits:
[Kf2 Ke7; Ke3 (e4 Ke6; =) Ke6; Ke4 +-]

White has the opposition. With the pawn already on e4, that is lost.
```

## The repository

The notes are in a Git repository, in a folder `notes/` at its root. The folder has
nothing but notes: no other files, and no folders. Outside it there can be anything.

Only what is committed counts, in the commit checked out.

## The position

A position is written as its FEN without the last two fields, the counters of moves.
Four fields are left, with one space between them:

1. the pieces;
2. the side to move, `w` or `b`;
3. the castling rights, in the order `KQkq`, or `-`. Each needs its king and its rook
   on their original squares;
4. the en passant square, or `-`. It is there only when a pawn can legally capture on it,
   not after every double step.

The position must be a legal one. Written so, a position has one FEN only, however it
was reached.

## The file's name

The name is the FEN in Base32, then `.md`:

- the FEN's characters are ASCII, one byte each;
- the alphabet is that of
  [RFC 4648](https://www.rfc-editor.org/rfc/rfc4648#section-6), in lower case: `a` to
  `z`, then `2` to `7`;
- the final `=` signs are left out.

| FEN | Name |
|---|---|
| `4k3/8/8/8/8/8/8/4K3 w - -` | `grvtglzyf44c6obphaxtqlzyf42ewmzao4qc2ibn.md` |
| `4k3/8/8/8/8/8/4P3/4K3 w - -` | `grvtglzyf44c6obphaxtqlzukazs6nclgmqhoibneawq.md` |

A name is right only if encoding its FEN again gives exactly the same name.

The FEN itself cannot be the name: its capitals tell White's pieces from Black's, and
Windows and macOS usually do not tell them apart in the names of files.

## The file

- UTF-8, without a byte order mark. Lines end with a line feed alone (`\n`).
- **The header** comes first: a line `---`, the fields, another line `---`. Nothing is
  before it.
- **The field `fen:`** is required, once, at the beginning of its line: `fen:`, one
  space, and the same FEN as in the name.
- **Other fields** are allowed, and ignored.
- **The text** is all the rest. Blank lines at its beginning and at its end do not
  count.

## The text

The text is plain, not Markdown: every character is printed as it is typed, and line
breaks are kept. Only square brackets have a meaning: they hold moves. So they
cannot be used for anything else.

A note has some text: one with only blank lines after the header is an error.

## The moves

`[e4 e5; Nf3 Nc6;]` is a line of moves. It starts from the note's position, which says
who is to move: there are no move numbers, and no dots when Black begins.

The moves are in algebraic notation, with the English letters `K`, `Q`, `R`, `B` and
`N`. Each must be legal.

- **Semicolon:** right after every Black move, the last one too, and nowhere else.
- **Spaces** separate the moves; around semicolons and round brackets they are
  optional. A line can go on after a line break, but not after a blank line.
- **Captures:** the `x` can be left out, but it is wrong on a move that captures
  nothing. A pawn's capture always says the file it comes from, and can be only the two
  files: `fxg5`, `fg5`, `fxg` and `fg` are all right. `bc4` is a pawn's capture, `Bc4` a
  bishop's move.
- **Which piece:** when more than one can make the move, its file, its rank or both are
  added, `Nbd2`. More than needed is accepted, less is an error.
- **Check and mate:** `+` and `#` are there exactly when they are true. Mate is `#`,
  not `+`.
- **Castling:** `O-O` and `O-O-O`, with capital letters, or `0-0` and `0-0-0`, with zeros.
- **Promotion:** `e8=Q` or `e8Q`. The piece is required.
- **Annotations:** `!`, `?`, `!!`, `??`, `!?` or `?!`, touching the move, after its `+` or
  `#`: `Qh5+!?`.

Empty brackets, square brackets inside others, and one without its pair are errors.

### Variations

A variation, in round brackets, replaces the move just before it, as in PGN. After it,
the line goes on as if it were not there:

    [e4 e5; Nf3 (f4 exf4;) Nc6;]

- The semicolon stays right after the Black move, so before the variation that replaces
  it: `[e4 e5; (c5; Nf3) Nf3]`.
- Several in a row all replace the same move: `[e4 (d4) (c4) e5;]`.
- They can be nested: `[e4 e5; (c5; Nf3 (Nc3 Nc6;) d6;) Nf3]`.
- Each has at least one move.

Outside square brackets, round ones are only text.

### Evaluations

A line can end with a judgement on its last position, and so can each variation. It is
the last thing there, after a space: `[e4 e5; Nf3 (f4 exf4; =) Nc6; ⩲]`. Alone in a
line, `[⩲]`, it judges the note's own position.

| Sign | Meaning |
|---|---|
| `+−` or `+-` | White is winning |
| `±` | White is clearly better |
| `⩲` | White is slightly better |
| `=` | Equal |
| `⩱` | Black is slightly better |
| `∓` | Black is clearly better |
| `−+` or `-+` | Black is winning |
| `∞` | Unclear |

The two for a winning side can be written with a true minus sign (U+2212) or with the
keyboard's hyphen. Nothing else stands for a sign: `+=` is an error.
