"""Which page addresses on a campaign site are about where the candidate stands."""

# Words in an address that mark a page about where the candidate stands.
ISSUE_WORDS = (
    "issue", "priorit", "platform", "agenda", "position", "plan", "policy", "policies",
    "where-i-stand", "stand", "values", "vision", "accomplishment", "record", "fighting-for",
)
# Every site has a privacy policy; it says nothing about where the candidate stands.
SKIPPED_WORDS = ("privacy", "terms")
