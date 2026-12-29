import pytest
import locator


def selected(x, y, miles=1):
    area = locator.search_envelope(x, y, miles * 5280)
    return {s['id'] for s in locator.load_sources() if locator.nearby(s, area)}


def test_border_and_far_sources():
    local = selected(-84.8, 33.92)
    assert {'paulding', 'walton_historical'} <= local
    assert not local.intersection({'gwinnett', 'oconee', 'glynn'})
    assert {'gwinnett', 'barrow'} <= selected(-83.83, 33.98)
    assert 'gwinnett' not in selected(-84.45, 33.9)
    assert 'gwinnett' in selected(-84.45, 33.9, 10)
    assert locator.nearby({'id': 'new', 'county_fips': ['13999']}, {})


def test_retry_on_next_search_after_pause(monkeypatch):
    clock = [1000]
    monkeypatch.setattr(locator, '_retry_at', {})
    monkeypatch.setattr(locator.time, 'monotonic', lambda: clock[0])
    calls = []

    def fetch(url, params, **opts):
        calls.append(opts)
        if len(calls) == 1:
            raise locator.ServiceOffline('offline')
        return {'ok': True}

    monkeypatch.setattr(locator, 'get_json', fetch)
    monkeypatch.setattr(locator, 'query_source', lambda *a, fetch: fetch('test'))
    args = ({'id': 'gwinnett'}, -84, 34, 5280)
    with pytest.raises(locator.ServiceOffline):
        locator.live_query(*args)
    clock[0] += 119
    with pytest.raises(locator.LookupError, match='outage'):
        locator.live_query(*args)
    assert calls == [{'timeout': 3, 'attempts': 1}]
    clock[0] += 1
    assert locator.live_query(*args)['ok']
    assert len(calls) == 2
    assert not locator._retry_at

