"""Fetching vote files politely and packing them."""

import io
import urllib.error

import pytest

from votes import files


def answers(*replies):
    """urlopen that gives each reply in turn: bytes, or an HTTP status to fail with."""
    queue = list(replies)

    def urlopen(url, timeout):
        reply = queue.pop(0)
        if isinstance(reply, int):
            raise urllib.error.HTTPError(url, reply, "refused", {}, None)
        return io.BytesIO(reply)

    return urlopen


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    waits = []
    monkeypatch.setattr(files.time, "sleep", waits.append)
    return waits


def test_a_throttled_request_waits_and_tries_again(monkeypatch, no_waiting):
    monkeypatch.setattr(files.urllib.request, "urlopen", answers(403, b"<vote/>"))
    assert files.fetch("https://example.org/vote.xml") == b"<vote/>"
    assert no_waiting == [files.THROTTLE_WAIT]


def test_a_missing_file_is_none_and_a_refusal_that_lasts_fails(monkeypatch):
    monkeypatch.setattr(files.urllib.request, "urlopen", answers(404))
    assert files.fetch("https://example.org/vote.xml") is None
    monkeypatch.setattr(files.urllib.request, "urlopen", answers(403, 403, 403))
    with pytest.raises(urllib.error.HTTPError):
        files.fetch("https://example.org/vote.xml")


def test_files_are_fetched_one_at_a_time_with_a_pause(no_waiting):
    assert files.fetch_each([1, 2], lambda n: n) == [1, 2]
    assert no_waiting == [files.PAUSE, files.PAUSE]
