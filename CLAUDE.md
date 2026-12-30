# CLAUDE.md -- Chess Scriptorium

**Chess Scriptorium** is a command-line tool, written in Python, that turns notes on
chess positions, written in Aio64, into a book: a website, a PDF and an EPUB.

## Never leak secrets or sensitive information

Assume everything committed may become public, forever, history included. **Never write**, to any
file, commit message, issue, pull request, published page or external service:

- **Secrets:** passwords, tokens, API keys, Lichess, GitHub or other credentials of any kind, even
  expired or fake-looking ones.
- **Identifying details beyond what the project already names:** IP addresses, MAC addresses,
  e-mail addresses, share names, serial numbers, paths that reveal more than needed, and
  **machine names** and anything describing the developer's machines, how many there are, their
  hardware or age: a machine is named by its role alone, never by its hostname, in files and in
  conversation alike. Write as generally as the point allows.
- **Personal or household information:** schedules, habits, travel, when the home is empty or a
  machine is off, where the developer works or lives.

Real values live only in gitignored local files, with committed examples holding placeholders.
Before writing a file the developer may commit, check it for any of the above; when in doubt,
leave it out and ask. A leak already committed cannot be fixed by a later commit: say so at once,
so the developer can rewrite history and rotate the secret.

**The same holds in conversation:** neither Claude nor the developer mentions any of the above in
a chat. Claude never brings it up, not even to quote what it found; it names the file and line
instead. When the developer's message or pasted output carries some (a prompt with the user name,
a path, a schedule), Claude says so in one line, without repeating it, so the developer can be
more careful next time.

## Never a note in this repository

The notes are private: some are about games still being played. This repository is public, and has
only the tool.

- **No real note, nor any part of one,** in code, tests, documents, examples or commit messages: not
  its text, nor its position, nor its file's name. Tests and examples use invented ones.
- **No finished book,** no page of one, no table of contents printed from real notes.
- **Nothing of the developer's own:** accounts, games, settings. The tool is for anyone.
- **No collection of games,** nor anything made from one: Lumbra's may not be redistributed.

Downloaded games, books of master games and everything the tool writes stay in gitignored folders.

## No autonomous writes allowed

The development of this project assumes that access to NotebookEdit, Bash,
PowerShell, and Monitor is fully denied to Claude. As a consequence, Git is
also fully denied.

## claude/ organization

Each repository has its own `claude/` directory (prose, distinct from the
`.claude/` harness config), holding `TODO.md` plus `active/`, `done/`, and
`archived/`.

- `TODO.md`: the project's status and next step; start there when asked
  where the project stands.
- `active/`: work in progress.
- `done/`: completed, verified work, moved from `active/` as-is, no rename.
- `archived/`: superseded/abandoned/stale docs, moved here as-is with
  a "superseded, see X" note if applicable.

Source code must never reference a `claude/` document (bare filename or
path) -- inline the "why" directly in the code instead.

Within `claude/`, docs may reference each other, but only by bare filename,
because filenames survive moves between the three subdirectories; paths do not.

## Design first, implement later

Do not rush off implementing. First discuss the design thoroughly, one question
at a time, then write the implementation plan as a document in `claude/active/`,
and only then apply it.

## Fenced blocks

When you want the developer to run something themselves, such as shell
commands or a commit, put it inside a fenced block so that they can copy it.
Put each command in its own fenced block: three consecutive commands are
three fenced blocks, never one block holding all three. Commit messages
must be one line only.

## Development platform: Windows with Git Bash

Developed on native Windows, not WSL. The shell is **Git Bash**, never
PowerShell or cmd: every command in a fenced block uses Bash syntax.

- Windows ignores upper and lower case in file names: two names that differ only
  in that are one file. Notes' names can, so they are never checked out by the
  tool nor used as names of the files it writes.
- Text files are read and written as UTF-8 with `\n`, always said explicitly:
  Python's defaults on Windows are others.
- Git Bash rewrites arguments that look like Unix paths when calling native
  Windows programs; prefix the command with `MSYS_NO_PATHCONV=1` when that bites.

## Python

Type hints everywhere, checked in strict mode. Frozen dataclasses for the data, no
untyped dictionaries passed between functions. Few dependencies, pinned. The same
input always gives the same book.

## Sibling repositories

Read to compare, never written to from here:

- `../aio64`: the app that writes the notes. `MoveLines.kt` and `MoveLinesTest.kt`
  have the syntax of the moves in square brackets; `bookGen` makes the book of
  master games; `openings/` has the names, with their source.
- `../fattorini`: its `docs/` is a book made with Quarto, whose look this one
  starts from.

Never read the repository of the notes, whatever its name (the developer's is
`../chess-notes`): what is there is private. The tool reads it, run by the user, who says
where it is: no name or path of it is ever written in the code.

## Licensing

AGPL-3.0-only (`LICENSE`), as Aio64 and Fattorini. A dependency's license is checked
before it is added.

## No em dashes

Never write em dashes (—) or en dashes (–) to any file in this
repository, Markdown or otherwise. Write a double hyphen (--) instead.
Ordinary hyphens (-) are fine.
