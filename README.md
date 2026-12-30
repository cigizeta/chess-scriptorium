# chess-scriptorium
A command-line tool that turns your notes on chess positions into a book. It is written in Python.

For now it only prints the book's table of contents.

## Running it

It needs Python 3.11 or later, and Git.

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

The notes are in a Git repository of your own, in the folder `notes/`. Beside that folder, a
file `book.toml` says whose finished games count:

```toml
[accounts]
lichess = ["your-name"]
chesscom = ["your-name"]
```

Commit both to the branch `main`, then:

```bash
python chess-scriptorium.py toc ../your-notes --masters master-games.pgn
```

`--masters` is optional, and may be repeated: any collection of games, which gives the most
common path to each position. It is counted once, and this may take long.

A note is in the book when its position occurs in one of your finished games.
