import pytest
from sharding import assign, parse


def test_heaviest_files_spread_across_shares_and_every_file_lands_once():
    weights = {"a.py": 100, "b.py": 90, "c.py": 20, "d.py": 10}
    shard_of = assign(weights, ["a.py", "b.py", "c.py", "d.py", "new.py"], 2)
    assert shard_of == {"a.py": 0, "b.py": 1, "c.py": 1, "d.py": 0, "new.py": 0}


def test_a_share_is_written_one_based():
    assert parse("1/3") == (0, 3)
    assert parse("3/3") == (2, 3)


@pytest.mark.parametrize("value", ["0/3", "4/3"])
def test_a_share_outside_the_count_is_refused(value):
    with pytest.raises(ValueError):
        parse(value)
