from fec.fetch_plan import ALL, CRAWLS, FEC, sources_for


def test_a_change_that_touches_no_fetch_code_fetches_nothing():
    assert sources_for(["site/src/pages/index.astro", "rules/models/promises/promises.sql"]) == []


def test_a_source_s_own_code_fetches_only_that_source():
    assert sources_for(["pipeline/lobbying/lda.py"]) == ["lda_filings"]
    assert sources_for(["pipeline/fec/files.py"]) == FEC
    assert sources_for(["pipeline/statements/wayback.py"]) == ["campaign_pages", "campaign_captures"]
    assert sources_for(["pipeline/ideology/voteview.py"]) == ["voteview"]


def test_the_bill_texts_own_code_fetches_only_the_bill_texts():
    assert sources_for(["pipeline/bills/govinfo_texts.py"]) == ["govinfo_bill_texts"]
    assert sources_for(["pipeline/bills/billtext.py"]) == ["govinfo_bill_texts"]
    # Bill keys name the bills both GovInfo sources read.
    assert sources_for(["pipeline/bills/keys.py"]) == ["govinfo_bills", "govinfo_bill_texts"]


def test_shared_fetch_code_fetches_everything_but_the_site_crawls():
    keys = sources_for([".github/workflows/pipeline-nightly.yml"])
    assert keys == [key for key in ALL if key not in CRAWLS]


def test_sources_come_back_in_fetch_order_so_the_crawls_follow_the_websites():
    changed = ["pipeline/statements/live_pages.py", "pipeline/statements/fec_websites.py"]
    assert sources_for(changed) == ["campaign_websites", "campaign_pages"]


def test_every_fec_file_the_plan_names_is_one_the_fetch_knows():
    from fec.fetch_raw import DIRECT_FILES, FILES

    assert set(FEC) <= {*FILES, *DIRECT_FILES}


def test_fetch_raw_accepts_every_planned_key(monkeypatch, tmp_path):
    """The nightly passes fetch_plan's keys to fetch_raw's command line, so each must be a choice."""
    import sys

    from fec import fetch_plan, fetch_raw

    called = {}
    monkeypatch.setattr(fetch_raw, "fetch_raw", lambda keys, *args: called.setdefault("keys", keys))
    monkeypatch.setattr(sys, "argv", ["fetch_raw", "2026", *fetch_plan.ALL, "--raw-dir", str(tmp_path)])
    fetch_raw.main()
    assert called["keys"] == fetch_plan.ALL
