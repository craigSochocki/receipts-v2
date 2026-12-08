"""Which Congress sits on a day, and the calendar years its two sessions run in.

A Congress starts on January 3 of an odd year (the 115th on January 3, 2017) and runs two years.
Its first session is the odd year and its second the even year, so House roll numbers, which the
Clerk counts from 1 each calendar year, and Senate vote numbers, counted from 1 each session, line up.
"""

from datetime import date

# The votes plan starts at the 115th Congress, 2017-2018.
FIRST = 115


def current(day: date) -> int:
    """The Congress sitting on the day; January 1 and 2 of an odd year still belong to the one before."""
    year = day.year - 1 if day.year % 2 == 1 and (day.month, day.day) < (1, 3) else day.year
    return (year - 1789) // 2 + 1


def years(congress: int) -> tuple[int, int]:
    """The calendar years of the first and second session."""
    first = 1787 + 2 * congress
    return first, first + 1


def sessions_begun(congress: int, day: date) -> list[tuple[int, int]]:
    """Each (session, year) of the Congress whose year has come by the day."""
    return [(session, year) for session, year in enumerate(years(congress), start=1) if year <= day.year]


def ending_in(cycle: int) -> int:
    """The Congress whose second session runs in an FEC cycle's even year: 119 for 2026."""
    return (cycle - 1788) // 2


def closed(cycle: int) -> range:
    """Each Congress from the first the votes plan keeps up to the one before the cycle's."""
    return range(FIRST, ending_in(cycle))
