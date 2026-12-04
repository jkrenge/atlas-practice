# Geographic data sources

The original geographic snapshots were downloaded on **2026-09-13**. The lake-clipped US snapshot, both physical lake datasets, new facts, and assets were retrieved on **2026-09-14**. Original bytes are retained under `data/sources/`; SHA-256 hashes are in `data/source-checksums.json`. Compilation verifies those hashes before writing output. The MIT license in [LICENSE](../LICENSE) covers code only; each source keeps its own terms, summarized in [NOTICE.md](../NOTICE.md).

## Natural Earth

Natural Earth makes its map data public domain. See the [official terms](https://www.naturalearthdata.com/about/terms-of-use/). Credit: Made with Natural Earth. The archive `VERSION.txt` files confirm the versions below, and their `.prj` files declare WGS 84 geographic coordinates. `pyshp` reads source geometry without reprojection, simplification, or vertex rounding. Derived state and country geometry removes mapped lakes with Shapely, as specified below.

| Source ID | Snapshot and direct download | Version | Output and selection |
| --- | --- | --- | --- |
| `natural-earth-admin1` | [ne_10m_admin_1_states_provinces.zip](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_1_states_provinces.zip) | 5.1.1, 1:10 million | Base geometry for 16 German states, selected by `adm0_a3` DEU. Retain USA names, IDs, and order; US geometry now comes from the lake-clipped variant below. |
| `natural-earth-admin1-lakes` | [ne_10m_admin_1_states_provinces_lakes.zip](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_1_states_provinces_lakes.zip) | 5.1.1, 1:10 million | Keep `adm0_a3` USA. 51 lake-clipped state features, with US-DC excluded from questions. The official variant excludes large lakes, preserving the Illinois shore of Lake Michigan and both Michigan peninsulas. The physical lake mask below also removes smaller mapped lakes. |
| `natural-earth-countries` | [ne_50m_admin_0_countries.zip](https://naturalearth.s3.amazonaws.com/50m_cultural/ne_50m_admin_0_countries.zip) | 5.1.1, 1:50 million | Keep all 242 features. Question areas are the 193 UN member states, the two UN observer states, Kosovo and Taiwan: records whose `ADMIN` equals `SOVEREIGNT` and whose `TYPE` is not `Indeterminate`, without Somaliland (`SOL`) and Northern Cyprus (`CYN`), plus Palestine (`PSX`). 197 records. |
| `natural-earth-lakes-10m` | [ne_10m_lakes.zip](https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_lakes.zip) | 5.0.0, 1:10 million | Basic physical lakes and reservoirs. Subtract their union from US and German state geometry. |
| `natural-earth-lakes-50m` | [ne_50m_lakes.zip](https://naturalearth.s3.amazonaws.com/50m_physical/ne_50m_lakes.zip) | 5.0.0, 1:50 million | Subtract their union from the world country geometry shared by all six continent packs. |
| `natural-earth-places` | [ne_10m_populated_places.zip](https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_populated_places.zip) | 5.1.2, 1:10 million | Keep `ADM0_A3` USA: 769 city and town Points. Preserve `POP_MAX` and `SCALERANK` as source metadata. For the world challenge, keep Points in the 197 question countries with `SCALERANK` ≤ 1, `POP_MAX` ≥ 5,000,000, or `ADM0CAP` = 1 and `POP_MAX` ≥ 1,000,000: 148 cities, named `NAME_EN`, `ADM0NAME`. |

Official documentation: [states and provinces](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/), [countries](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/), and [populated places](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-populated-places/).

The derived manifest IDs are `natural-earth-admin1-land` and `natural-earth-countries-land`. US geometry uses Admin 1 Lakes minus 10m physical lakes; German geometry uses standard Admin 1 minus 10m physical lakes; countries use standard Admin 0 minus 50m physical lakes. IDs, names, eligibility, and order are retained. Each generated feature is checked against its pinned boundary minus the matching lake mask.

The Admin 1 Lakes variant only removes the largest lakes. It does not remove the German lakes checked in this review. Physical lakes at the matching scale remove Lake Constance, Müritz, and Schweriner See, plus mapped US lakes such as Great Salt Lake and Okeechobee. The 50m physical layer also removes interior lakes such as Baikal. These are generalized cartographic datasets, not complete inventories of water bodies or survey-grade shorelines. See the official [10m lakes](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-lakes/) and [50m lakes](https://www.naturalearthdata.com/downloads/50m-physical-vectors/50m-lakes-reservoirs/) documentation.

German display names come from `name`; `name_en` remains available as `nameEnglish`. Country names use `NAME_EN` with `NAME` as fallback. Country and city IDs use `NE_ID` with the `NE-` prefix.

The country list is a practice list, not a statement on sovereignty; boundaries and continent assignments are source classifications. Natural Earth generally uses de facto boundaries. The six continent manifests filter `CONTINENT` and share the full world geometry, including overseas parts. Transcontinental countries can be assigned to one continent. Seychelles, Mauritius, and Maldives use the source label `Seven seas (open ocean)` and appear only in World. Antarctica is background. The continent packs are not exposed in the app.

Populated places are selected for cartographic and regional significance. Population values are estimates and are not a current city-proper ranking. Use Point geometry as the canonical city position. Los Angeles is approximately `[-118.231986, 34.049219]`; source `LATITUDE` and `LONGITUDE` attribute values differ and are not imported.

## NYC Department of City Planning

The [NYC Open Data terms](https://opendata.cityofnewyork.us/overview/#termsofuse) refer to [NYC.gov terms](https://www.nyc.gov/main/terms-of-use), its privacy policy, and applicable agency terms. The metadata has no separate license ID. Record this as NYC Open Data terms, not CC0 or a verified Creative Commons license. Credit: NYC Department of City Planning (DCP). The City provides the data without accuracy or fitness warranties.

### `nyc-nta2020`

- [Dataset 9nt8-h7nd](https://data.cityofnewyork.us/City-Government/2020-Neighborhood-Tabulation-Areas-NTAs-/9nt8-h7nd).
- [GeoJSON download](https://data.cityofnewyork.us/resource/9nt8-h7nd.geojson?$limit=5000), saved as `nyc-nta.geojson`.
- Live [metadata](https://data.cityofnewyork.us/api/views/9nt8-h7nd.json) reports version **26b**, rows updated **2026-05-28**. Relevant fields are retained in `nyc-source-metadata.json`.
- Preserve all 262 features. Use `NYC-` plus `nta2020` as ID, and `ntaname` as name. The provisional question list uses the 197 residential `ntatype == "0"` records. Non-residential types remain background; the snapshot contains types 5, 6, 7, 8, and 9 for special areas, parks, cemeteries, and airports.

NTAs are statistical areas, not definitive neighborhood boundaries. Some cross borough boundaries; do not dissolve them to make borough polygons. The [DCP metadata PDF](https://s-media.nyc.gov/agencies/dcp/assets/files/pdf/data-tools/bytes/nynta2020_metadata.pdf) is a moving URL and currently reports a newer release, so it does not establish this snapshot's version.

### `nyc-boroughs`

- [Dataset gthc-hcne](https://data.cityofnewyork.us/City-Government/Borough-Boundaries/gthc-hcne/data).
- [GeoJSON download](https://data.cityofnewyork.us/resource/gthc-hcne.geojson?$limit=5000), saved as `nyc-boroughs.geojson`.
- Live [metadata](https://data.cityofnewyork.us/api/views/gthc-hcne.json) reports version **26b**; relevant fields are retained in `nyc-borough-source-metadata.json`.
- Five shoreline borough MultiPolygons, with water areas excluded. Keep all five as questions. Use `NYC-BORO-` plus `borocode` as ID, and `boroname` as name. No NTA dissolve is used.

Live metadata was checked again on 2026-09-14. Both sources still report 26b with the same row-update timestamps as the saved metadata.

Both NYC geometry sources use longitude and latitude. Preserve their coordinates and polygon parts without reprojection.

## Pediacities / Ontodia neighborhoods

The app uses this source in the `nyc-neighborhoods-focused` pack. The unmodified normalized mirror remains under `data/candidates`. Two self-intersections are repaired during compilation with Shapely 2.1.2 `make_valid`, before the learning groups are formed. The repair report records affected IDs and before/after areas.

- [Pinned ix4 mirror download](https://gist.githubusercontent.com/ix4/ff7603f48283cf06fc4fb3dfb6a0635c/raw/5cdd9db840eb9235d116c5f632599dca1b925d11/nyc.geojson), saved as `nyc-pediacities-neighborhoods.geojson`.
- [Mirror page](https://gist.github.com/ix4/ff7603f48283cf06fc4fb3dfb6a0635c), revision `5cdd9db840eb9235d116c5f632599dca1b925d11`. The boundary vintage is unknown; mirror activity is not a boundary update date.
- The [datHere catalog API](https://data.dathere.com/api/3/action/package_show?id=nyc-neighborhoods), saved as `nyc-catalog.json`, credits Ontodia and declares **Open Data Commons Attribution License (ODC-By)**. The catalog resource download and datastore endpoint returned HTTP 403, so its exact equivalence to the pinned mirror was not confirmed. This is a known source limitation, not a claim that matching licensed bytes were verified. Attribution and this limit are also visible in the app.

The raw snapshot has 310 records. Compilation skips seven null geometries and groups polygon parts by the existing `properties.@id`, yielding 266 named areas. IDs are the original source URIs. The original normalized copy changes no vertices. The compiler uses `make_valid` on Country Club and Marine Park only. Country Club is then replaced by the official Bronx boundary; Marine Park is merged into South & East Brooklyn. Boundaries are approximate and historical; named parks and islands are included. Credit: Neighborhood boundaries from Pediacities / Ontodia; normalized from the ix4 GeoJSON mirror.

## `nyc-learning-areas`: focused NYC practice map

`nyc-neighborhoods-focused` has 53 questions. All 37 Manhattan source areas retain their source IDs, names, and inland divisions, except that Seaport is cut out of the Financial District (below). Shorelines are clipped as described below. Outside Manhattan, [nyc-learning-groups.json](nyc-learning-groups.json) defines fifteen areas and their source members:

- **Bed-Stuy, DUMBO, Williamsburg, Greenpoint, Park Slope, Prospect Heights, Downtown Brooklyn, Crown Heights, Prospect Park:** separate Brooklyn areas. Bedford-Stuyvesant uses the shorter display name Bed-Stuy; its source ID stays unchanged.
- **West Brooklyn:** Brooklyn Heights, Boerum Hill, Cobble Hill, Carroll Gardens, Red Hook, Columbia St, Vinegar Hill, Fort Greene, Clinton Hill, Navy Yard, Gowanus, South Slope, Sunset Park, Bay Ridge, and Fort Hamilton.
- **South & East Brooklyn:** the remaining 30 Brooklyn source areas.
- **Long Island City:** a separate Queens area.
- **Queens (other areas):** the remaining 61 Queens source areas.
- **The Bronx and Staten Island:** one official NYC DCP borough boundary each, from `nyc-boroughs`. No neighborhood or NTA dissolve is used for either borough.

No bundled source has a Seaport boundary. [nyc-carve-outs.json](nyc-carve-outs.json) holds a hand-drawn outline (ID `NYC-PRACTICE-SEAPORT`, `outlineSource: hand-drawn`): Pearl Street on the west and John Street on the south, placed from the Wikipedia coordinates of the Titanic Memorial (Fulton and Pearl) and the Schermerhorn Row block. The Financial District polygon supplies the Brooklyn Bridge edge and the shore and piers. The compiler gives Seaport the part of the Financial District inside the outline and keeps the rest as the Financial District. The street lines are approximate, within roughly a block.

West Brooklyn, South & East Brooklyn, and Queens (other areas) are learning groups, not official neighborhoods. Shapely `unary_union` merges their repaired source polygons without inventing a new dividing line. Each Brooklyn and Queens source area belongs to exactly one group. Source gaps and overlaps can remain; validation establishes member coverage, not a complete city partition. The combined pack credits both Pediacities/Ontodia and NYC DCP. Each non-Manhattan feature records `sourceId` and `sourceAreaIDs`.

After grouping, intersect each area with its own official DCP borough land polygon. This removes historical shoreline extensions, including at DUMBO and along Newtown Creek, without changing group membership or inland divisions. Keep only Polygon/MultiPolygon components; zero-area shoreline contacts can produce line components that cannot be rendered as areas. Every feature records `shorelineSourceId: nyc-boroughs` and the matching `shorelineAreaID`. The Bronx and Staten Island still match the official borough geometry. This operation trims excess coverage; it does not fill gaps in the historical neighborhood source. It does not make the neighborhood divisions official.

The focused pack replaces the 266-area pack in the catalog and selector. Its new map ID keeps earlier practice scores separate. The original candidate and source snapshots stay available for reproducibility.

## Los Angeles County

Both files were retrieved on 2026-12-03 from LA County's public ArcGIS services as GeoJSON in WGS 84 (`outSR=4326`). They fall under the [LA County eGIS Terms of Use](https://egis-lacounty.hub.arcgis.com/pages/terms-of-use), which cover data in the County's ArcGIS organisation: copying, publishing, distributing, adapting and commercial use are permitted; the data is provided as is; use must not suggest County endorsement; the licence ends on breach. The terms also include an indemnity clause and cap the County's liability at $100. Recommended citation: County of Los Angeles. 2026. *Title* [dataset]. Enterprise GIS Repository. Accessed 2026-12-03.

| Source ID | Snapshot and download | Version | Output and selection |
| --- | --- | --- | --- |
| `la-county-drp-planning-areas` | `la-county-drp-planning-areas.geojson` from [DRP_Planning_Areas](https://services.arcgis.com/RmCCgQtiZLDCtblq/arcgis/rest/services/DRP_Planning_Areas/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=geojson) ([item](https://www.arcgis.com/home/item.html?id=32e8fb2412a741faa5890f21f8240c57)) | Data last edited 2026-03-26 | 11 General Plan Planning Areas, `la-regions`. ID `LA-REGION-` plus `AREA_NUM`; name `AREA_NAME` without " Planning Area". Clipped to the land union of the statistical areas below, which removes piers and marina edges. |
| `la-county-csa` | `la-county-csa.geojson` from [Countywide Statistical Areas](https://public.gis.lacounty.gov/public/rest/services/LACounty_Dynamic/Political_Boundaries/MapServer/23/query?where=1%3D1&outFields=*&outSR=4326&f=geojson) ([item](https://www.arcgis.com/home/item.html?id=637e4ac2619a46db8dfcfd5cd63a21f4)) | February 2026 | 374 records; keep the 355 with `Feat_Type == "Land"` (water, pier and breakwater records are dropped). Names are in `LABEL`. |

## `la-learning-areas`: LA neighborhoods practice map

`la-neighborhoods-focused` has 57 areas, listed with their `LABEL` members and parent region in [la-learning-areas.json](la-learning-areas.json). Every CSA land record is used exactly once, except Unincorporated - San Clemente Island, which is left out of both LA maps: the Navy island lies about 100 km offshore and would double the map's height. Each area is the `unary_union` of its members.

- **Neighborhoods and cities:** City of LA neighborhoods (for example Hollywood, Silver Lake, Venice) and separate cities (Santa Monica, Beverly Hills, Pasadena, Compton) keep the County's boundaries. Display names drop the `Los Angeles - `, `City of ` and `Unincorporated - ` prefixes; "Silverlake" is shown as Silver Lake.
- **Practice areas:** larger groups such as South LA (other areas), Gateway Cities and Antelope Valley combine several records. Groups may mix City of LA and unincorporated records where learners see one place (for example Baldwin Hills & Crenshaw).
- **Contiguity fixes:** East Hollywood, Little Armenia and Thai Town join Hollywood; West Adams, Jefferson Park and Adams-Normandie join USC & Exposition Park; Beverly Crest and Franklin Canyon join Bel Air; Del Rey joins Venice; Signal Hill and the unincorporated Long Beach pocket join Long Beach; La Rambla joins San Pedro; Carson, West Carson and Rancho Dominguez form Carson; Altadena and La Cañada Flintridge with La Crescenta-Montrose are separate areas. Without these moves, those records would form detached parts of other groups.

The `region` property names each area's Planning Area by largest share, as a hint; the County's Planning Areas do not nest the statistical areas exactly. Practice-area boundaries follow the statistical areas, which the County describes as not designed to represent communities perfectly. Note that the Planning Areas put Hollywood in Westside and Compton in Metro.

## Census Bureau cartographic boundaries (Bay Area)

U.S. Census Bureau [2025 cartographic boundary files](https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.2025.html), 1:500,000, NAD83 longitude and latitude, retrieved on 2026-12-03. Public domain (U.S. government work).

| Source ID | Snapshot | Output and selection |
| --- | --- | --- |
| `census-cb-2025` | [cb_2025_us_county_500k.zip](https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_us_county_500k.zip) | The nine ABAG counties (`STATEFP` 06; Alameda, Contra Costa, Marin, Napa, San Francisco, San Mateo, Santa Clara, Solano, Sonoma), `bay-area-counties`. ID `BAY-COUNTY-` plus `GEOID`. The San Francisco polygon also supplies the shoreline of the San Francisco map and Alcatraz. |
| `census-cb-2025` | [cb_2025_06_place_500k.zip](https://www2.census.gov/geo/tiger/GENZ2025/shp/cb_2025_06_place_500k.zip) | California places; the 16 named in [bay-area-learning-areas.json](bay-area-learning-areas.json) by `GEOID`, each clipped to its county. |

The cartographic files are generalised: the coastline and the open bay are clipped, but some inland water is not, and waterfront features such as piers can fall just outside a polygon.

## `bay-area-learning-areas`: Bay Area cities practice map

`bay-area-cities` has 25 areas ([bay-area-learning-areas.json](bay-area-learning-areas.json)): 16 cities and census-designated places (Oakland, Berkeley, Alameda, Fremont, San Jose, Palo Alto, Stanford, Mountain View, Cupertino, Sunnyvale, Santa Clara, Menlo Park, Redwood City, Sausalito, Mill Valley, Tiburon), San Francisco as one area, "(other areas)" for the rest of Alameda, Santa Clara, San Mateo and Marin counties, and Contra Costa, Napa, Sonoma and Solano as whole counties. An "(other areas)" group is its county minus the named places, so it can have detached parts (for example Newark, Piedmont and East Palo Alto). Its parts under 1 km², mostly unincorporated county islands and slivers between the generalised outlines, join the named place they share the longest border with.

## DataSF: SF Find Neighborhoods

`sf-find-neighborhoods.geojson`: [SF Find Neighborhoods](https://data.sfgov.org/d/gfpk-269f) (dataset `gfpk-269f`), City and County of San Francisco, Planning Department; boundaries defined in 2006 by the Mayor's Office of Neighborhood Services and described as approximate. 117 records, name in `name`. Retrieved 2026-12-03. Licence: [Open Data Commons PDDL 1.0](https://opendatacommons.org/licenses/pddl/1-0/) through the [DataSF terms of use](https://sf.gov/reports/april-2017/datasf-terms-use); the portal's "public domain (U.S. Government Works)" label does not apply to a city.

## `sf-learning-areas`: San Francisco practice map

`sf-neighborhoods-focused` has 30 areas ([sf-learning-areas.json](sf-learning-areas.json)). Each of the 117 records is used exactly once. Groups such as Southern San Francisco and Twin Peaks & West of Twin Peaks are learning groups, not official neighborhoods. Alcatraz is in no record: it is the part of the Census San Francisco county land inside a small box around the island. The Farallon Islands are not on this map.

All areas and the Census shoreline are noded together with `polygonize`, so neighbours share identical edges. A land face goes to the first area that covers it; land gaps under 5,000 m² (slivers between records and along the shore) go to the area with the longest shared border; larger uncovered land stays water.

## Decorative US SVG

See [assets/SOURCE.md](../assets/SOURCE.md). This CC0 reference is separate from the geographic datasets. Neither its declared projection name nor its state IDs provides a verified screen-to-geography transform. The native app renders and hit-tests GeoJSON; it does not render this SVG.

## State facts, flags, cities, and landmarks

- **State capitals and US nicknames:** pinned Wikidata EntityData JSON snapshots. IDs are checked against each state's `P300` ISO code. Current non-deprecated `P36` capital claims are used, with preferred rank taking priority and ended claims excluded. Berlin and Hamburg are their own capitals. Coordinates use `P625`. US nicknames use one English `P1449` name. The app does not call all nicknames official mottos. [Wikidata structured data is CC0](https://www.wikidata.org/wiki/Wikidata:Licensing).
- **German names and slogans:** one sourced phrase per state, with a separate kind: nickname, state brand, tourism slogan, or campaign. `data/learning/german-slogans.json` records the precise source URL. Campaigns are learning facts, not claims of legal motto status or a guarantee that every historic campaign remains in use.
- **Flags:** `P41` identifies each Commons file. Commons image metadata, artist attribution, license, description URL, original URL, and thumbnail URL are retained in `data/learning/flag-metadata.json`. Each downloaded PNG is hash-locked. `compile_learning.py` turns the Artist field into a plain-text credit: it removes HTML, hidden duplicates, wiki prefixes such as `Template:` and `User:`, and template fields such as `permission=` with everything after them; "N.a" becomes "Unknown author", and files without an Artist field credit "Wikimedia Commons contributors". The app displays file-specific credits and links; it does not assign a blanket license to all flag artwork. Current Minnesota and Utah designs were visually checked. Flag images are not generated substitutes.
- **US city population:** [Census Vintage 2025 ranking workbook](https://www2.census.gov/programs-surveys/popest/tables/2020-2025/cities/totals/SUB-IP-EST2025-ANNRNK.xlsx), saved as `census-us-cities-2025.xlsx`. Use ranks 1–50 and the 2025-07-01 column. Preserve the geographic-area definition, including consolidated-government balances. This set includes Washington, DC. Population estimates may be revised in later vintages.
- **German city population:** [Destatis city visualization](https://service.destatis.de/DE/barchart_race/BarChartRace500k_Berlin_1955-2024.html) and its [published CSV](https://service.destatis.de/DE/barchart_race/data/staedte1b15de1955b2024.csv), saved as `destatis-cities-2024.csv`. Sort the 2024 column descending and select 10. Date: 2024-12-31; municipal boundaries and 2022-census-based figures. These are not local population-register counts. The current Destatis city-size page also reports 2024-12-31. Reuse requires the source note "Statistisches Bundesamt (Destatis)" under [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0); the app, the website and NOTICE.md give it with links to the dataset and the license text, and say that Atlas selected the ten largest.
- **New York City sights:** `data/learning/nyc-sights.json` lists 56 sights, squares, bridges, parks and islands, each tied to one Wikidata entity. Coordinates use `P625` from two Wikidata `wbgetentities` API snapshots retrieved on 2026-11-25 (`place-queries/nyc-sights-1.json.gz` and `nyc-sights-2.json.gz`). Streets, parks and islands use the source reference point. The list is curated for learning, not a popularity ranking.
- **Los Angeles, San Francisco and Bay Area sights:** `data/learning/la-sights.json` (55), `sf-sights.json` (46) and `bay-area-sights.json` (44), each sight tied to one Wikidata entity through its English Wikipedia title. Coordinates use `P625` from Wikidata `wbgetentities` API snapshots retrieved on 2026-12-03 (`place-queries/la-sights-1.json.gz`, `la-sights-2.json.gz`, `sf-sights-1.json.gz`, `bay-area-sights-1.json.gz`). Both LA maps share the LA list, both Bay Area maps share the Bay Area list, and the San Francisco map has its own. Some sights sit just off the land polygons (piers, bridges, lighthouses); Beat the clock scores by distance, so that does not matter.
- **City and landmark coordinates:** pinned Wikidata API/EntityData snapshots. Curated records identify exact Wikidata entities and expected country/state. Place identity and coordinate/state proximity are validated. Do not infer locations from display pixels. Broad parks use the source reference coordinate, not a claimed entrance. The 50 US and 20 German landmarks are curated for learning and geographic variety, not an objective top-visitor ranking.

`compile_learning.py` rebuilds all facts from these local snapshots and curation files. `learning-checksums.json` locks every input and flag image. Compilation performs no network requests. Per-record source links remain in `content/learning.json`; the app exposes them in Browse facts.
