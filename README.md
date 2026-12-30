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

The notes are in a Git repository of your own, in the folder `notes/` of the branch `main`.
Clone it on your computer.

Copy the example of the settings, and write yours in the copy, which Git ignores: where the
notes are, the accounts whose games count, and, if you like, some collections of master games.

```bash
cp settings.example.toml settings.toml
```

Then:

```bash
python chess-scriptorium.py toc
```

The master games give the most common path to each position. They are counted once, and this
may take long.

A note is in the book when its position occurs in one of your finished games that count.
