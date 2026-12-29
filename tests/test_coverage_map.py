import xml.etree.ElementTree as ET
from streamlit.testing.v1 import AppTest

import locator
import verify_live
from coverage_map import coverage_svg, county_category


def render(counties, outages):
    svg = coverage_svg(counties, outages)
    assert 'whitlock' not in svg.lower()
    tree = ET.fromstring(svg)
    elements = {e.get('id'): e for e in tree.iter() if e.get('id')}
    assert set(k[7:] for k in elements if k.startswith('county-')) == {c['fips'] for c in counties}
    totals = {k[6:]: int(e.text) for k, e in elements.items() if k.startswith('count-')}
    assert sum(totals.values()) == 159
    return elements, totals


def test_new_county_updates_existing_shape_and_key():
    counties = locator.load_coverage()
    before, counts = render(counties, {'oconee'})
    assert before['county-13135'].get('fill') == '#5BC989'
    assert before['county-13297'].get('fill') == '#82BFFA'
    assert before['county-13219'].get('fill') == '#FFC259'
    missing = next(c for c in counties if c['status'] == 'not_researched')
    key = 'county-' + missing['fips']
    assert before[key].get('fill') == '#FFFFFF'
    missing.update(status='supported_partial', source_ids='new_test_source')
    after, updated = render(counties, {'oconee'})
    assert after[key].get('fill') == '#5BC989'
    assert updated['partial'] == counts['partial'] + 1
    assert updated['none'] == counts['none'] - 1


def test_multiple_sources_require_all_to_be_down():
    county = dict(status='supported_partial', source_ids='alpha, beta')
    assert county_category(county, {'alpha'}) == 'partial'
    assert county_category(county, {'alpha', 'beta'}) == 'unavailable'


def test_oconee_probe_changes_map_and_clear_resets(monkeypatch):
    monkeypatch.setattr(verify_live, 'check', lambda source: {'nearest_feet': 0})
    app = AppTest.from_file(str(locator.DATA.parent/'app.py')).run(timeout=30)
    assert not app.exception and len(app.image) == 1
    initial = app.image[0].value[0]
    assert initial.startswith('data:image/svg+xml;base64,')
    assert 'oconee' in app.session_state['map_outages']
    next(b for b in app.button if b.label == 'Check Oconee status').click().run(timeout=30)
    assert 'oconee' not in app.session_state['map_outages']
    assert app.image[0].value[0] != initial
    assert app.toggle[0].disabled and app.toggle[0].value
    next(b for b in app.button if b.label == 'Clear this session').click().run(timeout=30)
    assert 'oconee' in app.session_state['map_outages']
    assert not app.exception
    assert app.image[0].value[0] == initial
