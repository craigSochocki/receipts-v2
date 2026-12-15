"""Statements from saved campaign pages, staged. Fixture data is placeholder."""

from dbt_runner import query


def test_each_statement_is_a_row_with_its_page(built):
    rows = query(built, "select candidate_id, page_url, block_number, exact_text from stg_live__campaign_statements order by block_number")
    assert rows == [
        ("H6XX01001", "https://www.placeholder-campaign.example/", 1, "I will vote for the Placeholder Act, H.R. 0000, on the first day."),
        ("H6XX01001", "https://www.placeholder-campaign.example/", 2, "Lower placeholder costs for every family in the district."),
        ("H6XX01001", "https://www.placeholder-campaign.example/", 3, "I will always protect placeholder benefits for every senior."),
    ]
