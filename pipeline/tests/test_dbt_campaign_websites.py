"""Campaign websites staged from FEC committee records. Fixture data is placeholder."""

from dbt_runner import query


def test_each_committee_is_a_row_with_its_website_or_a_blank(built):
    rows = query(
        built,
        "select candidate_id, committee_id, committee_name, website "
        "from stg_fec__campaign_websites order by candidate_id",
    )
    assert rows == [
        ("H6XX01001", "C90000001", "PLACEHOLDER FOR CONGRESS", "https://placeholder-campaign.example"),
        ("S0XX00011", "C90000002", "PLACEHOLDER FOR SENATE", None),
    ]
