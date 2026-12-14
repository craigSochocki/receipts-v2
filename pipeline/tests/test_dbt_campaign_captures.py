"""Campaign site captures staged from the Internet Archive's capture index. Fixture data is placeholder."""

from dbt_runner import query


def test_each_saved_page_version_is_a_row_with_its_campaign(built):
    rows = query(
        built,
        "select candidate_id, campaign_year, site, page_url, length, archive_url "
        "from stg_wayback__campaign_captures order by captured_at",
    )
    assert rows == [
        (
            "H0XX00000", 2024, "placeholder-campaign.example", "https://placeholder-campaign.example/", 5120,
            "https://web.archive.org/web/20240312150405/https://placeholder-campaign.example/",
        ),
        (
            "H0XX00000", 2024, "placeholder-campaign.example", "https://www.placeholder-campaign.example/issues/", None,
            "https://web.archive.org/web/20240920081500/https://www.placeholder-campaign.example/issues/",
        ),
    ]
