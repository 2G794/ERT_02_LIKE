"""Shared helpers for the six pipeline steps (01-06).

Contents
  1. File locations: every input and output path used by steps 01-06.
  2. Step runner: lets each step run by double-click and stop with a readable message.
  3. Known place names: the 1989 gazetteers and dictionaries, used only to decide whether a
     piece of text is a place name.
  4. Name and place extraction (used by step 03): splits the raw inventor and
     applicant/holder fields into individual names and their stated localities.

Nothing here downloads data or runs OCR. Step 03 reads saved manual review results only.
"""
from __future__ import annotations

import csv
import os
import re
import shutil
import sys
import traceback
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from html.entities import html5
from pathlib import Path


# =============================================================================
# 1. File locations
# =============================================================================

ROOT = Path(__file__).resolve().parents[1]

RAW_DATA = ROOT / "01_raw_data"
GESIS_TABLE = RAW_DATA / "DDR Patente_Regionaldaten GESIS_final.csv"
MANUAL_REVIEW_WORKBOOK = RAW_DATA / "reviewed_inputs" / "OCR_5713.xlsx"

REFERENCE = ROOT / "02_reference_data"
DDR_MUNICIPALITIES_1989 = REFERENCE / "ddr_municipalities_1989.csv"
BRD_MUNICIPALITIES_1989 = REFERENCE / "brd_municipalities_1989.csv"
PLACE_NAME_LEXICON = REFERENCE / "municipality_place_name_lexicon.csv"
COUNTRY_CITY_TABLE = REFERENCE / "country_code_mapping.csv"
HISTORICAL_MODERN_CROSSWALK = REFERENCE / "historical_modern_crosswalk.csv"
HISTORICAL_LOCATION_EVIDENCE = REFERENCE / "historical_ddr_location_evidence.csv"
MODERN_GAZETTEER_2025 = REFERENCE / "GV100_2025-12-31.xlsx"

INTERMEDIATE = ROOT / "04_intermediate_data"
STEP01_DIR = INTERMEDIATE / "01_time_split"
STEP02_DIR = INTERMEDIATE / "02_identifier_audit"
STEP03_DIR = INTERMEDIATE / "03_patent_master"
STEP04_DIR = INTERMEDIATE / "04_historical_geography"
STEP05_DIR = INTERMEDIATE / "05_report_inputs"
FINAL_DIR = ROOT / "05_cleaned_data"

FILTERED_PATENTS = STEP01_DIR / "patents_1950-01-01_to_1990-10-02.csv"
PATENT_MASTER = FINAL_DIR / "all_patent_records.csv"  # all patent records, also used by the R analysis
HISTORICAL_GEOGRAPHY = STEP04_DIR / "DDR_1989_Geography_raw_first.csv"
REPORT_HISTORICAL_INPUT = STEP05_DIR / "DDR_1989_Geography_report_replay.csv"
REPORT_MODERN_INPUT = STEP05_DIR / "DDR_Modern_Germany_Crosswalk_report_replay.csv"

# openpyxl 3.1.5 is shipped with the project, so nothing has to be installed.
VENDOR = ROOT / ".vendor"
if VENDOR.is_dir() and str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))


# =============================================================================
# 2. Step runner
# =============================================================================

class StepError(Exception):
    """A problem the user can fix, reported without a Python traceback."""


def require(path: Path, produced_by: str | None = None) -> Path:
    """Stop with a clear message if an input file is missing."""
    if not path.is_file():
        hint = f" Run {produced_by} first." if produced_by else ""
        raise StepError(f"Missing input file: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}.{hint}")
    return path


def fresh_folder(folder: Path) -> Path:
    """Empty a step's own output folder so every run starts clean and batches never mix."""
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    return folder


def run_step(title: str, main) -> None:
    """Run one step, print the result, and keep the window open when started by double-click."""
    print(f"=== {title} ===", flush=True)
    if sys.version_info[:2] != (3, 11):
        print(f"Note: tested with Python 3.11; this is Python {sys.version.split()[0]}.", flush=True)
    ok = False
    try:
        main()
        ok = True
    except StepError as problem:
        print(f"\nSTOPPED: {problem}", flush=True)
    except Exception:
        traceback.print_exc()
    print(f"\n{title}: {'FINISHED' if ok else 'FAILED'}", flush=True)
    if "ERT_NO_PAUSE" not in os.environ:  # set only by automated test runs
        try:
            input("\nPress Enter to close this window ...")
        except EOFError:
            pass
    if not ok:
        sys.exit(1)


# =============================================================================
# 3. Known place names
# =============================================================================

def norm(value) -> str:
    """Lower-case letters and digits only, accents removed: 'Görlitz (Neiße)' -> 'gorlitzneie'."""
    return "".join(c for c in unicodedata.normalize("NFKD", str(value).casefold()) if c.isalnum())


class KnownPlaces:
    """Names that count as places: 1989 DDR and BRD municipalities, the place-name lexicon,
    and non-German cities from the country table. A name is known if it matches exactly
    (case-insensitive), after normalisation, or as a listed alias."""

    def __init__(self):
        self.exact, self.normalized, self.aliases = set(), set(), set()

    def add(self, name: str, aliases=()) -> None:
        if not name:
            return
        self.exact.add(name.casefold())
        self.normalized.add(norm(name))
        for alias in aliases:
            if alias:
                self.aliases.add(norm(alias))

    def __contains__(self, name) -> bool:
        name = str(name or "")
        key = norm(name)
        return name.casefold() in self.exact or key in self.normalized or key in self.aliases


def _rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        yield from csv.DictReader(handle)


def load_known_places() -> KnownPlaces:
    places = KnownPlaces()
    for r in _rows(require(DDR_MUNICIPALITIES_1989)):
        name = (r.get("GEN") or "").strip()
        if name and (r.get("Kreis") or "").strip() and (r.get("Bezirk_Bundesland") or "").strip():
            places.add(name)
    for r in _rows(require(BRD_MUNICIPALITIES_1989)):
        if r.get("reference_date") != "1989-12-31":
            continue
        name = (r.get("place_name") or r.get("gemeinde") or "").strip()
        places.add(name, [x.strip() for x in (r.get("alternative_names") or "").split("|") if x.strip()])
    for r in _rows(require(PLACE_NAME_LEXICON)):
        name = (r.get("place_name") or "").strip()
        places.add(name, [x.strip() for x in (r.get("historical_aliases") or "").split("|") if x.strip()])
    for r in _rows(require(COUNTRY_CITY_TABLE)):
        country = (r.get("historical_country_or_region") or "").strip()
        if any(x in country.casefold() for x in ("germany", "deutschland", "german democratic")):
            continue  # German places come from the 1989 municipality tables above
        places.add((r.get("german_city_name") or r.get("city") or "").strip(), ((r.get("city") or "").strip(),))
    return places


_PLACES = KnownPlaces()


def use_known_places(places: KnownPlaces) -> None:
    global _PLACES
    _PLACES = places
    parse_entity_field.cache_clear()


def known(value) -> bool:
    return value in _PLACES


# =============================================================================
# 4. Name and place extraction (step 03)
# =============================================================================

ROLES = ("Inventor", "Applicant_or_Holder")
MISSING = "[MISSING]"

# --- 4a. Text clean-up and identity keys ---------------------------------------

HTML_ENTITY = re.compile(r"&([A-Za-z][A-Za-z0-9]{1,24});|##([A-Za-z][A-Za-z0-9]{1,24})##")
TITLE_FOR_NAME_KEY = re.compile(r"(?i)\b(?:Di(?:pl|pk)[.\s-]*(?:Ing|[CG]hem)|HI[.\s-]*Gheim|Dr|Prof|Ing)\s*\.?\s*")
LEGAL_SUFFIXES = (
    (re.compile(r"(?i)[,\s]+(?:aktiengesellschaft|akt\.?\s*[- ]?\s*ges\.?|a\.?\s*g\.?)\s*$"), "ag"),
    (re.compile(r"(?i)[,\s]+(?:gesellschaft mit beschränkter haftung|g\.?\s*m\.?\s*b\.?\s*h\.?)\s*$"), "gmbh"),
    (re.compile(r"(?i)[,\s]+(?:kommanditgesellschaft|k\.?\s*g\.?)\s*$"), "kg"),
)


def clean_entities(raw: str) -> str:
    """Decode HTML entities such as '&ouml;' left in the source text."""
    def repair(match):
        name = match[1] or match[2]
        if name == "Mgr" and raw[match.end():].casefold().startswith("öller"):
            separator = " " if match.start() and raw[match.start()-1].isalnum() else ""
            return separator + "M"
        return html5.get(name + ";", match[0].replace(";", ";"))
    return HTML_ENTITY.sub(repair, raw)


def name_key(value: str) -> str:
    """Order-independent key for a person's name, ignoring academic titles."""
    plain = unicodedata.normalize("NFKD", TITLE_FOR_NAME_KEY.sub("", value).casefold())
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    return " ".join(sorted(re.findall(r"[^\W_]+", plain)))


@lru_cache(maxsize=50000)
def words(text: str):
    text = clean_entities(text)
    return tuple(norm(item) for item in re.findall(r"[^\W_]+", text) if norm(item))


def identity(name: str) -> str:
    """Key used to recognise the same person or organisation across sources."""
    business = re.sub(r"(?i)^\s*(?:firma\s+|fa\.\s*)", "", name)
    for pattern, legal_form in LEGAL_SUFFIXES:
        if match := pattern.search(business):
            return "org:" + " ".join((*words(business[:match.start()]), legal_form))
    if COMPANY.search(name):
        return "org:" + " ".join(words(business))
    return "name:" + name_key(name)


def person_identity(name: str) -> str:
    if COMPANY.search(name):
        return identity(name)
    # Generational suffix is retained as part of the identity.
    standardized = re.sub(r"(?i)\b(?:junior|jun|jr)\.?\b", "jr", name)
    standardized = re.sub(r"(?i)\b(?:senior|sen|sr)\.?\b", "sr", standardized)
    return identity(standardized)


# --- 4b. Splitting a field into fragments and reading an address -------------

CODES = {
    "DD": ("DE", "DDR"), "DDR": ("DE", "DDR"), "DE": ("DE", ""), "DT": ("DE", ""),
    "WD": ("DE", "BRD"), "BRD": ("DE", "BRD"), "DL": ("", ""),
    "US": ("US", "USA"), "USA": ("US", "USA"), "SU": ("SU", "UdSSR"),
    "CS": ("CS", "ČSSR"), "CSSR": ("CS", "ČSSR"), "ČSSR": ("CS", "ČSSR"),
    "HU": ("HU", "Ungarn"), "PL": ("PL", "Polen"), "GB": ("GB", "Vereinigtes Königreich"),
    "UK": ("GB", "Vereinigtes Königreich"), "CH": ("CH", "Schweiz"),
    "OE": ("AT", "Österreich"), "AT": ("AT", "Österreich"), "SW": ("", ""),
    "SE": ("SE", "Schweden"), "FR": ("FR", "Frankreich"), "IT": ("IT", "Italien"),
    "NL": ("NL", "Niederlande"), "BE": ("BE", "Belgien"), "DK": ("DK", "Dänemark"),
    "NO": ("NO", "Norwegen"), "FI": ("FI", "Finnland"), "JP": ("JP", "Japan"),
    "CN": ("CN", "China"), "CA": ("CA", "Kanada"), "AU": ("AU", "Australien"),
    "ES": ("ES", "Spanien"), "PT": ("PT", "Portugal"), "RO": ("RO", "Rumänien"),
    "BG": ("BG", "Bulgarien"), "YU": ("YU", "Jugoslawien"), "GR": ("GR", "Griechenland"),
    "CZ": ("CZ", "Tschechien"), "SK": ("SK", "Slowakei"), "IE": ("IE", "Irland"),
    "RU": ("RU", "Russland"), "IN": ("IN", "Indien"), "IL": ("IL", "Israel"),
}
NOT_COUNTRY_CODES = {"AG", "KG", "GMBH", "LTD", "INC", "DR", "ING", "DIPL", "VEB", "OHG", "GBR", "PROF", "JR", "SR", "SA"}
REGION = re.compile(r"(?i)(?<!\w)(?:Sa|Thür|Erzgeb|Meckl|Vogtl|N\.\s*L|O\.?-\s*L|Westf|Württ)\.(?!\w)")
UPPER = re.compile(r"(?<!\w)([A-ZČ]{2,4})(?!\w)")
COMPANY_IN_ADDRESS = re.compile(r"(?i)\b(?:GmbH|AG|KG|Ltd|Inc|VEB|Kombinat|Institut|Universität|"
                                r"Ministerium|Fabrik|Aktiengesellschaft|Maschinenfabrik|Werk|Firma)\b")
UNDISCLOSED = re.compile(r"(?i)\b(?:wird nicht genannt|nicht genannt|keine angabe|unbekannt)\b")
LABEL = re.compile(r"(?i)^\s*(?:\((?:71|72|73)\)|Erfinder\s*:|Anmelder\s*:|(?:Patent)?Inhaber\s*:|Rechtsträger\s*:)\s*")
POST = re.compile(r"(?i)(?<!\w)(über|üb\.|ü\.|Post|b\.|bei|Kr\.|Kreis)\s+([^,;；()\n]+)")
ZIP = re.compile(r"(?<![\w./-])(?:(DDR|DD|BRD|D|DE|W|O)[- ]+)?(\d{3,5})(?![\w./-])")
STREET = re.compile(r"(?i)(?<!\w)((?:[\wäöüß.-]+(?:[- ])){0,4}[\wäöüß.-]*"
                    r"(?:straße|strasse|str\.|weg|allee|platz|gasse|ring|ufer)\s*,?\s*\d{1,4}[a-z]?(?:\s*[-/]\s*\d+[a-z]?)?)\b")
SPLIT = re.compile(r"[;；;¦|]+|\r?\n(?=\s*(?:\(7[123]\)|\w+\s+\w+\s*,))")
INLINE_SUBJECT = re.compile(
    r"(?<=\w)\s+(?=(?:Dipl\.-(?:Ing|Chem|Phys)\.|Dr\.-Ing\.)\s+[A-ZÄÖÜ][^,;；]{3,55},)"
    r"|(?<=\))\s+(?=(?:Studiengesellschaft|VEB|Kombinat|Firma)\b)", re.I)
PLACE_WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")
GEO_TAIL = re.compile(r"(?i)(?:ortsteil|gemeindeteil|stadtteil)\s+")


def codes_in(fragment: str):
    """Country codes such as 'DD' or 'BRD' that stand at an address position."""
    found = []
    for m in UPPER.finditer(fragment):
        code = m[1]
        if code in NOT_COUNTRY_CODES:
            continue
        prefix, suffix = fragment[:m.start()].rstrip(), fragment[m.end():].lstrip()
        after_delimiter = bool(re.search(r"[,(/]\s*$", prefix))
        tail = not suffix or bool(re.fullmatch(r"[.)\]]+", suffix))
        if code in CODES and (after_delimiter or (tail and prefix) or re.match(r"^-\s*\d", suffix) or not prefix and tail):
            found.append(m)
    return found


def clean_fragment(raw: str) -> str:
    return LABEL.sub("", unicodedata.normalize("NFKC", raw).strip()).replace("，", ",")


def split_field(raw: str):
    """Split a raw inventor or applicant field into one fragment per person or organisation."""
    fragments = []
    for chunk in SPLIT.split(raw):
        cursor = 0
        for boundary in INLINE_SUBJECT.finditer(chunk):
            preceding = chunk[cursor:boundary.start()]
            if "," in preceding and len(PLACE_WORD.findall(preceding)) >= 3:
                fragments.append(preceding.strip())
                cursor = boundary.end()
        if remaining := chunk[cursor:].strip():
            fragments.append(remaining)
    if len(fragments) > 1:
        # A trailing stand-alone country code is group evidence, not a separate subject.
        last = codes_in(clean_fragment(fragments[-1]))
        trailing = last[-1][1] if last else ""
        if trailing and clean_fragment(fragments[-1]).strip("() ,") == trailing:
            fragments.pop()
    return fragments


def known_place_spans(fragment: str):
    """All runs of up to five words that form a known place name."""
    tokens = list(PLACE_WORD.finditer(fragment))
    hits = []
    for i, token in enumerate(tokens):
        for end in range(min(i+5, len(tokens)), i, -1):
            stop = tokens[end-1].end()
            value = fragment[token.start():stop]
            if re.search(r"[,;；\d]|\b(?:bei|über|Post|Kreis)\b", value, re.I):
                continue
            if known(value):
                hits.append((token.start(), stop, value))
                break
    return hits


def entity_and_place(raw: str):
    """Read one fragment as '<name>, <address>' and return (name, place as written)."""
    fragment = clean_fragment(raw)
    code_matches = codes_in(fragment)
    if UNDISCLOSED.search(fragment):
        return "", ""
    street = STREET.search(fragment)
    postal_marker = POST.search(fragment)
    allowed = []
    for candidate in ZIP.finditer(fragment):
        if street and street.start() <= candidate.start() < street.end():
            continue
        trailing = fragment[candidate.end():].lstrip()
        preceding = fragment[:candidate.start()].rstrip()
        city_before = any(known(m[0]) for m in list(PLACE_WORD.finditer(preceding))[-1:])
        if candidate[1] or re.match(r"[^\W\d_]", trailing) or city_before and len(candidate[2]) >= 4:
            allowed.append(candidate)
    country_suffixes = [m for m in code_matches
                        if not any(post.start() <= m.start() < post.end() for post in allowed)]
    zone_end = min([m.start() for m in (*country_suffixes, postal_marker) if m] or [len(fragment)])
    zone = fragment[:zone_end].rstrip(" ,(")
    is_company = bool(COMPANY_IN_ADDRESS.search(zone))
    contextual = []
    for start, end, value in known_place_spans(zone):
        left = zone[:start].rstrip()
        right = zone[end:].lstrip()
        explicit = bool(re.search(r"[,(/]\s*$|\b\d{3,5}$|,\s*\d{1,2}$", left))
        address_end = not right or right.startswith(("/", "(", ",")) or bool(re.match(r"\d{1,5}\b", right))
        if is_company and not explicit:
            continue
        if left and address_end and (explicit or len(PLACE_WORD.findall(left)) >= 2):
            contextual.append((explicit, end-start, start, end, value))
    city = ""
    start = None
    if contextual:
        _, _, start, _, city = max(contextual)
    else:
        tail = re.search(r",\s*((?:[^\W\d_][\w.'’/-]*)(?:\s+[^\W\d_][\w.'’/-]*){0,2})\s*(?:\([^()]+\))?$", zone)
        if (tail and len(PLACE_WORD.findall(zone[:tail.start()])) >= 2
                and not COMPANY_IN_ADDRESS.search(tail[1]) and not REGION.fullmatch(tail[1])):
            city = GEO_TAIL.sub("", tail[1]).strip()
            start = tail.start(1)
    if start is not None:
        address_start = start
        preceding_post = [m for m in allowed if m.end() <= start and not fragment[m.end():start].strip(" ,")]
        if preceding_post:
            address_start = preceding_post[-1].start()
        elif short := re.search(r",\s*(\d{1,2})\s*$", fragment[:start]):
            address_start = short.start(1)
        entity = fragment[:address_start].strip(" ,(/")
        entity = re.sub(r"(?:\b(?:DDR|DD|BRD|D|DE|W|O)[- ]+)?\d{3,5}\s*$", "", entity).strip(" ,")
        return entity, city
    boundary = min([m.start() for m in (*code_matches, street, postal_marker) if m] or [len(fragment)])
    return fragment[:boundary].strip(" ,(/"), ""


# --- 4c. A second reading: name/location pairs separated by commas ------------

COMPANY = re.compile(r"(?i)\b(?:GmbH|AG|KG|OHG|GbR|VEB|Kombinat|Metallwerk|Maschinenfabrik|"
                     r"Fabrik|Institut|Universität|Hochschule|Ministerium|Akademie|Werk|Ltd|Inc|S\.A\.)\b")
ORG_START = re.compile(r"(?i)\s+(?=(?:Metallwerk|Maschinenfabrik|VEB|Kombinat|Firma|Ministerium|"
                       r"Universität|Forschungsinstitut)\b)")
ROLE_LABEL = re.compile(r"(?i)\b(Erfinder|Anmelder|(?:Patent)?Inhaber|Rechtsträger)\s*:")
NO_ENTITY = re.compile(r"(?i)^\W*(?:null|unbekannt|(?:der\s+)?erfinder\s+wird\s+nicht\s+genannt|"
                       r"keine\s+angabe|siehe\s*\(?\d+\)?|eigentum\s+des\s+volkes)\W*$")
LEADING_TITLE = re.compile(r"(?i)^(?:(?:Prof\.|Dr\.(?:[- ]Ing\.)?|Dipl\.?[- ](?:Ing|Chem|Phys|Math|Biol)\.|"
                           r"Ingenieur|Dr\s+med)\s*)+")
COUNTRY = re.compile(r"(?i)^(?:DDR|BRD|DE|DD|DT|US|USA|SU|CN|CS|CH|FR|GB|AT|IT|PL|NL|SE|DK|HU|BE|"
                     r"UdSSR|ČSSR|CSSR|SW|WD|OE|Japan|Schweiz|Österreich|Frankreich|Großbritannien)$")
TAIL_COUNTRY = re.compile(r"\s*\(([^()]*)\)\s*$")
WRAP = re.compile(r"(?P<left>[^\W\d_]{4,})-\s*(?:\((?:BRD|DDR|DE|DD)\)\s*)?[;；\r\n]+\s*(?P<right>[a-zäöüß][^\W\d_]{2,})")
NAME_WORD = re.compile(r"[^\W\d_]+(?:[-/’'][^\W\d_]+)*")
ADDRESS_NOISE = re.compile(r"(?i)\b(?:patentschrift|patentanspruch|beschreibung|vertretung|aktenzeichen)\b")
INDICATOR = re.compile(r"(?i)\b(?:straße|strasse|str\.|weg|platz|allee|Postfach|Bezirk|Kreis)\b")
SHORT_ADDRESS = re.compile(r"(?i)\s+(?:b\.|bei)\s+")
PLACE_FORM = re.compile(r"[A-ZÄÖÜÀ-Þ][^\W\d_]*(?:[-/'’][^\W\d_]+)*(?:[ .()/\-]+[^\W\d_][^\W\d_.]*){0,5}\)?$")


@dataclass
class Pair:
    name: str
    location: str
    fragment: str


def repair_wrapped_text(raw: str) -> str:
    return WRAP.sub(lambda m: m["left"] + m["right"], clean_entities(raw)).replace("\r\n", "\n")


def without_country(value: str) -> str:
    value = value.strip(" ,;")
    if (match := TAIL_COUNTRY.search(value)) and COUNTRY.fullmatch(match[1].strip()):
        value = value[:match.start()].rstrip()
    return value


def plausible_name(value: str) -> bool:
    test = LEADING_TITLE.sub("", value).strip(" ,-.:")
    return bool(COMPANY.search(test) or (len(NAME_WORD.findall(test)) >= 2 and not ADDRESS_NOISE.search(test)))


def trim_location(token: str) -> str:
    return re.sub(r"^(?:(?:DDR|D|DE)-)?\d{4,5}\s+", "", without_country(token)).rstrip(" ,;")


def likely_place(value: str) -> bool:
    return bool(value and len(value) <= 70 and not COUNTRY.fullmatch(value)
                and not ADDRESS_NOISE.search(value) and not COMPANY.search(value)
                and (known(value) or SHORT_ADDRESS.search(value) or PLACE_FORM.fullmatch(value)))


def split_segments(value: str):
    """Separate role labels, semicolon-delimited entities and a clearly marked inline organisation."""
    position = 0
    for match in [*ROLE_LABEL.finditer(value), None]:
        boundary = match.start() if match else len(value)
        section = value[position:boundary]
        # A newline is a separator only after a completed address or before a clearly marked organization.
        section = re.sub(r"(?<=,)\s*\n\s*", " ", section)
        for segment in re.split(r"[;；]+|\n(?=\s*[A-ZÄÖÜ][^\n]*?,)", section):
            segment = " ".join(segment.split()).strip(" ,;")
            for chunk in ORG_START.split(segment):
                if chunk:
                    yield chunk.strip(" ,;")
        if match:
            position = match.end()


def pairs_from_segment(segment: str):
    if not segment or NO_ENTITY.fullmatch(segment):
        return []
    cols = [token.strip(" ,;") for token in segment.split(",") if token.strip()]
    if not cols:
        return []
    options = []
    for cut in range(1, len(cols)):
        current = trim_location(cols[cut])
        name = ", ".join(cols[:cut]).strip(" ,.")
        if not plausible_name(name) or not likely_place(current):
            continue
        if not known(current) and cut == 1 and not COMPANY.search(name):
            tokens = NAME_WORD.findall(current)
            # Two person-like words after a name can be a second entity or a place.
            if len(tokens) > 1 and not (SHORT_ADDRESS.search(current) or any(char in current for char in "-/(")):
                continue
        if INDICATOR.search(current) and not known(current):
            continue
        evidence = 4 if known(current) else 1
        options.append((evidence, -cut, cut, name, current))
    if options:
        _, _, cut, name, current = max(options)
        pair = Pair(name, current, segment)
        rest = [token for token in cols[cut+1:] if not COUNTRY.fullmatch(token.strip(" ()"))]
        if rest:
            remainder = ", ".join(rest)
            if any(plausible_name(v) for v in rest) and not INDICATOR.search(remainder):
                additional = pairs_from_segment(remainder)
                if additional and additional[0].location:
                    return [pair, *additional]
        return [pair]
    if len(cols) == 1:
        # Do not infer a business address simply because its name contains a city.
        local = cols[0]
        if not COMPANY.search(local):
            for boundary in NAME_WORD.finditer(local):
                name, current = local[:boundary.start()].strip(), trim_location(local[boundary.start():])
                if plausible_name(name) and known(current) and likely_place(current):
                    return [Pair(name, current, segment)]
    name = without_country(segment).strip(" ,.")
    if not plausible_name(name):
        return [Pair("", "", segment)]
    return [Pair(name, "", segment)]


def name_place_pairs(raw: str):
    if not raw or NO_ENTITY.fullmatch(raw.strip()):
        return []
    result = []
    for segment in split_segments(repair_wrapped_text(raw)):
        fragment_key = norm(segment)
        if (not COMPANY.search(segment) and "," not in segment and len(NAME_WORD.findall(segment)) <= 3
                and any(fragment_key and fragment_key in norm(actual.fragment) and actual.location for actual in result)):
            continue
        result.extend(pairs_from_segment(segment))
    return result


# --- 4d. Choosing one name and one locality per person or organisation -------

NOISE = re.compile(r"(?i)^(?:Verfahren zur|Vorrichtung zur|Einrichtung zur|in metallische|PATENTSCHRIFT|"
                   r"DEUTSCHE\s*DEMOKRATISCHE\s*REPUBLIK|AMT FÜR ERFINDUNGS|siehe\b|Maschinen- und Hydraulikbau\s*$)")
PLACE_QUALIFIER = re.compile(r"\s*(?:\([^()]+\)|/[\w.äöüß-]+)\s*$", re.I)
FOREIGN_SUFFIX = re.compile(r"(?i)\s*\((?:USA|US|Italien|Italy|France|Frankreich|Schweiz|Österreich|"
                            r"Großbritannien|England|Japan|Niederlande|Belgien|Polen|Ungarn|Schweden|"
                            r"Dänemark|Finnland|Norwegen|UdSSR|ČSSR|CSSR|Kanada|Australien|Spanien|"
                            r"Portugal|Tschechoslowakei|FR|CH|GB|AT|IT|NL|BE|PL|JP|SU|CS)\)\s*$")
COUNTRY_SUFFIX = re.compile(r"(?i)\s*\((?:BRD|DDR|DE|DD)\)\s*$")
POSTAL_REFERENCE = re.compile(r"(?i)\s+(?:b\.|bei|ü\.|üb\.|über|Post|Kr\.)\s+")
EXPLICIT_ROLE = re.compile(r"(?i)^\s*(?:(\(7[123]\))|((?:Patent)?inhaber|Erfinder|Anmelder|Rechtsträger)\s*:)")
OCR_DEBRIS = re.compile(r"(?i)([a-z])\1{3,}|(?:^|\s)[il]\s+[A-ZÄÖÜ]|[a-z]i'[A-Z]")
PLACE_EXAMPLES = {"oelsnitzvogtl": "Oelsnitz/Vogtl.", "olsnitzvogtl": "Oelsnitz/Vogtl."}


def viable(name: str) -> bool:
    """A plausible person or organisation name (not boilerplate, not a number)."""
    return (name and not NOISE.search(name) and not re.search(r"(?i)\b(?:Kreis|Patentschrift|Patentabteilung|Patentbüro)\b", name)
            and (not NO_ENTITY.fullmatch(name) or name.casefold() == "eigentum des volkes")
            and 2 <= len(name.split()) <= (18 if COMPANY.search(name) else 8)
            and not re.search(r"[?!]|\d{2,}", name))


def canonical_place(place: str) -> str:
    return PLACE_EXAMPLES.get(norm(place), place)


def base_place(place: str) -> str:
    plain = canonical_place(FOREIGN_SUFFIX.sub("", COUNTRY_SUFFIX.sub("", POSTAL_REFERENCE.split(place)[0].strip(" ,"))))
    return PLACE_QUALIFIER.sub("", plain).strip(" ,")


def parse_fragment(fragment: str):
    """Return (name, locality) for one fragment, comparing both readings above."""
    geo_name, geo_place = entity_and_place(fragment)
    geo_name = geo_name.strip(" „“,:;")
    geo_place = geo_place.strip(" ,")
    direct = [(p.name.strip(" „“,:;"), p.location) for p in name_place_pairs(fragment) if p.name]
    options = [(geo_name, geo_place)] if geo_place else []
    options.extend(direct)
    if explicit_foreign := re.search(r",\s*([^,;()]+)\s*(\([^()]+\))\s*$", fragment):
        head = fragment[:explicit_foreign.start()].strip(" ,„“")
        candidate = explicit_foreign[1].strip()
        if (viable(head) and FOREIGN_SUFFIX.fullmatch(explicit_foreign[2])
                and re.fullmatch(r"[^\W\d_][\w. ’'/-]{1,65}", candidate) and not OCR_DEBRIS.search(candidate)):
            return head, candidate + " " + explicit_foreign[2]
    if postal_ref := POSTAL_REFERENCE.search(fragment):
        leading = fragment[:postal_ref.start()].rstrip()
        if "," in leading:
            name, locality = leading.rsplit(",", 1)
        elif part := re.fullmatch(r"(.+?)\s+([A-ZÄÖÜ][\wäöüß-]+)", leading):
            name, locality = part.groups()
        else:
            name = locality = ""
        if viable(name.strip()) and locality.strip():
            return name.strip(), locality.strip() + fragment[postal_ref.start():].split(",", 1)[0]
    cleaned = re.sub(r"(?i),\s*(?:BRD|DE|DD|DDR)$", "", fragment)
    if COMPANY.search(fragment) and (head := re.match(r"^(.+),\s*([^,;]+)$", cleaned)):
        if COMPANY.search(head[1]) and viable(head[1]):
            options.insert(0, (head[1].strip(), head[2].strip()))
    # A slash or parenthetical qualifier at the address boundary is useful evidence.
    match = re.search(r"(?i),\s*([^,;]+?\s*(?:/[^,; ]+|\([^()]+\)))\s*(?:,\s*[A-Z]{2,3})?\s*$", fragment)
    if match:
        head = fragment[:match.start()].strip(" „“,:;")
        if viable(head):
            options.insert(0, (head, match[1].strip(" ,")))
    qualified = [item for item in options if item[1] and viable(item[0])]
    if qualified:
        def score(pair):
            name, place = pair
            base = base_place(place)
            return (known(place) or known(base),
                    len(name) if COMPANY.search(name) and cleaned.startswith(name) else 0,
                    bool(re.search(r"[/()]|\bb\.|\büb\.", place)), len(name) <= len(fragment)//2 + 8)
        return max(qualified, key=score)
    if viable(geo_name) and not any(re.search(r"(?i)\b(?:DDR|BRD|DE)\b", part) for part in geo_name.split(",")[1:]):
        return geo_name, ""
    return "", ""


@lru_cache(maxsize=20000)
def parse_entity_field(raw: str):
    """All (name, locality, explicit role, fragment, position) found in one raw field."""
    out = []
    for i, fragment in enumerate(split_field(raw), 1):
        role_mark = EXPLICIT_ROLE.match(fragment)
        role = ""
        if role_mark:
            mark = role_mark[0].casefold()
            role = ROLES[0] if "72" in mark or "erfinder" in mark else ROLES[1]
            part = fragment[role_mark.end():]
        else:
            part = fragment
        if NOISE.search(part):
            continue
        name, place = parse_fragment(part)
        name = name.strip(" _*„“")
        if viable(name):
            out.append((name, place, role, fragment, i))
    return tuple(out)


def select_entities(patent: str, inputs):
    """Merge the readings of all sources for one patent.

    inputs: (source label, role, raw field text) for each available source.
    Returns ({role: [(position, name, locality)]}, evidence rows).
    """
    groups = defaultdict(list)
    for source, role, raw in inputs:
        for name, place, explicit, evidence, position in parse_entity_field(raw):
            # Two documented manual corrections from the saved review.
            if patent == "DD000000028514A1" and source == "textpdf" and name == "Wolfgang Schidt" and norm(place) == "dessau":
                name = "Wolfgang Schmidt"
            if patent == "DD000000029423A5":
                if norm(name) in {"horslholfort", "horstholfort"}:
                    name, explicit = "Horst Holfort", ROLES[0]
                elif COMPANY.search(name) and norm(base_place(place)) == "nurnberg":
                    name, explicit = "Firma Mehnert & Veeck KG. Lackfabrik", ROLES[1]
            groups[explicit or role, person_identity(name)].append((name, place, source, evidence, position, role, explicit))
    if patent == "DD000000028514A1":
        # The page-two crop of this patent was reviewed manually and has explicit columns.
        name = "VEB Farbenfabrik Wolfen"
        groups[ROLES[1], identity(name)].append(
            (name, "Wolfen", "OCR page 2 screenshot", "Rechtsträger: VEB Farbenfabrik Wolfen, Wolfen", 2, ROLES[1], ROLES[1]))
    selected = defaultdict(list)
    audit = []
    locations = {norm(base_place(entry[1])) for items in groups.values() for entry in items if entry[1]}
    uncertain = set()
    for role in ROLES:
        by_token = defaultdict(list)
        for (current_role, ident), items in groups.items():
            if current_role != role or ident.startswith("org:"):
                continue
            for token in name_key(items[0][0]).split():
                if len(token) >= 4:
                    by_token[token].append((ident, items))
        for members in by_token.values():
            for index, (left, a) in enumerate(members):
                for right, b in members[index+1:]:
                    if left == right or {i[2] for i in a} & {i[2] for i in b}:
                        continue
                    if SequenceMatcher(None, left, right).ratio() >= .88 and (
                        {norm(base_place(i[1])) for i in a if i[1]} & {norm(base_place(i[1])) for i in b if i[1]}
                    ):
                        uncertain.update(((role, left), (role, right)))
    for (role, ident), evidence in groups.items():
        org = any(COMPANY.search(e[0]) for e in evidence)
        if all(OCR_DEBRIS.search(item[0]) for item in evidence):
            audit.append((patent, role, evidence[0][0], "", "SUSPECTED_SHARED_OCR_ERROR_REVIEW", repr(evidence)))
            continue
        if (role, ident) in uncertain:
            audit.append((patent, role, evidence[0][0], "", "SUSPECTED_SAME_PERSON_NAME_VARIANT_NOT_MERGED", repr(evidence)))
            continue
        if not any(e[1] for e in evidence) and norm(base_place(evidence[0][0])) in locations:
            audit.append((patent, role, evidence[0][0], "", "LOCATION_SEGMENT_NOT_TREATED_AS_PERSON", repr(evidence)))
            continue
        if role == ROLES[0] and org and not any(e[6] == role for e in evidence):
            if (ROLES[1], ident) not in groups:
                audit.append((patent, role, evidence[0][0], "", "ORGANIZATION_ROLE_REVIEW", repr(evidence)))
            continue
        by_city = defaultdict(list)
        for name, place, source, excerpt, *_ in evidence:
            if not place:
                continue
            loc = canonical_place(FOREIGN_SUFFIX.sub("", COUNTRY_SUFFIX.sub("", POSTAL_REFERENCE.split(place)[0].strip(" ,"))))
            base = base_place(loc)
            postal = POSTAL_REFERENCE.split(place, maxsplit=1)
            if (known(loc) or known(base)
                    or len(postal) > 1 and known(postal[1].strip(" ,."))
                    or FOREIGN_SUFFIX.search(place) and re.search(r",\s*" + re.escape(loc) + r"\s*\(", excerpt, re.I)
                    or re.search(r"(?i)(?:\(|/)(?:Lippe|Saale|Vogtl\.?|Thür\.?|Allgäu|Württ\.?)(?:\)|$)", loc)):
                by_city[norm(base)].append(loc)
        if len(by_city) == 1:
            options = next(iter(by_city.values()))
            qualified = {norm(p) for p in options if PLACE_QUALIFIER.search(p)}
            city = max(options, key=len) if len(qualified) <= 1 else ""
        else:
            city = ""
        names = Counter(e[0] for e in evidence)
        name = max(names, key=lambda n: (names[n], not n.isupper(), bool(re.search("[äöüß]", n)), -len(n)))
        state = "DIRECT_TEXT_LOCATION_MATCH" if city else "CITY_CONFLICT_REVIEW" if by_city else "CITY_EVIDENCE_MISSING"
        selected[role].append((min(e[4] for e in evidence), name, city))
        audit.append((patent, role, name, city, state, repr(evidence)))
    return selected, audit


def entity_fields(patent: str, inputs):
    """The four derived columns of the patent master plus the evidence rows."""
    roles, audit = select_entities(patent, inputs)
    fields = []
    for role in ROLES:
        people = sorted(roles[role], key=lambda element: element[0])
        fields.extend(("；".join(name.replace("；", " / ") for _, name, _ in people),
                       "；".join(city.replace("；", " / ") or MISSING for _, _, city in people)))
    return fields, audit
