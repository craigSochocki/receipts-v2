import io
import json
import urllib.error
from datetime import date
from urllib.parse import parse_qs, urlparse

import pytest

from lobbying import lda
from votes.files import unpack, unpacked_count


def filing(uuid: str, posted: str, client: str = "PLACEHOLDER CLIENT") -> dict:
    return {
        "filing_uuid": uuid,
        "filing_type": "Q1",
        "filing_year": 2025,
        "filing_period": "first_quarter",
        "dt_posted": f"{posted}T12:00:00-05:00",
        "client": {"name": client},
        "lobbying_activities": [],
    }


class FakeLda:
    """Serves the filings it holds 2 to a page, like the real list, and records each request."""

    def __init__(self, monkeypatch, filings: list[dict], page_size: int = 2) -> None:
        self.filings = filings
        self.page_size = page_size
        self.requests: list[tuple[dict[str, str], str | None]] = []
        monkeypatch.setattr("urllib.request.urlopen", self.urlopen)
        monkeypatch.setattr("time.sleep", lambda _: None)

    def urlopen(self, request, timeout=None):
        query = {k: v[0] for k, v in parse_qs(urlparse(request.full_url).query).items()}
        self.requests.append((query, request.get_header("Authorization")))
        if request.get_header("Authorization") != "Token good-key":
            raise urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, None)
        rows = [f for f in self.filings if "filing_dt_posted_after" not in query or f["dt_posted"][:10] > query["filing_dt_posted_after"]]
        page = int(query.get("page", 1))
        chunk = rows[(page - 1) * self.page_size : page * self.page_size]
        more = page * self.page_size < len(rows)
        body = {"count": len(rows), "next": "https://lda.gov/next" if more else None, "previous": None, "results": chunk}
        return io.BytesIO(json.dumps(body).encode())


def test_quarters_run_from_the_start_year_through_the_quarter_today_is_in():
    assert lda.quarters(date(2026, 12, 9))[0] == (2025, "first_quarter")
    assert lda.quarters(date(2026, 12, 9))[-1] == (2026, "fourth_quarter")
    assert len(lda.quarters(date(2026, 12, 9))) == 8
    assert lda.quarters(date(2025, 2, 1)) == [(2025, "first_quarter")]


def test_a_quarter_is_saved_page_by_page_and_packed(monkeypatch, tmp_path):
    fake = FakeLda(monkeypatch, [filing(f"u{i}", "2025-01-10") for i in range(5)])
    folder = tmp_path / "2026" / "lda_filings" / "2025_first_quarter"
    archive = lda.fetch_quarter(2025, "first_quarter", folder, "good-key")
    assert unpacked_count(archive) == 3
    assert [query["page"] for query, _ in fake.requests] == ["1", "2", "3"]
    assert all(query["page_size"] == "25" for query, _ in fake.requests)
    assert sorted(f["filing_uuid"] for f in lda.read_saved(tmp_path)) == ["u0", "u1", "u2", "u3", "u4"]


def test_the_key_goes_in_the_header_and_never_in_an_address(monkeypatch, tmp_path):
    fake = FakeLda(monkeypatch, [filing("u1", "2025-01-10")])
    lda.fetch_quarter(2025, "first_quarter", tmp_path / "2025_first_quarter", "good-key")
    [(query, header)] = fake.requests
    assert header == "Token good-key"
    assert "good-key" not in json.dumps(query)


def test_a_restored_quarter_asks_only_for_filings_posted_since_its_newest(monkeypatch, tmp_path):
    first = FakeLda(monkeypatch, [filing("u1", "2025-01-10"), filing("u2", "2025-01-12")])
    folder = tmp_path / "2026" / "lda_filings" / "2025_first_quarter"
    archive = lda.fetch_quarter(2025, "first_quarter", folder, "good-key")
    restored = unpack(archive)
    assert restored == folder
    second = FakeLda(monkeypatch, [filing("u1", "2025-01-10"), filing("u2", "2025-01-12"), filing("u3", "2025-01-20")])
    lda.fetch_quarter(2025, "first_quarter", folder, "good-key")
    assert [query["filing_dt_posted_after"] for query, _ in second.requests] == ["2025-01-11"]
    assert len(first.requests) == 1
    assert sorted(f["filing_uuid"] for f in lda.read_saved(tmp_path)) == ["u1", "u2", "u3"]


def test_a_filing_a_later_page_serves_again_is_read_once_as_the_later_page_has_it(tmp_path):
    folder = tmp_path / "2026" / "lda_filings" / "2025_first_quarter"
    folder.mkdir(parents=True)
    old, new = filing("u1", "2025-01-10", "OLD NAME"), filing("u1", "2025-01-30", "NEW NAME")
    (folder / "page-0001.json").write_text(json.dumps({"results": [old]}))
    (folder / "since-2025-01-09-0001.json").write_text(json.dumps({"results": [new]}))
    [only] = lda.read_saved(tmp_path)
    assert only["client"]["name"] == "NEW NAME"


def test_a_refused_key_stops_the_fetch_with_the_status(monkeypatch, tmp_path):
    FakeLda(monkeypatch, [filing("u1", "2025-01-10")])
    with pytest.raises(SystemExit, match="refused it .401."):
        lda.fetch_quarter(2025, "first_quarter", tmp_path / "2025_first_quarter", "bad-key")


def test_a_quarter_restored_from_a_sample_run_is_fetched_whole(monkeypatch, tmp_path):
    folder = tmp_path / "2026" / "lda_filings" / "2025_first_quarter"
    filings = [filing(f"u{i}", "2025-01-10") for i in range(5)]
    FakeLda(monkeypatch, filings)
    unpack(lda.fetch_quarter(2025, "first_quarter", folder, "good-key", limit=1))
    assert len(lda.read_saved(tmp_path)) == 2
    whole = FakeLda(monkeypatch, filings)
    lda.fetch_quarter(2025, "first_quarter", folder, "good-key")
    assert all("filing_dt_posted_after" not in query for query, _ in whole.requests)
    assert len(lda.read_saved(tmp_path)) == 5
    assert not (folder / lda.SAMPLE_MARK).exists()
