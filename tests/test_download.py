"""No network: the sites' answers are invented."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from chess_scriptorium.download import DownloadError, download
from chess_scriptorium.settings import Accounts

NOW = datetime(2020, 6, 15, 12, tzinfo=UTC)
DAY = timedelta(days=1)
LICHESS = Accounts(("one",), ())
CHESSCOM = Accounts((), ("two",))


def milliseconds(moment: datetime) -> int:
    return int(moment.timestamp() * 1000)


class Site:
    """Answers with the address itself, and remembers what was asked."""

    def __init__(self, *months: str) -> None:
        self.months = months
        self.asked: list[str] = []

    def get(self, url: str) -> bytes:
        self.asked.append(url)
        if url.endswith("/archives"):
            base = url.removesuffix("/archives")
            return json.dumps({"archives": [f"{base}/{month}" for month in self.months]}).encode()
        return url.encode()

    def limits(self) -> list[tuple[str, int | None, int | None]]:
        """Of each request to Lichess: the kinds of games, since and until."""
        found: list[tuple[str, int | None, int | None]] = []
        for url in self.asked:
            query = parse_qs(urlsplit(url).query)
            assert query["ongoing"] == ["false"]
            since, until = (int(query[name][0]) if name in query else None for name in ("since", "until"))
            found.append((query["perfType"][0].split(",")[-1], since, until))
        return found

    def fetched_months(self) -> list[str]:
        return [url.split("/games/")[1] for url in self.asked[1:]]


def test_lichess_the_first_time(tmp_path: Path) -> None:
    site = Site()
    files = download(LICHESS, tmp_path, NOW, site.get)
    limit = milliseconds(NOW - DAY)
    assert site.limits() == [
        ("classical", None, limit),
        ("classical", limit + 1, None),
        ("correspondence", None, None),
    ]
    assert [file.name for file in files] == [
        f"{limit}.ndjson",
        "recent.ndjson",
        "correspondence.ndjson",
    ]
    assert all(file.is_file() for file in files)


def test_lichess_again_soon(tmp_path: Path) -> None:
    download(LICHESS, tmp_path, NOW, Site().get)
    site = Site()
    files = download(LICHESS, tmp_path, NOW + DAY / 2, site.get)
    limit = milliseconds(NOW - DAY)
    assert site.limits() == [("classical", limit + 1, None), ("correspondence", None, None)]
    assert len(files) == 3


def test_lichess_again_later(tmp_path: Path) -> None:
    download(LICHESS, tmp_path, NOW, Site().get)
    site = Site()
    files = download(LICHESS, tmp_path, NOW + 9 * DAY, site.get)
    before, after = milliseconds(NOW - DAY), milliseconds(NOW + 8 * DAY)
    assert site.limits() == [
        ("classical", before + 1, after),
        ("classical", after + 1, None),
        ("correspondence", None, None),
    ]
    assert len(files) == 4


def test_chesscom_asks_again_for_the_last_two_months(tmp_path: Path) -> None:
    first = Site("2020/01", "2020/02", "2020/03")
    files = download(CHESSCOM, tmp_path, NOW, first.get)
    assert first.fetched_months() == ["2020/01", "2020/02", "2020/03"]
    assert [file.name for file in files] == ["2020-01.json", "2020-02.json", "2020-03.json"]
    second = Site("2020/01", "2020/02", "2020/03", "2020/06")
    files = download(CHESSCOM, tmp_path, NOW, second.get)
    assert second.fetched_months() == ["2020/02", "2020/03", "2020/06"]
    assert len(files) == 4


def test_a_failure_stops_everything(tmp_path: Path) -> None:
    def fail(url: str) -> bytes:
        raise DownloadError("invented")

    for accounts in (LICHESS, CHESSCOM):
        with pytest.raises(DownloadError):
            download(accounts, tmp_path, NOW, fail)
    assert not [path for path in tmp_path.rglob("*") if path.is_file()]


@pytest.mark.parametrize("answer", [b"not json", b"{}", b"[]", b'{"archives": ["elsewhere"]}'])
def test_an_unknown_list_of_months(tmp_path: Path, answer: bytes) -> None:
    with pytest.raises(DownloadError):
        download(CHESSCOM, tmp_path, NOW, lambda url: answer)
