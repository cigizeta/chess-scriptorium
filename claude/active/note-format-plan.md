# The notes' new format -- Plan

Status: approved (2026-12-30). Steps 1 and 2 written; the tests and mypy not run yet.
Design: design.md.

Aio64 has changed the names and the header of the notes' files, and the notes are
converted. The tool reads the new format only: nothing is kept for the old names.

## The format

- **The file:** `notes/<name>.md`. The name is the FEN in Base32: RFC 4648's
  alphabet, in lower case, without the final `=`.
- **The FEN** is the real one, with `/` and spaces, without its two counters: pieces,
  side to move, castling, en passant only when the capture is legal. It is the key the
  tool already uses everywhere.
- **Example:** `4k3/8/8/8/8/8/8/4K3 w - -` gives
  `grvtglzyf44c6obphaxtqlzyf42ewmzao4qc2ibn`.
- **One name for each position:** a name counts only if encoding its FEN again gives
  exactly the same name.
- **The header,** between two lines `---`, the first of which opens the file, has
  exactly one line `fen: <the same FEN>`. Aio64 writes it first, but its place does not
  matter. An indented `fen:` belongs to another field.
- **Other header lines** are unknown fields, ignored. `draft:` is one of them now.

## What stops the tool

Decided with the developer: whatever is not in the format is found, never skipped.
Each error names the file.

- Anything in `notes/` that is not a note: another name, an old one, a folder.
- A file that is not UTF-8, or whose lines do not end with `\n` alone.
- No header, or one never closed.
- No `fen:` line, or more than one.
- A `fen:` that is not the name's FEN, character by character.

## The code

- `keys.py`: `encoded(key)` gives the Base32 name without any extension, by the standard
  library's `base64`. `note_name` adds `.md`; the page's address, when pages are made,
  will add `.html` to the same function's result, so the two names cannot differ.
  `key_from_note_name` decodes, checks the position as today, and encodes again to
  compare.
- `notes.py`: `keys()` also reads each file and checks its header. Still through Git, from
  the commit checked out: `git ls-tree` for the names and the objects, then one
  `git cat-file --batch` for all the contents, not one process for each note. A wrong
  content raises `NotesError`. The reason given there for reading through Git, names
  that differ only in capitals, is gone. The one left: changes not committed do not
  count.
- `cli.py`: the notes left out are listed by FEN, since a Base32 name says nothing to
  who reads it.

## The tests

With invented notes only.

- Keys: the example above, written out; there and back for the starting position, en
  passant and no castling; two positions that differ only in capitals have names that
  differ without them.
- Not notes: an old name, and that name in Base32; capitals; a final `=`; another
  extension; stray final bits; Base32 of something else; no kings; en passant with
  nobody to capture; a right to castle without its rook; castling in another order.
- Notes: a right one, with `fen:` first or after an unknown field; each case under "What
  stops the tool"; an indented `fen:`; a `---` and a `fen:` in the text, after the header.

## The documents

- design.md: the notes' names and header; the page's address is the same name, from
  the FEN without counters; why the notes are read through Git.
- first-step-plan.md: the header is read too, not only the names; what `notes.py` does.
- CLAUDE.md: its line on notes' names that differ only in capitals is no longer true.
  Changed, with the developer's approval.
- TODO.md: the change is no longer awaited; next, the first real table.

## The steps

1. The code and the tests together.
2. The documents.
3. The developer runs the tests and mypy, then the command on the real notes, with the
   converted branch checked out. The output is private: what is wrong is told as a rule.
