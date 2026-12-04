"""Compile local source snapshots. Run with .venv/bin/python scripts/compile_maps.py.

Also runs simplify_maps.py (needs Node 20.11+ and `npm ci --prefix scripts/geometry`).
"""

import hashlib
import json
from pathlib import Path

import shapefile
from shapely import coverage_union_all, make_valid
from shapely.geometry import shape, mapping, MultiPolygon, Polygon
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'data/sources'


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')) + '\n')


def feature(identifier, name, geometry, **properties):
    return {'type': 'Feature', 'id': identifier,
            'properties': {'name': name, **properties}, 'geometry': geometry}


def pack(identifier, name, area_type, features, source, geometry_asset='areas.geojson'):
    folder = ROOT / 'maps' / identifier
    manifest = {
        'schemaVersion': 2, 'id': identifier, 'name': name, 'areaType': area_type,
        'coordinateSystem': 'OGC:CRS84', 'geometryAsset': geometry_asset,
        'sourceId': source,
        'areas': [{'id': f['id'], 'name': f['properties']['name']}
                  for f in features if f['properties'].get('quizEligible', True)],
    }
    if identifier == 'us-states':
        manifest['referenceSvgAsset'] = 'map.svg'
        manifest['referenceSvgGeoreferenced'] = False
    write(folder / 'map.json', manifest)
    if geometry_asset == 'areas.geojson':
        write(folder / geometry_asset, {'type': 'FeatureCollection', 'features': features})
    return {'id': identifier, 'name': name, 'manifest': f'{identifier}/map.json',
            'areaCount': len(manifest['areas'])}


def records(filename):
    with shapefile.Reader(str(SOURCES / filename)) as reader:
        yield from reader.iterShapeRecords()


def verify_sources():
    expected = json.loads((ROOT / 'data/source-checksums.json').read_text())
    for filename, checksum in expected.items():
        actual = hashlib.sha256((SOURCES / filename).read_bytes()).hexdigest()
        if actual != checksum:
            raise ValueError(f'Source checksum mismatch: {filename}')


def remove_lakes(features, filename):
    water = unary_union([shape(row.shape.__geo_interface__) for row in records(filename)])
    for f in features:
        geometry = shape(f['geometry'])
        if geometry.intersects(water):
            f['geometry'] = mapping(geometry.difference(water))


def focused_neighborhoods(local, boroughs):
    # Keep each Manhattan area. Outside Manhattan, use explicit practice groups.
    result = [f for f in local if f['properties']['borough'] == 'Manhattan']
    sources = {'nyc-pediacities': {f['id']: f for f in local},
               'nyc-boroughs': {f['id']: f for f in boroughs}}
    for group in json.loads((ROOT / 'data/nyc-learning-groups.json').read_text()):
        members = [sources[group['sourceId']][i] for i in group['sourceAreaIDs']]
        geometry = (members[0]['geometry'] if len(members) == 1 else
                    mapping(unary_union([shape(f['geometry']) for f in members])))
        result.append(feature(group['id'], group['name'], geometry,
                              borough=group['borough'], sourceId=group['sourceId'],
                              sourceAreaIDs=group['sourceAreaIDs'], quizEligible=True))
    # Hand-drawn areas the sources lack, cut out of the one source area they lie in.
    by_id = {f['id']: f for f in result}
    for carve in json.loads((ROOT / 'data/nyc-carve-outs.json').read_text()):
        parent = by_id[carve['sourceAreaIDs'][0]]
        source, outline = shape(parent['geometry']), Polygon(carve['outline'])
        parent['geometry'] = mapping(source.difference(outline))
        result.append(feature(carve['id'], carve['name'], mapping(source.intersection(outline)),
                              borough=carve['borough'], sourceId=carve['sourceId'],
                              sourceAreaIDs=carve['sourceAreaIDs'], outlineSource=carve['outlineSource'],
                              quizEligible=True))
    # Retain neighborhood membership and inland boundaries. Use official borough
    # land to remove old shoreline extensions into rivers and neighboring boroughs.
    shores = {f['properties']['name']: f for f in boroughs}
    for f in result:
        shore = shores[f['properties']['borough']]
        geometry = shape(f['geometry'])
        boundary = shape(shore['geometry'])
        if not geometry.difference(boundary).is_empty:
            clipped = geometry.intersection(boundary)
            if clipped.geom_type == 'GeometryCollection':
                # Touching shorelines can leave zero-area lines beside polygons.
                clipped = unary_union([part for part in clipped.geoms
                                       if part.geom_type in ('Polygon', 'MultiPolygon')])
            if clipped.is_empty or clipped.geom_type not in ('Polygon', 'MultiPolygon'):
                raise ValueError(f"No land remains for practice area: {f['id']}")
            f['geometry'] = mapping(clipped)
        f['properties']['shorelineSourceId'] = 'nyc-boroughs'
        f['properties']['shorelineAreaID'] = shore['id']
    return result


def polygonal(geometry):
    """Polygons only: clipping touching shorelines can leave zero-area lines and points."""
    if geometry.geom_type == 'GeometryCollection':
        geometry = unary_union([g for g in geometry.geoms if g.geom_type in ('Polygon', 'MultiPolygon')])
    if geometry.is_empty or geometry.geom_type not in ('Polygon', 'MultiPolygon'):
        raise ValueError('No land remains after clipping')
    return geometry


def merged(geometries):
    return mapping(polygonal(unary_union(geometries)))


def los_angeles():
    csa = {f['properties']['LABEL']: make_valid(shape(f['geometry']))
           for f in json.loads((SOURCES / 'la-county-csa.geojson').read_text())['features']
           if f['properties']['Feat_Type'] == 'Land'}
    # San Clemente Island (Navy, about 100 km offshore) would double the map's height.
    del csa['Unincorporated - San Clemente Island']
    land = unary_union(list(csa.values()))
    regions = [feature(f"LA-REGION-{p['AREA_NUM']}", p['AREA_NAME'].removesuffix(' Planning Area'),
                       mapping(polygonal(make_valid(shape(row['geometry'])).intersection(land))),
                       quizEligible=True)
               for row in json.loads((SOURCES / 'la-county-drp-planning-areas.geojson').read_text())['features']
               for p in [row['properties']]]
    groups = json.loads((ROOT / 'data/la-learning-areas.json').read_text())
    members = [m for g in groups for m in g['members']]
    if sorted(members) != sorted(csa):
        raise ValueError('LA practice areas must use each CSA land record exactly once')
    areas = [feature(g['id'], g['name'], merged([csa[m] for m in g['members']]), region=g['parent'],
                     sourceId='la-county-csa', sourceAreaIDs=g['members'], quizEligible=True) for g in groups]
    return regions, areas


def bay_area():
    names = ['Alameda', 'Contra Costa', 'Marin', 'Napa', 'San Francisco', 'San Mateo', 'Santa Clara', 'Solano', 'Sonoma']
    counties = {row.record['NAME']: (row.record['GEOID'], shape(row.shape.__geo_interface__))
                for row in records('cb_2025_us_county_500k.zip')
                if row.record['STATEFP'] == '06' and row.record['NAME'] in names}
    places = {row.record['GEOID']: (row.record['NAME'], shape(row.shape.__geo_interface__))
              for row in records('cb_2025_06_place_500k.zip')}
    county_areas = [feature('BAY-COUNTY-' + geoid, name, mapping(geometry), quizEligible=True)
                    for name, (geoid, geometry) in sorted(counties.items())]

    city_areas = []
    for g in json.loads((ROOT / 'data/bay-area-learning-areas.json').read_text()):
        land = counties[g['parent']][1]
        if 'place' in g:
            name, geometry = places[g['place']]
            if name != g['name']:
                raise ValueError(f"Census place {g['place']} is {name}, not {g['name']}")
            geometry = polygonal(geometry.intersection(land))
        else:
            geometry = land
            if g.get('remainder'):
                geometry = land.difference(unary_union([shape(a['geometry']) for a in city_areas
                                                        if a['properties']['county'] == g['county']]))
        city_areas.append(feature(g['id'], g['name'], mapping(geometry), county=g['parent'],
                                  sourceId='census-cb-2025', quizEligible=True))
    # County pockets under 1 km² (mostly unincorporated islands) join the city that borders them most.
    for remainder in [a for a in city_areas if a['id'].endswith('-OTHER')]:
        parts = polygonal(shape(remainder['geometry']))
        keep = []
        for part in getattr(parts, 'geoms', [parts]):
            if part.area * (111.32 ** 2) * 0.79 >= 1:  # km², cos(37.7°) ≈ 0.79
                keep.append(part)
                continue
            neighbours = [a for a in city_areas if a is not remainder
                          and a['properties']['county'] == remainder['properties']['county']]
            best = max(neighbours, key=lambda a: shape(a['geometry']).buffer(1e-6).intersection(part.boundary).length)
            best['geometry'] = merged([shape(best['geometry']), part])
        remainder['geometry'] = merged(keep)

    sf_land = counties['San Francisco'][1]
    neighborhoods = {f['properties']['name']: make_valid(shape(f['geometry']))
                     for f in json.loads((SOURCES / 'sf-find-neighborhoods.geojson').read_text())['features']}
    groups = json.loads((ROOT / 'data/sf-learning-areas.json').read_text())
    if sorted(m for g in groups for m in g['members']) != sorted(neighborhoods):
        raise ValueError('SF practice areas must use each SF Find neighborhood exactly once')
    # Alcatraz is in no neighborhood record: cut it out of the county land.
    outlines = [Polygon(g['outline']) if 'outline' in g else unary_union([neighborhoods[m] for m in g['members']])
                for g in groups]
    # Node the areas and the shoreline together so neighbors share identical edges. Land faces go to
    # the first area covering them; slivers under 5,000 m² between areas go to the longest border.
    parts, gaps = [[] for _ in groups], []
    for face in polygonize(unary_union([o.boundary for o in outlines] + [sf_land.boundary])):
        point = face.representative_point()
        if sf_land.covers(point):
            owner = next((i for i, o in enumerate(outlines) if o.covers(point)), None)
            (gaps if owner is None else parts[owner]).append(face)
    edges = [unary_union(p).boundary for p in parts]
    for face in gaps:
        if face.area * 111320 ** 2 * 0.79 < 5000:
            parts[max(range(len(parts)), key=lambda i: edges[i].intersection(face.boundary).length)].append(face)
    sf_areas = [feature(g['id'], g['name'], mapping(coverage_union_all(p)),
                        sourceId='sf-find-neighborhoods' if g['members'] else 'census-cb-2025',
                        sourceAreaIDs=g['members'], shorelineSourceId='census-cb-2025', quizEligible=True)
                for g, p in zip(groups, parts)]
    return county_areas, city_areas, sf_areas


def main():
    verify_sources()
    catalog = []
    admin = {'USA': [], 'DEU': []}
    # State territories extend into the Great Lakes. Use the source's land-only
    # variant for US geometry, retaining the original IDs, names, and order.
    us_land = {row.record.as_dict()['iso_3166_2']: row.shape.__geo_interface__
               for row in records('ne_10m_admin_1_states_provinces_lakes.zip')
               if row.record.as_dict()['adm0_a3'] == 'USA'}
    for row in records('ne_10m_admin_1_states_provinces.zip'):
        p = row.record.as_dict()
        if p['adm0_a3'] in admin:
            admin[p['adm0_a3']].append(feature(
                p['iso_3166_2'], p['name'],
                us_land[p['iso_3166_2']] if p['adm0_a3'] == 'USA' else row.shape.__geo_interface__,
                nameEnglish=p['name_en'], quizEligible=p['iso_3166_2'] != 'US-DC'))
    assert set(us_land) == {f['id'] for f in admin['USA']}
    for country, identifier, name in [('USA', 'us-states', 'United States'),
                                      ('DEU', 'germany-states', 'Germany')]:
        remove_lakes(admin[country], 'ne_10m_lakes.zip')
        source = 'natural-earth-admin1-land'
        catalog.append(pack(identifier, name, 'state', admin[country], source))

    boroughs = []
    for row in json.loads((SOURCES / 'nyc-boroughs.geojson').read_text())['features']:
        p = row['properties']
        boroughs.append(feature('NYC-BORO-' + p['borocode'], p['boroname'], row['geometry'],
                                boroughCode=p['borocode'], quizEligible=True))
    catalog.append(pack('nyc-boroughs', 'New York City boroughs', 'borough',
                        boroughs, 'nyc-boroughs'))

    nta = json.loads((SOURCES / 'nyc-nta.geojson').read_text())
    neighborhoods = []
    for row in nta['features']:
        p = row['properties']
        neighborhoods.append(feature('NYC-' + p['nta2020'], p['ntaname'], row['geometry'],
                                     borough=p['boroname'], ntaType=p['ntatype'],
                                     quizEligible=p['ntatype'] == '0'))
    catalog.append(pack('nyc-neighborhoods', 'New York City', 'neighborhood',
                        neighborhoods, 'nyc-nta2020'))

    countries = []
    for row in records('ne_50m_admin_0_countries.zip'):
        p = row.record.as_dict()
        countries.append(feature('NE-' + str(p['NE_ID']), p['NAME_EN'] or p['NAME'],
                                 row.shape.__geo_interface__, continent=p['CONTINENT'],
                                 sourceType=p['TYPE'], adminCode=p['ADM0_A3'],
                                 # UN member and observer states, plus Kosovo and Taiwan.
                                 quizEligible=p['ADM0_A3'] == 'PSX' or (
                                     p['ADMIN'] == p['SOVEREIGNT'] and p['TYPE'] != 'Indeterminate'
                                     and p['ADM0_A3'] not in ('SOL', 'CYN'))))
    remove_lakes(countries, 'ne_50m_lakes.zip')
    catalog.append(pack('world-countries', 'World', 'country', countries, 'natural-earth-countries-land'))
    for continent in ['Africa', 'Asia', 'Europe', 'North America', 'South America', 'Oceania']:
        selected = [f for f in countries if f['properties']['continent'] == continent]
        identifier = continent.lower().replace(' ', '-') + '-countries'
        catalog.append(pack(identifier, continent, 'country', selected,
                            'natural-earth-countries-land', '../world-countries/areas.geojson'))


    cities = []
    for row in records('ne_10m_populated_places.zip'):
        p = row.record.as_dict()
        if p['ADM0_A3'] == 'USA':
            cities.append(feature('NE-' + str(p['NE_ID']), p['NAME'], row.shape.__geo_interface__,
                                  stateName=p['ADM1NAME'], sourceId='natural-earth-places',
                                  sourcePopulationMax=p['POP_MAX'],
                                  sourceScaleRank=p['SCALERANK']))
    write(ROOT / 'data/us-cities.geojson', {'type': 'FeatureCollection', 'features': cities})

    # Preserve the original candidate geometry, then build a repaired learning pack.
    groups = {}
    for row in json.loads((SOURCES / 'nyc-pediacities-neighborhoods.geojson').read_text())['features']:
        if row['geometry'] is None:
            continue
        if row['geometry']['type'] != 'Polygon':
            raise ValueError('Expected Polygon in the pinned Pediacities source')
        p = row['properties']
        entry = groups.setdefault(p['@id'], {'properties': p, 'parts': []})
        if entry['properties'] != p:
            raise ValueError(f"Conflicting candidate properties: {p['@id']}")
        entry['parts'].append(row['geometry']['coordinates'])
    candidates = []
    for identifier, entry in groups.items():
        parts = entry['parts']
        geometry = {'type': 'Polygon' if len(parts) == 1 else 'MultiPolygon',
                    'coordinates': parts[0] if len(parts) == 1 else parts}
        candidates.append({'type': 'Feature', 'id': identifier,
                           'properties': entry['properties'], 'geometry': geometry})
    write(ROOT / 'data/candidates/nyc-neighborhoods.geojson',
          {'type': 'FeatureCollection', 'features': candidates})
    local = []
    repairs = []
    for candidate in candidates:
        geometry = shape(candidate['geometry'])
        if not geometry.is_valid:
            fixed = make_valid(geometry)
            if fixed.geom_type == 'GeometryCollection':
                fixed = MultiPolygon([part for part in fixed.geoms if part.geom_type == 'Polygon'])
            if not fixed.is_valid or fixed.geom_type not in ('Polygon', 'MultiPolygon'):
                raise ValueError(f"Invalid repaired neighborhood: {candidate['id']}")
            repairs.append({'id': candidate['id'], 'method': 'shapely.make_valid',
                            'originalAreaDegreesSquared': geometry.area, 'repairedAreaDegreesSquared': fixed.area})
            geometry = fixed
        p = candidate['properties']
        local.append(feature(candidate['id'], p['neighborhood'], mapping(geometry),
                             borough=p['borough'], quizEligible=True))
    focused = focused_neighborhoods(local, boroughs)
    catalog.append(pack('nyc-neighborhoods-focused', 'NYC neighborhoods', 'area', focused, 'nyc-learning-areas'))
    la_regions, la_areas = los_angeles()
    catalog.append(pack('la-regions', 'Los Angeles regions', 'region', la_regions, 'la-county-drp-planning-areas'))
    catalog.append(pack('la-neighborhoods-focused', 'LA neighborhoods', 'area', la_areas, 'la-learning-areas'))
    bay_counties, bay_cities, sf_areas = bay_area()
    catalog.append(pack('bay-area-counties', 'Bay Area counties', 'county', bay_counties, 'census-cb-2025'))
    catalog.append(pack('bay-area-cities', 'Bay Area cities', 'area', bay_cities, 'bay-area-learning-areas'))
    catalog.append(pack('sf-neighborhoods-focused', 'SF neighborhoods', 'area', sf_areas, 'sf-learning-areas'))
    write(ROOT / 'maps/catalog.json', {'schemaVersion': 2, 'maps': catalog})
    write(ROOT / 'data/nyc-neighborhood-repairs.json', repairs)
    print(json.dumps(catalog, indent=2))
    print(f'US city and town points: {len(cities)}')
    print(f'NYC practice areas: {len(focused)}; source neighborhoods: {len(local)}; repaired geometries: {len(repairs)}')
    from simplify_maps import simplify_maps
    simplify_maps()


if __name__ == '__main__':
    main()
