import chess
import pytest

from chess_scriptorium.moves import MoveLine, Part, Played, Prose, WrongMoves, read_text

TRUE_MINUS = "\u2212"


def after(*moves: str) -> chess.Board:
    board = chess.Board()
    for move in moves:
        board.push_san(move)
    return board


def read(text: str, board: chess.Board | None = None) -> tuple[Part, ...]:
    return read_text(text, board or chess.Board())


def shown(line: MoveLine) -> str:
    """Without numbers, for the tests alone."""
    words: list[str] = []
    for move in line.moves:
        words.append(move.san + move.annotation)
        words.extend(f"({shown(variation)})" for variation in move.variations)
    if line.evaluation:
        words.append(line.evaluation)
    return " ".join(words)


def line(text: str, board: chess.Board | None = None) -> str:
    (part,) = read(text, board)
    assert isinstance(part, MoveLine)
    return shown(part)


def assert_wrong(at: str, reason: str, text: str, board: chess.Board | None = None) -> None:
    with pytest.raises(WrongMoves) as caught:
        read(text, board)
    assert text[caught.value.start :].startswith(at)
    assert reason in caught.value.reason


def test_prose_is_not_read() -> None:
    text = "Nf9 is no move; 3. Bc4 `e5` *is* fine (as here).\n\n- so is this"
    assert read(text) == (Prose(text),)


def test_the_text_is_cut_at_the_brackets() -> None:
    assert read("Either [e4] or\n[d4 d5;].") == (
        Prose("Either "),
        MoveLine((Played("e4", "", ()),), None),
        Prose(" or\n"),
        MoveLine((Played("d4", "", ()), Played("d5", "", ())), None),
        Prose("."),
    )


def test_the_example_of_the_specification() -> None:
    board = chess.Board("4k3/8/8/8/8/8/4P3/4K3 w - - 0 1")
    text = "[Kf2 Ke7; Ke3 (e4 Ke6; =) Ke6; Ke4 +-]"
    assert line(text, board) == f"Kf2 Ke7 Ke3 (e4 Ke6 =) Ke6 Ke4 +{TRUE_MINUS}"


def test_a_semicolon_after_every_black_move() -> None:
    assert line("[e4 e5; Nf3 Nc6;]") == "e4 e5 Nf3 Nc6"
    assert line("[ e4  e5 ;\nNf3 ]") == "e4 e5 Nf3"
    assert_wrong("Nc6", "semicolon missing after Nc6", "[e4 e5; Nf3 Nc6]")
    assert_wrong("e5 Nf3", "semicolon missing after e5", "[e4 e5 Nf3 Nc6;]")
    assert_wrong("; e5", "semicolon only after a Black move", "[e4; e5;]")
    assert_wrong("; Nf3", "semicolon only after a Black move", "[e4 e5;; Nf3]")
    assert_wrong("e5:", "write ; instead of :", "[e4 e5: Nf3]")


def test_a_line_starts_from_the_position() -> None:
    black = after("e4")
    assert line("[e5; Nf3 Nc6;]", black) == "e5 Nf3 Nc6"
    assert_wrong("e4", "illegal move", "[e4 e5;]", black)


@pytest.mark.parametrize("typed", ["exd5 Qxd5;", "ed5 Qd5;", "ed Qd5;", "exd Qxd5;"])
def test_short_captures_are_written_in_full(typed: str) -> None:
    assert line(f"[{typed}]", after("e4", "d5")) == "exd5 Qxd5"


def test_captures() -> None:
    assert line("[e4 a6; e5 d5; ed]") == "e4 a6 e5 d5 exd6"
    assert line("[e4 a6; e5 d5; exd6]") == "e4 a6 e5 d5 exd6"
    assert_wrong("d5", "illegal move", "[d5]", after("e4", "d5"))
    assert_wrong("Nxf3", "not a capture", "[Nxf3]")
    assert_wrong("ee", "illegal move", "[ee]")
    assert_wrong("bc4", "illegal move", "[e4 e5; bc4]")
    assert line("[e4 e5; Bc4]") == "e4 e5 Bc4"


def test_which_piece() -> None:
    pawns = chess.Board("4k3/8/6p1/5P2/6p1/5P2/8/4K3 w - - 0 1")
    assert_wrong("fg", "ambiguous: ", "[fg]", pawns)
    assert line("[fg4]", pawns) == "fxg4"
    assert_wrong("Nd2", "ambiguous: ", "[d4 d5; Nf3 Nf6; Nd2]")
    assert line("[d4 d5; Nf3 Nf6; Nbd2]") == "d4 d5 Nf3 Nf6 Nbd2"
    assert line("[Ngf3]") == "Nf3"


def test_check_and_mate_exactly_when_true() -> None:
    assert line("[e4 f6; Qh5+]") == "e4 f6 Qh5+"
    assert_wrong("Qh5", "check: + missing", "[e4 f6; Qh5]")
    assert_wrong("Qh5#", "not mate", "[e4 f6; Qh5#]")
    assert_wrong("Nf3+", "not check", "[e4 e5; Nf3+]")
    assert line("[f3 e5; g4 Qh4#;]") == "f3 e5 g4 Qh4#"
    assert_wrong("Qh4", "mate: # missing", "[f3 e5; g4 Qh4;]")
    assert_wrong("Qh4+", "mate: # instead of +", "[f3 e5; g4 Qh4+;]")


def test_castling() -> None:
    assert line("[e4 e5; Nf3 Nf6; Be2 Be7; O-O 0-0;]") == "e4 e5 Nf3 Nf6 Be2 Be7 O-O O-O"
    assert_wrong("Kg1", "illegal move", "[e4 e5; Nf3 Nf6; Be2 Be7; Kg1]")
    assert_wrong("O-O", "illegal move", "[O-O]")
    long = chess.Board("4k3/8/8/8/8/8/8/R3K3 w Q - 0 1")
    assert line("[0-0-0]", long) == "O-O-O"
    assert_wrong("O-O", "illegal move", "[O-O]", long)


def test_a_promotion_needs_its_piece() -> None:
    pawn = chess.Board("7k/P7/8/8/8/8/8/K7 w - - 0 1")
    assert line("[a8=Q+]", pawn) == "a8=Q+"
    assert line("[a8Q+]", pawn) == "a8=Q+"
    assert line("[a8=N]", pawn) == "a8=N"
    assert_wrong("a8", "promotion piece missing", "[a8]", pawn)
    assert_wrong("a8=", "promotion piece missing", "[a8=]", pawn)
    assert_wrong("e4=Q", "illegal move", "[e4=Q]")


def test_annotations_touch_their_move() -> None:
    assert line("[e4! f6?!; Qh5+!?]") == "e4! f6?! Qh5+!?"
    assert_wrong("e4!!!", "not a move", "[e4!!!]")
    assert_wrong("!", "not a move", "[e4 !]")
    assert_wrong("Qh5!+", "not a move", "[e4 f6; Qh5!+]")


@pytest.mark.parametrize("sign", [f"+{TRUE_MINUS}", "±", "⩲", "=", "⩱", "∓", f"{TRUE_MINUS}+", "∞"])
def test_evaluations(sign: str) -> None:
    assert line(f"[{sign}]") == sign
    assert line(f"[e4 {sign}]") == f"e4 {sign}"
    assert line(f"[e4 e5; {sign}]") == f"e4 e5 {sign}"


def test_evaluations_with_the_keyboards_hyphen() -> None:
    assert line("[e4 f6; Qh5+ +-]") == f"e4 f6 Qh5+ +{TRUE_MINUS}"
    assert line("[-+]") == f"{TRUE_MINUS}+"


def test_wrong_evaluations() -> None:
    assert_wrong("e5", "semicolon missing after e5", "[e4 e5 =]")
    assert_wrong("= e5", "the evaluation comes last", "[e4 = e5;]")
    assert_wrong("= ±", "the evaluation comes last", "[e4 = ±]")
    assert_wrong("= (", "the evaluation comes last", "[e4 = (d4)]")
    assert_wrong("Nf3±", "put a space before ±", "[Nf3±]")
    assert_wrong("Qh5+-", "put a space before +-", "[e4 f6; Qh5+-]")
    for sign in ("+=", "+", "-", TRUE_MINUS):
        assert_wrong(sign, "not a move", f"[e4 {sign}]")


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("[e4 e5; Nf3 (f4 exf4;) Nc6;]", "e4 e5 Nf3 (f4 exf4) Nc6"),
        ("[e4 (d4) (c4) e5;]", "e4 (d4) (c4) e5"),
        ("[e4 e5; (c5; Nf3) Nf3]", "e4 e5 (c5 Nf3) Nf3"),
        (
            "[e4 e5; (c5; Nf3 (Nc3 Nc6;) d6;) Nf3]",
            "e4 e5 (c5 Nf3 (Nc3 Nc6) d6) Nf3",
        ),
        ("[e4(d4)e5;]", "e4 (d4) e5"),
        ("[e4 e5; Nf3 (f4 exf4; =) Nc6; ⩲]", "e4 e5 Nf3 (f4 exf4 =) Nc6 ⩲"),
        ("[e4 (d4) =]", "e4 (d4) ="),
    ],
)
def test_a_variation_replaces_the_move_before_it(typed: str, expected: str) -> None:
    assert line(typed) == expected


def test_a_variation_when_black_begins() -> None:
    assert line("[c5; (e5; Nf3) Nf3 d6;]", after("e4")) == "c5 (e5 Nf3) Nf3 d6"


def test_wrong_variations() -> None:
    assert_wrong("e5) e5", "illegal move", "[e4 (e5) e5;]")
    assert_wrong("Ke6;) Ke6", "illegal move", "[e4 (d4 Ke6;) Ke6;]")
    assert_wrong("; d5", "semicolon only after a Black move", "[e4 (d4; d5;) e5;]")
    assert_wrong("d5) e5", "semicolon missing after d5", "[e4 (d4 d5) e5;]")
    assert_wrong("e5 (", "semicolon missing after e5", "[e4 e5 (c5; Nf3); Nf3]")
    assert_wrong("; Nf3]", "semicolon only after a Black move", "[e4 e5; (c5; Nf3); Nf3]")
    assert_wrong("()", "empty variation", "[e4 () e5;]")
    assert_wrong("=)", "no move before =", "[e4 (=) e5;]")
    assert_wrong("(e4", "no move before (", "[(e4) d4]")


def test_round_brackets_come_in_pairs() -> None:
    assert_wrong("(d4", ") missing", "[e4 (d4 d5;]")
    assert_wrong("(d4", ") missing", "[e4 (d4 (c4) e5;]")
    assert_wrong(")", "( missing", "[e4 e5;) Nf3]")
    # What comes before is read first.
    assert_wrong("Ke3", "illegal move", "[Ke3 (d4]")


def test_square_brackets_come_in_pairs() -> None:
    assert_wrong("[]", "empty brackets", "[]")
    assert_wrong("[ ]", "empty brackets", "[ ]")
    assert_wrong("[e4", "] missing", "[e4 e5;")
    assert_wrong("[e4", "] missing", "[e4\n \ne5;]")
    assert_wrong("[e4", "] missing", "[e4 [d4]")
    assert_wrong("]", "[ missing", "e4] and [d4]")


def test_no_numbers() -> None:
    assert_wrong("1.e4", "not a move", "[1.e4 e5;]")


def test_the_board_given_is_not_moved() -> None:
    board = chess.Board()
    read("[e4 (d4 d5;) e5;]", board)
    assert board == chess.Board()
