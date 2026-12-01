"""Exercise blocking frontier reads with a controlled domain cooldown."""

import threading
from datetime import datetime, timedelta

import pytest

import courlan.urlstore as module
from courlan import UrlStore


@pytest.mark.parametrize("compressed", [False, True])
def test_blocking_read_waits_for_the_domain_cooldown(monkeypatch, compressed):
    class Clock(datetime):
        current = datetime(2026, 1, 1)

        @classmethod
        def now(cls, tz=None):
            return cls.current

    waits = []

    def advance(seconds):
        waits.append(seconds)
        Clock.current += timedelta(seconds=seconds)

    monkeypatch.setattr(module, "datetime", Clock)
    monkeypatch.setattr(module, "sleep", advance, raising=False)
    store = UrlStore(compressed=compressed)
    store.add_urls(["https://example.org/first", "https://example.org/second"])
    assert store.get_download_urls(time_limit=1) == ["https://example.org/first"]
    assert store.get_download_urls(time_limit=1) == []
    assert not store.done

    assert store.get_download_urls_blocking(time_limit=1, sleep_time=0.5) == [
        "https://example.org/second"
    ]
    assert waits and set(waits) == {0.5}
    assert store.done
    assert store.get_download_urls_blocking() == []


def test_empty_store_returns_without_sleeping(monkeypatch):
    def unexpected_sleep(_):
        pytest.fail("An exhausted frontier must not wait")

    monkeypatch.setattr(module, "sleep", unexpected_sleep, raising=False)
    store = UrlStore()
    assert store.get_download_urls_blocking() == []
    assert store.done


def test_wait_does_not_hold_the_store_lock(monkeypatch):
    store = UrlStore()
    store.add_urls(["https://example.org/first", "https://example.org/second"])
    store.get_download_urls(time_limit=60)

    def add_during_wait(_):
        worker = threading.Thread(
            target=store.add_urls, args=(["https://other.org/new"],), daemon=True
        )
        worker.start()
        worker.join(timeout=2)
        assert not worker.is_alive(), (
            "A producer must be able to add URLs during a wait"
        )

    monkeypatch.setattr(module, "sleep", add_during_wait, raising=False)
    assert store.get_download_urls_blocking(time_limit=60) == ["https://other.org/new"]
    assert not store.done


@pytest.mark.parametrize("parameter", ["max_urls", "sleep_time"])
@pytest.mark.parametrize("value", [0, -1])
def test_blocking_read_rejects_nonpositive_polling_parameters(parameter, value):
    with pytest.raises(ValueError, match="must be positive"):
        UrlStore().get_download_urls_blocking(**{parameter: value})
