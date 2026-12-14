"""Campaign site captures from the Internet Archive's capture index. Fixture data is placeholder."""

import urllib.error
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import pytest

from fec.fetch_raw import fetch_campaign_captures, main
from statements.wayback import (
    SITES,
    CampaignSite,
    campaign_window,
    election_day,
    fetch_captures,
    index_url,
    read_captures,
    read_saved,
    read_sites,
)
from votes.files import unpacked_count

CAPTURES = (Path(__file__).parent / "fixtures" / "wayback" / "captures.json").read_bytes()
SITE = CampaignSite("H0XX00000", 2024, "placeholder-campaign.example")


@pytest.mark.parametrize(
    ("year", "day"),
    [(2022, date(2022, 11, 8)), (2024, date(2024, 11, 5)), (2026, date(2026, 11, 3)), (2028, date(2028, 11, 7))],
)
def test_election_day_is_the_tuesday_after_the_first_monday_in_november(year, day):
    assert election_day(year) == day


def test_a_campaign_runs_from_the_year_before_through_election_day():
    assert campaign_window(2024) == (date(2023, 1, 1), date(2024, 11, 5))


def test_the_index_asks_for_html_pages_saved_during_the_campaign_one_row_per_version():
    query = parse_qsl(urlsplit(index_url(SITE)).query)
    assert ("url", "placeholder-campaign.example") in query
    assert ("matchType", "domain") in query
    assert ("from", "20230101") in query and ("to", "20241105") in query
    assert ("filter", "statuscode:200") in query and ("filter", "mimetype:text/html") in query
    assert ("collapse", "digest") in query


def test_each_capture_keeps_its_time_page_and_archive_address():
    first, second = read_captures(CAPTURES)
    assert (first.captured_at, first.page_url, first.length) == (
        datetime(2024, 3, 12, 15, 4, 5), "https://placeholder-campaign.example/", 5120,
    )
    assert first.archive_url == "https://web.archive.org/web/20240312150405/https://placeholder-campaign.example/"
    assert second.length is None


def test_a_capture_listed_twice_is_one_row_keeping_the_first_listing():
    body = (
        b'[["timestamp","original","digest","statuscode","mimetype","length"],'
        b'["20240312150405","https://x.example/","AAAA","200","text/html","10"],'
        b'["20240312150405","https://x.example/","BBBB","200","text/html","12"]]'
    )
    [capture] = read_captures(body)
    assert (capture.digest, capture.length) == ("AAAA", 10)


def test_a_site_with_no_captures_reads_as_none():
    assert read_captures(b"[]") == [] and read_captures(b"") == []


def test_a_changed_field_list_stops_the_read():
    with pytest.raises(ValueError):
        read_captures(b'[["timestamp","original"],["20240312150405","https://x.example/"]]')


def test_every_site_in_the_hand_kept_list_reads():
    sites = read_sites(SITES)
    assert sites and all(site.campaign_year >= 2022 and "/" not in site.site for site in sites)


def test_each_sites_list_is_saved_under_its_candidate_year_and_host_and_packed(tmp_path, monkeypatch):
    monkeypatch.setattr("statements.wayback.fetch", lambda url: CAPTURES)
    monkeypatch.setattr("statements.wayback.PAUSE", 0)
    archive = fetch_captures([SITE], tmp_path / "2026" / "campaign_captures" / "sites")
    assert archive is not None and unpacked_count(archive) == 1
    assert [(site, capture.page_url) for site, capture in read_saved(tmp_path)][:1] == [
        (SITE, "https://placeholder-campaign.example/"),
    ]


def test_a_site_the_index_cannot_answer_is_left_out_and_the_rest_are_kept(tmp_path, monkeypatch):
    down = CampaignSite("H0XX00001", 2024, "down.example")

    def served(url):
        if "down.example" in url:
            raise urllib.error.HTTPError(url, 503, "Service Unavailable", None, None)
        return CAPTURES

    monkeypatch.setattr("statements.wayback.fetch", served)
    monkeypatch.setattr("statements.wayback.PAUSE", 0)
    archive = fetch_captures([down, SITE], tmp_path / "sites")
    assert archive is not None and unpacked_count(archive) == 1


def test_the_nightly_fetch_saves_under_the_cycle(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("statements.wayback.read_sites", lambda: [SITE])
    monkeypatch.setattr("statements.wayback.fetch_captures", lambda sites, folder: asked.append((sites, folder)))
    assert fetch_campaign_captures(2026, tmp_path) == []
    assert asked == [([SITE], tmp_path / "2026" / "campaign_captures" / "sites")]


def test_the_nightly_command_accepts_the_captures_key(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("fec.fetch_raw.fetch_raw", lambda keys, cycle, raw_dir, last_night=None: asked.append(keys))
    monkeypatch.setattr("sys.argv", ["fetch_raw", "--raw-dir", str(tmp_path), "2026", "campaign_captures"])
    main()
    assert asked == [["campaign_captures"]]
