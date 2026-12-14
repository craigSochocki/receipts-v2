"""Campaign pages saved from live sites, staged. Fixture data is placeholder."""

from dbt_runner import query


def test_each_saved_page_is_a_row(built):
    rows = query(built, "select candidate_id, site, asked_url, served_url, file from stg_live__campaign_pages")
    assert rows == [
        (
            "H6XX01001",
            "placeholder-campaign.example",
            "https://placeholder-campaign.example/",
            "https://www.placeholder-campaign.example/",
            "H6XX01001_placeholder-campaign.example.000.html",
        )
    ]
