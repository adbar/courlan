"""Keep zero-delay downloads independent of the system clock resolution."""

from datetime import datetime

import pytest

import courlan.urlstore as module
from courlan import UrlStore


@pytest.mark.parametrize("compressed", [False, True])
@pytest.mark.parametrize("time_limit", [0, 10])
def test_downloads_at_the_same_instant(monkeypatch, compressed, time_limit):
    class FrozenClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 1, 1)

    monkeypatch.setattr(module, "datetime", FrozenClock)
    store = UrlStore(compressed=compressed)
    store.add_urls(["https://example.org/first", "https://example.org/second"])

    assert store.get_download_urls(time_limit=time_limit) == [
        "https://example.org/first"
    ]
    if time_limit == 0:
        assert store.get_download_urls(time_limit=time_limit) == [
            "https://example.org/second"
        ]
        assert store.done
    else:
        assert store.get_download_urls(time_limit=time_limit) == []
        assert not store.done
