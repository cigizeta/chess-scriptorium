# chess-scriptorium
A command-line tool that turns your notes on chess positions into a book. It is written in Python.

For now it only prints the book's table of contents.

## Running it

It needs Python 3.14 or later, and Git.

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

The notes are in a Git repository of your own, in the folder `notes/`. Clone it on your
computer, and check out the branch or tag you want: the book is made from that commit.

If the program that writes your notes uses a branch of its own, check it out with `--detach`.
Here it is called `notes`:

```bash
git -C ../your-notes fetch --prune
git -C ../your-notes switch --detach origin/notes
```

The same two commands bring the newer notes. Without `--detach`, Git makes a local branch,
which no longer matches if the one on the server is deleted and made again, as after a merge.

On Windows, Git may show some notes as modified when you have not touched them: their names
differ only in capitals, and Windows takes them for one file. Never commit from there. The book
is not affected, since the tool reads the commit and not the files.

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
