"""The positions here are only letters: the paths never look inside a key."""

from chess_scriptorium.counts import Counts, Edge
from chess_scriptorium.keys import START, Key
from chess_scriptorium.paths import main_paths


def counts(*rows: tuple[str, str, str, int]) -> Counts:
    """Each row: from, move, to, games. "0" is the start."""

    def key(name: str) -> Key:
        return START if name == "0" else Key(name)

    return {Edge(key(source), san, key(target)): games for source, san, target, games in rows}


def found(wanted: str, masters: Counts, own: Counts) -> list[str]:
    """The paths to the positions wanted, each as its moves."""
    keys = [START if name == "0" else Key(name) for name in wanted]
    return [
        " ".join(edge.san for edge in path.moves) for path in main_paths(keys, masters, own)
    ]


NONE: Counts = {}


def test_the_most_played_way_at_each_step() -> None:
    masters = counts(
        ("0", "a", "A", 90), ("0", "b", "B", 60), ("A", "c", "C", 20), ("B", "d", "C", 50)
    )
    assert found("C", masters, NONE) == ["b d"]


def test_the_masters_come_before_the_user() -> None:
    masters = counts(("0", "a", "A", 1), ("A", "c", "C", 1))
    own = counts(("0", "b", "B", 99), ("B", "d", "C", 99), ("C", "e", "E", 99))
    assert found("C", masters, own) == ["a c"]
    # Only the user has E: back to C by the user's games, and from there by the masters'.
    assert found("E", masters, own) == ["a c e"]
    assert found("E", NONE, own) == ["b d e"]


def test_ties() -> None:
    longer = counts(
        ("0", "z", "A", 5), ("A", "z", "D", 5), ("0", "a", "B", 5), ("B", "a", "C", 5),
        ("C", "a", "D", 5),
    )
    assert found("D", longer, NONE) == ["z z"]
    equal = counts(
        ("0", "a", "A", 5), ("0", "b", "B", 5), ("A", "z", "D", 5), ("B", "y", "D", 5)
    )
    assert found("D", equal, NONE) == ["b y"]


def test_a_circle_is_opened_nearest_to_the_start() -> None:
    masters = counts(
        ("0", "a", "A", 1), ("A", "b", "B", 9), ("B", "c", "C", 9), ("C", "d", "A", 9)
    )
    assert found("ABC", masters, NONE) == ["a", "a b", "a b c"]


def test_a_circle_left_only_with_a_longer_one() -> None:
    masters = counts(
        ("0", "a", "A", 1), ("A", "b", "B", 2), ("B", "c", "C", 5), ("C", "d", "B", 5),
        ("C", "e", "A", 4),
    )
    assert found("ABC", masters, NONE) == ["a", "a b", "a b c"]


def test_the_order_is_a_line_to_its_end_then_the_alternatives() -> None:
    masters = counts(
        ("0", "a", "A", 5), ("0", "b", "B", 9), ("B", "c", "C", 1), ("B", "d", "D", 3)
    )
    own = counts(
        ("0", "a", "A", 50), ("B", "e", "E", 2), ("B", "f", "F", 7), ("B", "g", "G", 2)
    )
    assert found("GFEDCBA0", masters, own) == [
        "", "b", "b d", "b c", "b f", "b e", "b g", "a",
    ]
