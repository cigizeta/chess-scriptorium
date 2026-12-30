# TODO

**Resume here (2026-12-30):** the design is settled (design.md), and the first step
is written but never run on real notes. It waits for Aio64 to change the notes' file
names (below): then the same change here, and the first real table. Next:

1. The first step: a command that prints the table of contents as text, from the
   real notes and games. It tests the hardest part before any page is made. Its
   plan, first-step-plan.md, is approved; its steps 1 and 2 are done. Step 3 is
   written, and the developer has yet to run its tests and mypy. The run on real
   notes and games comes when the developer says so.
   The notes' file names will change: the FEN in Base32, in lower case, and the FEN
   itself in the header (`fen:`), so that Windows cannot take two notes for one. It
   is requested to Aio64 (note-file-names-request.md there). `keys.py` and `notes.py`
   change when the notes are renamed, not before.
2. The developer reads the table of contents, and the rules are adjusted.
3. Then the pages: the PDF and the EPUB, and the website.
4. Publishing, only when the developer says so.
