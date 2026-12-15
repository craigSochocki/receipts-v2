"""Our own copies of campaign home and issues pages. Fixture data is placeholder."""

import hashlib
import json
import zipfile
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest

from statements import live_pages
from statements.live_pages import (
    MemberName,
    issue_links,
    member_names,
    names_member,
    read_saved,
    same_site,
    save_site,
    save_sites,
)
from statements.wayback import CampaignSite

RAW = Path(__file__).parent / "fixtures" / "raw"
SITE = CampaignSite("H6XX01001", 2026, "placeholder-campaign.example")
HOME = b"""<html><body>
<a href="/issues">Issues</a>
<a href="https://www.placeholder-campaign.example/priorities#top">Priorities</a>
<a href="/donate">Donate</a>
<a href="/privacy-policy">Privacy policy</a>
<a href="/our plan">Our plan</a>
<a href="https://secure.actblue.com/issues">Off-site issues</a>
<a href="mailto:issues@placeholder-campaign.example">Mail</a>
</body></html>"""
ISSUES = b'<html><body><a href="/issues/health-care">Health care</a><a href="/issues">Issues</a></body></html>'


@pytest.fixture
def site_pages(monkeypatch):
    pages = {
        "https://placeholder-campaign.example/": HOME,
        "https://placeholder-campaign.example/issues": ISSUES,
        "https://www.placeholder-campaign.example/priorities": b"<html>Priorities</html>",
        "https://placeholder-campaign.example/issues/health-care": b"<html>Health care</html>",
    }
    asked = []

    def get(url):
        asked.append(url)
        return (url, pages[url]) if url in pages else None

    monkeypatch.setattr(live_pages, "get", get)
    monkeypatch.setattr(live_pages, "robots", lambda site: _allow_all())
    monkeypatch.setattr(live_pages, "PAUSE", 0)
    return asked


def _allow_all():
    parser = live_pages.urllib.robotparser.RobotFileParser()
    parser.parse([])
    return parser


def test_issue_links_keep_the_sites_own_issue_pages_in_order_once_each():
    assert issue_links(HOME, "https://placeholder-campaign.example/", SITE.site) == [
        "https://placeholder-campaign.example/issues",
        "https://www.placeholder-campaign.example/priorities",
        "https://placeholder-campaign.example/our%20plan",
    ]


def test_a_page_with_a_bad_address_is_left_out(monkeypatch):
    def refuse(request, timeout):
        raise live_pages.http.client.InvalidURL("URL can't contain control characters")

    monkeypatch.setattr(live_pages.urllib.request, "urlopen", refuse)
    assert live_pages.get("https://placeholder-campaign.example/a b") is None


@pytest.mark.parametrize(
    ("url", "same"),
    [
        ("https://placeholder-campaign.example/a", True),
        ("https://www.placeholder-campaign.example/a", True),
        ("https://votes.placeholder-campaign.example/a", True),
        ("https://notplaceholder-campaign.example/a", False),
        ("https://secure.actblue.com/a", False),
    ],
)
def test_same_site(url, same):
    assert same_site(url, SITE.site) is same


def test_a_site_saves_its_home_and_issues_pages_two_links_deep(site_pages, tmp_path):
    pages = save_site(SITE, tmp_path)
    assert [page.asked_url for page in pages] == [
        "https://placeholder-campaign.example/",
        "https://placeholder-campaign.example/issues",
        "https://www.placeholder-campaign.example/priorities",
        "https://placeholder-campaign.example/issues/health-care",
    ]
    home = pages[0]
    assert (tmp_path / home.file).read_bytes() == HOME
    assert home.sha256 == hashlib.sha256(HOME).hexdigest()
    assert json.loads((tmp_path / f"{SITE.candidate_id}_{SITE.site}.json").read_text())[0]["file"] == home.file


def test_pages_robots_txt_asks_to_skip_are_skipped_and_say_why(site_pages, tmp_path, monkeypatch, caplog):
    parser = live_pages.urllib.robotparser.RobotFileParser()
    parser.parse(["User-agent: *", "Disallow: /issues"])
    monkeypatch.setattr(live_pages, "robots", lambda site: parser)
    pages = save_site(SITE, tmp_path)
    assert [page.asked_url for page in pages] == [
        "https://placeholder-campaign.example/",
        "https://www.placeholder-campaign.example/priorities",
    ]
    assert "https://placeholder-campaign.example/issues: not saved (robots.txt asks crawlers to skip it)" in caplog.text


def test_a_site_whose_home_page_cant_be_read_writes_nothing(monkeypatch, tmp_path):
    monkeypatch.setattr(live_pages, "get", lambda url: None)
    monkeypatch.setattr(live_pages, "robots", lambda site: _allow_all())
    monkeypatch.setattr(live_pages, "PAUSE", 0)
    assert save_site(SITE, tmp_path) == []
    assert list(tmp_path.iterdir()) == []


def test_a_home_page_that_redirects_off_the_site_is_not_saved_and_says_where(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(live_pages, "get", lambda url: ("https://secure.winred.com/give", b"<html></html>"))
    monkeypatch.setattr(live_pages, "robots", lambda site: _allow_all())
    monkeypatch.setattr(live_pages, "PAUSE", 0)
    assert save_site(SITE, tmp_path) == []
    assert "not saved (sent on to another site, https://secure.winred.com/give)" in caplog.text


def test_a_page_that_isnt_html_is_left_out_and_says_what_it_is(monkeypatch, caplog):
    pdf = SimpleNamespace(headers={"Content-Type": "application/pdf"})
    monkeypatch.setattr(live_pages.urllib.request, "urlopen", lambda request, timeout: nullcontext(pdf))
    assert live_pages.get("https://placeholder-campaign.example/") is None
    assert "not saved (not an HTML page: application/pdf)" in caplog.text


def test_only_sites_not_saved_before_are_asked_for_and_all_are_packed(site_pages, tmp_path):
    folder = tmp_path / "sites"
    other = CampaignSite("S0XX00011", 2024, "placeholder-senate.example")
    save_site(SITE, folder)
    site_pages.clear()
    archive = save_sites([SITE, other], folder)
    assert all("placeholder-senate.example" in url for url in site_pages)
    assert not any("placeholder-campaign.example" in url for url in site_pages)
    with zipfile.ZipFile(archive) as packed:
        assert f"{SITE.candidate_id}_{SITE.site}.json" in packed.namelist()


def test_a_spent_budget_starts_no_sites(site_pages, tmp_path):
    assert save_sites([SITE], tmp_path / "sites", budget=-1) is None
    assert site_pages == []


def test_saved_pages_read_back_with_their_candidate_and_site():
    [(candidate_id, site, page)] = read_saved(RAW)
    assert (candidate_id, site) == ("H6XX01001", "placeholder-campaign.example")
    assert page.served_url == "https://www.placeholder-campaign.example/"


KEATING = MemberName("william", "keating", "bill")


@pytest.mark.parametrize(
    ("host", "names"),
    [
        ("keatingforcongress.com", True),
        ("www.keatingforcongress.com", True),
        ("billforcongress.com", True),
        ("teambill.com", True),
        ("gobill.com", True),
        ("keating.house.gov", False),
        ("secure.winred.com", False),
        ("togeluno.asia", False),
        ("billboardsforsale.com", False),
        ("williamforcongress.com", True),
    ],
)
def test_a_moved_site_is_the_members_when_its_address_names_them(host, names):
    assert names_member(host, KEATING) is names


def test_no_known_name_follows_no_move():
    assert names_member("keatingforcongress.com", None) is False


def test_names_are_read_from_the_roster_as_address_letters(tmp_path):
    roster = tmp_path / "legislators-current.json"
    roster.write_text(json.dumps([
        {"id": {"fec": ["H4FL20023", "H0FL20999"]}, "name": {"first": "Debbie", "last": "Wasserman Schultz"}},
        {"id": {"fec": ["H2IL04999"]}, "name": {"first": "Jesús", "last": "García", "nickname": "Chuy"}},
        {"id": {}, "name": {"first": "No", "last": "Filings"}},
    ]))
    names = member_names(roster)
    assert names["H0FL20999"] == MemberName("debbie", "wassermanschultz")
    assert names["H2IL04999"] == MemberName("jesus", "garcia", "chuy")
    assert names_member("debbiewassermanschultz.com", names["H4FL20023"])


def _serve(monkeypatch, pages):
    asked = []

    def get(url):
        asked.append(url)
        answer = pages.get(url)
        return answer if answer is None or isinstance(answer, tuple) else (url, answer)

    monkeypatch.setattr(live_pages, "get", get)
    monkeypatch.setattr(live_pages, "robots", lambda site: _allow_all())
    monkeypatch.setattr(live_pages, "PAUSE", 0)
    return asked


def test_a_home_page_moved_to_an_address_naming_the_member_is_saved_with_its_issues(monkeypatch, tmp_path):
    moved = b'<html><a href="/issues">Issues</a></html>'
    _serve(monkeypatch, {
        "https://placeholder-campaign.example/": ("https://keatingforcongress.example/", moved),
        "https://keatingforcongress.example/issues": b"<html>Issues</html>",
    })
    pages = save_site(SITE, tmp_path, KEATING)
    assert [page.served_url for page in pages] == [
        "https://keatingforcongress.example/",
        "https://keatingforcongress.example/issues",
    ]


def test_a_home_page_moved_to_an_address_not_naming_the_member_is_not_followed(monkeypatch, tmp_path, caplog):
    asked = _serve(monkeypatch, {"https://placeholder-campaign.example/": ("https://slots4d.example/", b"<html></html>")})
    assert save_site(SITE, tmp_path, KEATING) == []
    assert "sent on to another site, https://slots4d.example/" in caplog.text
    assert "https://web.archive.org/web/20261103id_/https://placeholder-campaign.example/" in asked


def test_a_bare_address_that_doesnt_answer_is_tried_with_www(monkeypatch, tmp_path):
    asked = _serve(monkeypatch, {"https://www.placeholder-campaign.example/": b"<html>Home</html>"})
    pages = save_site(SITE, tmp_path)
    assert asked == ["https://placeholder-campaign.example/", "https://www.placeholder-campaign.example/"]
    assert [page.served_url for page in pages] == ["https://www.placeholder-campaign.example/"]


def test_a_site_that_doesnt_answer_is_saved_from_the_archive_copy_nearest_election_day(monkeypatch, tmp_path):
    copy = "https://web.archive.org/web/20261101093000id_/https://placeholder-campaign.example/"
    issues_copy = "https://web.archive.org/web/20261030120000id_/https://placeholder-campaign.example/issues"
    _serve(monkeypatch, {
        "https://web.archive.org/web/20261103id_/https://placeholder-campaign.example/": (copy, HOME),
        "https://web.archive.org/web/20261103id_/https://placeholder-campaign.example/issues": (issues_copy, ISSUES),
    })
    pages = save_site(SITE, tmp_path)
    assert [page.served_url for page in pages[:2]] == [
        "https://web.archive.org/web/20261101093000/https://placeholder-campaign.example/",
        "https://web.archive.org/web/20261030120000/https://placeholder-campaign.example/issues",
    ]
    assert pages[0].asked_url == "https://placeholder-campaign.example/"
