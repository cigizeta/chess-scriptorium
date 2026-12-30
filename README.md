# Chess Scriptorium

<div align="center">

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo/logo-dark.svg">
  <img src="docs/logo/logo.svg" alt="Chess Scriptorium's logo: a white pawn on a dark square, with three blue paths leading down from it to three squares" width="224">
</picture>

<br>
<br>

</div>

Chess Scriptorium is a command-line tool, written in Python, that turns your finished games and
your notes on chess positions into a website, laid out like the printed encyclopedias of chess
openings. The games come from Lichess and Chess.com. The notes are Markdown files, one for each
position, in a [simple format](docs/note-format.md) that any program can write.

## The book

- **Contents:** the openings and their variations, by name, each with its codes, from A00 to E99.
- **Tables:** each code has a page, with one table of the games that reach it. A row has the first
  twelve moves of each side, and games that part later share it.
- **Footnotes:** below the table, the rest of each game to its last move, with its result and how
  it ended.
- **Notes:** a move that leads to a position with a note is underlined, and links to it. The note's
  page has the board, the text, and the way back to the table.

The book never says who played. Nor is it a database of games: a game is in it only if

- it goes on after its row in the table, so that short games stay out;
- it is annotated to the end, with a note on its last position or on the one before.

A note is in the book when its position occurs in one of these games.

## Running Chess Scriptorium

It needs Python 3.14 or later, and Git. The commands are for Git Bash on Windows; elsewhere, the
second one is `source .venv/bin/activate`.

```bash
python -m venv .venv
```

```bash
source .venv/Scripts/activate
```

```bash
pip install -r requirements.txt
```

To see how a book looks, make the sample one, from invented games and notes. The folder must be
new, or empty:

```bash
python chess-scriptorium.py sample ../sample-book
```

Then open `index.html`, in that folder, with your browser.

### Your own book

Copy the example of the settings, and write yours in the copy, which Git ignores: where the notes
are, the accounts whose games count, and the book's title and author.

```bash
cp settings.example.toml settings.toml
```

Then make the book, in a folder that is again new, or empty:

```bash
python chess-scriptorium.py site ../your-book
```

It downloads your new games, says which notes it leaves out, and writes the pages. They are plain
files, which any web server can publish as they are.

### Your notes

The notes are in a Git repository of your own, in the folder `notes/`. Clone it on your computer,
and check out the branch or tag you want: the book is made from that commit.

If the program that writes your notes uses a branch of its own, check it out with `--detach`. Here
the branch is called `notes`:

```bash
git -C ../your-notes fetch --prune
```

```bash
git -C ../your-notes switch --detach origin/notes
```

The same two commands bring the newer notes. Without `--detach`, Git makes a local branch, which no
longer matches if the one on the server is deleted and made again, as after a merge.

## Acknowledgments

The codes and names of the openings are from
[Lichess's list](https://github.com/lichess-org/chess-openings), in the public domain (CC0). The
rules of chess, and the drawings of the boards, are from
[python-chess](https://github.com/niklasf/python-chess). The pieces, and the pawn in the logo, are
by Colin M.L. Burnett.

## License

Copyright (C) 2026 Calogero Zarba

This program is free software: you can redistribute it and/or modify it
under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, version 3.

This program is distributed in the hope that it will be useful, but
WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
or FITNESS FOR A PARTICULAR PURPOSE. See the GNU Affero General Public
License for more details: the full text is in `LICENSE`.
