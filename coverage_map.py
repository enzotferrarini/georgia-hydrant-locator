"""Georgia county map. Only geometry and label positions are static."""
from collections import Counter
from functools import lru_cache
from html import escape
import json
from pathlib import Path

# Map key order, fill, and label color.
STYLES = {
    'partial': ('Partial coverage', '#5BC989', '#063F2C'),
    'historical': ('Historical map', '#82BFFA', '#0A385C'),
    'unavailable': ('Unavailable', '#FFC259', '#5A3600'),
    'none': ('No map in app', '#FFFFFF', '#354F5F'),
}


@lru_cache(maxsize=1)
def _shapes():
    path = Path(__file__).parent / 'data' / 'georgia_county_shapes.json'
    return json.loads(path.read_text(encoding='utf-8'))


def county_category(row, unavailable):
    category = {'supported_partial': 'partial',
                'supported_historical': 'historical'}.get(row['status'], 'none')
    ids = {s.strip() for s in row['source_ids'].split(',') if s.strip()}
    if category != 'none' and ids and ids <= unavailable:
        return 'unavailable'
    return category


def coverage_svg(counties, unavailable):
    """Join the current register by FIPS. Never cache a user's availability checks."""
    shapes = _shapes()
    if len(counties) != len(shapes) or set(shapes) != {r['fips'] for r in counties}:
        raise ValueError('County boundaries and register do not match.')
    counts = Counter()
    regions, labels = [], []
    for county in counties:
        code = county['fips']
        name = escape(county['county'].removesuffix(' County'))
        category = county_category(county, unavailable)
        counts[category] += 1
        kind, fill, ink = STYLES[category]
        shape = shapes[code]
        x, y, size = shape['label']
        angle = f' transform="rotate(-83 {x} {y})"' if code == '13209' else ''
        weight = 600 if category == 'none' else 700
        regions.append(
            f'<path id="county-{code}" fill="{fill}" d="{shape["path"]}">'
            f'<title>{name} County — {kind}</title></path>')
        labels.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{ink}" '
            f'font-weight="{weight}"{angle}>{name}</text>')

    legend = []
    for index, (category, (kind, fill, _)) in enumerate(STYLES.items()):
        y = 232 + index * 93
        legend.append(
            f'<rect x="1740" y="{y-26}" width="52" height="52" rx="8" '
            f'fill="{fill}" stroke="#76919D" stroke-width="2"/>'
            f'<text x="1820" y="{y}">{kind}</text>'
            f'<text id="count-{category}" x="2550" y="{y}" '
            f'font-weight="700" text-anchor="end">{counts[category]}</text>')
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2660 2940" '
        'width="2660" height="2940" role="img" font-family="Segoe UI,Arial,sans-serif">'
        '<title>Georgia hydrant data by county</title>'
        '<rect width="2660" height="2940" rx="24" fill="#F1F6F8"/>'
        '<g stroke="#617E8A" stroke-width="2.6" stroke-linejoin="round" fill-rule="evenodd">'
        + ''.join(regions) + '</g>'
        '<g text-anchor="middle" dominant-baseline="central">' + ''.join(labels) + '</g>'
        '<g fill="#112F45" font-size="48" font-weight="600" dominant-baseline="central">'
        '<text x="1740" y="130" font-size="40" font-weight="700" fill="#486273">MAP KEY</text>'
        + ''.join(legend) + '</g></svg>')
