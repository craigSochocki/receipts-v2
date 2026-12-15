"""Campaign site captures from the Internet Archive's capture index. Fixture data is placeholder."""

import http.client
import json
import re
import shutil
import urllib.error
from datetime import date, datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import pytest

from fec.fetch_raw import fetch_campaign_captures, main
from statements.wayback import (
    SITES,
    CampaignSite,
    campaign_sites,
    campaign_window,
    election_day,
    fetch_captures,
    file_name,
    index_url,
    last_campaigns,
    read_captures,
    read_saved,
    read_sites,
)
from votes.files import unpacked_count

RAW = Path(__file__).parent / "fixtures" / "raw" / "2026"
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


@pytest.mark.parametrize(
    ("page", "asked"),
    [
        ("https://www.placeholder-campaign.example/", True),
        ("http://placeholder-campaign.example:80", True),
        ("https://placeholder-campaign.example/Issues/health-care", True),
        ("https://placeholder-campaign.example/about", False),
        ("https://placeholder-campaign.example/privacy-policy", False),
    ],
)
def test_the_index_asks_only_for_home_and_issues_pages(page, asked):
    filters = [value for key, value in parse_qsl(urlsplit(index_url(SITE)).query) if key == "filter"]
    wanted = next(value.removeprefix("original:") for value in filters if value.startswith("original:"))
    skipped = next(value.removeprefix("!original:") for value in filters if value.startswith("!original:"))
    assert (re.fullmatch(wanted, page) is not None and re.fullmatch(skipped, page) is None) is asked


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


@pytest.mark.parametrize(
    "failure",
    [
        urllib.error.HTTPError("https://web.archive.org/", 503, "Service Unavailable", None, None),
        http.client.IncompleteRead(b"[[partial"),
    ],
)
def test_a_site_the_index_cannot_answer_is_left_out_and_the_rest_are_kept(tmp_path, monkeypatch, failure):
    down = CampaignSite("H0XX00001", 2024, "down.example")

    def served(url):
        if "down.example" in url:
            raise failure
        return CAPTURES

    monkeypatch.setattr("statements.wayback.fetch", served)
    monkeypatch.setattr("statements.wayback.PAUSE", 0)
    archive = fetch_captures([down, SITE], tmp_path / "sites")
    assert archive is not None and unpacked_count(archive) == 1


def test_the_nightly_fetch_reads_the_saved_roster_and_websites_and_saves_under_the_cycle(tmp_path, monkeypatch):
    for key in ("legislators", "campaign_websites"):
        shutil.copytree(RAW / key, tmp_path / "2026" / key)
    asked = []
    monkeypatch.setattr("statements.wayback.read_sites", lambda: [SITE])
    monkeypatch.setattr("statements.wayback.fetch_captures", lambda sites, folder: asked.append((sites, folder)))
    assert fetch_campaign_captures(2026, tmp_path) == []
    assert asked == [(
        [SITE, CampaignSite("H6XX01001", 2024, "placeholder-campaign.example")],
        tmp_path / "2026" / "campaign_captures" / "sites",
    )]


def test_a_members_last_campaign_is_the_year_before_their_term_or_the_special_election_year(tmp_path):
    roster = tmp_path / "roster.json"
    roster.write_text(json.dumps([
        {"id": {"fec": ["H2XX02002", "S0XX00022"]}, "terms": [
            {"type": "rep", "start": "2021-01-03"}, {"type": "sen", "start": "2025-01-03"},
        ]},
        {"id": {"fec": ["H6XX09009"]}, "terms": [{"type": "rep", "start": "2025-09-16"}]},
        {"id": {}, "terms": [{"type": "sen", "start": "2025-01-03"}]},
    ]))
    assert last_campaigns(roster) == {"S0XX00022": 2024, "H6XX09009": 2025}


def test_the_fec_website_comes_first_and_the_hand_list_fills_the_blanks():
    hand_kept = [
        CampaignSite("H6XX01001", 2024, "hand-kept.example"),
        CampaignSite("S0XX00011", 2024, "hand-kept-senate.example"),
    ]
    sites = campaign_sites(RAW.parent, RAW / "legislators" / "legislators-current.json", hand_kept)
    assert sites == [
        CampaignSite("H6XX01001", 2024, "placeholder-campaign.example"),
        CampaignSite("S0XX00011", 2024, "hand-kept-senate.example"),
    ]


def test_sites_saved_before_are_kept_and_only_new_ones_asked_for_up_to_the_nightly_limit(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("statements.wayback.fetch", lambda url: asked.append(url) or CAPTURES)
    monkeypatch.setattr("statements.wayback.PAUSE", 0)
    folder = tmp_path / "sites"
    folder.mkdir()
    (folder / file_name(SITE)).write_bytes(CAPTURES)
    others = [CampaignSite(f"H0XX0000{n}", 2024, f"site{n}.example") for n in range(1, 4)]
    archive = fetch_captures([SITE, *others], folder, per_night=2)
    assert [urlsplit(url).query.split("&")[0] for url in asked] == ["url=site1.example", "url=site2.example"]
    assert archive is not None and unpacked_count(archive) == 3


def test_the_nightly_command_accepts_the_captures_key(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("fec.fetch_raw.fetch_raw", lambda keys, cycle, raw_dir, last_night=None, keep_others=False: asked.append(keys))
    monkeypatch.setattr("sys.argv", ["fetch_raw", "--raw-dir", str(tmp_path), "2026", "campaign_captures"])
    main()
    assert asked == [["campaign_captures"]]


def test_a_night_stops_asking_once_its_time_is_spent(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("statements.wayback.fetch", lambda url: asked.append(url) or CAPTURES)
    monkeypatch.setattr("statements.wayback.PAUSE", 0)
    sites = [CampaignSite(f"H0XX0000{n}", 2024, f"site{n}.example") for n in range(1, 4)]
    assert fetch_captures(sites, tmp_path / "sites", budget=-1) is None
    assert asked == []
