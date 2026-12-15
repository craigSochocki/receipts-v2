"""Campaign websites from FEC committee records. Fixture data is placeholder."""

import shutil
import urllib.error
from pathlib import Path

import pytest

from fec.fetch_raw import fetch_campaign_websites, main
from statements.fec_websites import (
    CampaignCommittee,
    CampaignWebsite,
    api_key,
    fetch_websites,
    host,
    principal_committees,
    read_saved,
    serving_candidate_ids,
)
from votes.files import unpacked_count

RAW = Path(__file__).parent / "fixtures" / "raw" / "2026"
SAVED = RAW / "campaign_websites" / "committees"
RECORD = (SAVED / "H6XX01001_C90000001.json").read_bytes()


def test_every_fec_id_of_a_serving_member_is_kept():
    serving = serving_candidate_ids(RAW / "legislators" / "legislators-current.json")
    assert {"H6XX01001", "H2XX02002", "S0XX00022"} <= serving


def test_each_serving_member_is_paired_with_the_principal_committee_cn_names():
    committees = principal_committees(RAW / "cn" / "cn.txt", {"H6XX01001", "H0ZZ99999"})
    assert committees == [CampaignCommittee("H6XX01001", "C90000001")]


def test_a_changed_candidate_master_stops_the_read(tmp_path):
    (tmp_path / "cn.txt").write_text("H6XX01001|ONLY THREE|DEM\n")
    with pytest.raises(ValueError, match="expected 15 fields"):
        principal_committees(tmp_path / "cn.txt", {"H6XX01001"})


def test_the_fec_key_comes_first_and_the_congress_gov_key_stands_in(monkeypatch):
    monkeypatch.delenv("FEC_API_KEY", raising=False)
    monkeypatch.setenv("CONGRESS_GOV_API_KEY", "data-gov-key")
    assert api_key() == "data-gov-key"
    monkeypatch.setenv("FEC_API_KEY", "fec-key")
    assert api_key() == "fec-key"


def test_a_website_is_read_trimmed_and_a_blank_one_reads_as_none():
    assert read_saved(RAW.parent) == [
        CampaignWebsite("H6XX01001", "C90000001", "PLACEHOLDER FOR CONGRESS", "https://placeholder-campaign.example"),
        CampaignWebsite("S0XX00011", "C90000002", "PLACEHOLDER FOR SENATE", None),
    ]


def test_only_committees_not_saved_before_are_asked_for_up_to_the_nightly_limit(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("statements.fec_websites.fetch", lambda request: asked.append(request) or RECORD)
    monkeypatch.setattr("statements.fec_websites.PAUSE", 0)
    folder = tmp_path / "committees"
    folder.mkdir()
    (folder / "H0XX00001_C00000001.json").write_bytes(RECORD)
    committees = [CampaignCommittee(f"H0XX0000{n}", f"C0000000{n}") for n in range(1, 5)]
    archive = fetch_websites(committees, folder, "key", per_night=2)
    assert [request.full_url for request in asked] == [
        "https://api.open.fec.gov/v1/committee/C00000002/",
        "https://api.open.fec.gov/v1/committee/C00000003/",
    ]
    assert asked[0].get_header("X-api-key") == "key"
    assert unpacked_count(archive) == 3


def test_a_refused_request_stops_the_asking_and_keeps_what_is_saved(tmp_path, monkeypatch):
    def refused(request):
        raise urllib.error.HTTPError(request.full_url, 429, "Too Many Requests", None, None)

    monkeypatch.setattr("statements.fec_websites.fetch", refused)
    folder = tmp_path / "committees"
    folder.mkdir()
    (folder / "H0XX00001_C00000001.json").write_bytes(RECORD)
    committees = [CampaignCommittee("H0XX00001", "C00000001"), CampaignCommittee("H0XX00002", "C00000002")]
    assert unpacked_count(fetch_websites(committees, folder, "key")) == 1


def test_the_nightly_fetch_reads_the_saved_roster_and_candidate_master(tmp_path, monkeypatch):
    for key in ("legislators", "cn"):
        shutil.copytree(RAW / key, tmp_path / "2026" / key)
    monkeypatch.setenv("FEC_API_KEY", "key")
    monkeypatch.setattr("statements.fec_websites.fetch", lambda request: RECORD)
    monkeypatch.setattr("statements.fec_websites.PAUSE", 0)
    [raw_file] = fetch_campaign_websites(2026, tmp_path)
    assert raw_file.path == "2026/campaign_websites/committees.zip"


def test_the_nightly_fetch_is_left_out_without_a_key(tmp_path, monkeypatch):
    monkeypatch.delenv("FEC_API_KEY", raising=False)
    monkeypatch.delenv("CONGRESS_GOV_API_KEY", raising=False)
    assert fetch_campaign_websites(2026, tmp_path) == []


def test_the_nightly_command_accepts_the_websites_key(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("fec.fetch_raw.fetch_raw", lambda keys, cycle, raw_dir, last_night=None, keep_others=False: asked.append(keys))
    monkeypatch.setattr("sys.argv", ["fetch_raw", "--raw-dir", str(tmp_path), "2026", "campaign_websites"])
    main()
    assert asked == [["campaign_websites"]]


@pytest.mark.parametrize(
    ("website", "name"),
    [
        ("https://www.HakeemJeffries.com/issues/", "hakeemjeffries.com"),
        ("hakeemjeffries.com", "hakeemjeffries.com"),
        ("http://join.placeholder.example", "join.placeholder.example"),
        ("https://www.facebook.com/placeholder", None),
        ("https://secure.actblue.com/donate/placeholder", None),
        ("N/A", None),
        (None, None),
    ],
)
def test_a_website_becomes_its_host_and_a_profile_or_blank_becomes_none(website, name):
    assert host(website) == name
