"""Agent 2: retrieve scientific literature and automatically discover candidate materials.

In automatic discovery mode (default), candidate materials are NOT hardcoded
or invented — they are extracted strictly from retrieved OpenAlex paper titles,
abstracts, and scientific database metadata, then normalized and deduplicated.
"""

import contextvars
import re
from concurrent.futures import ThreadPoolExecutor

from services.aist_service import aist_reference
from services.crossref_service import crossref_lookup
from services.jarvis_service import search_jarvis
from services.openalex_service import search_openalex


# Kept for backward compatibility with callers & Advanced Manual Comparison mode.
MATERIAL_ALIASES = {
    "sic": ["SiC", "silicon carbide"],
    "al2o3": ["Al2O3", "alumina", "aluminium oxide", "aluminum oxide"],
    "cast iron": [
        "cast iron",
        "gray cast iron",
        "grey cast iron",
        "ductile cast iron",
        "nodular cast iron",
    ],
    "ti-6al-4v": ["Ti-6Al-4V", "Ti6Al4V", "Ti 6Al 4V", "titanium alloy Ti-6Al-4V"],
    "inconel 718": ["Inconel 718", "IN718", "nickel superalloy Inconel 718"],
    "al6061": ["Al6061", "AA6061", "6061 aluminum", "6061 aluminium", "Al 6061", "Al6061-T6", "AA6061-T6", "6061-T6"],
    "ss316l": ["316L", "SS316L", "AISI 316L", "stainless steel 316L", "316L stainless steel"],
}

# Canonical lexicon used ONLY to recognize & normalize material names that actually
# appear in retrieved scientific literature. Never emitted unless matched in text.
# Each entry: (canonical_name, material_type, default_form, list_of_aliases)
CANONICAL_LEXICON = [
    ("SiC", "ceramic", "pure", ["silicon carbide", "SiC", "α-SiC", "β-SiC", "alpha-SiC", "beta-SiC"]),
    ("Al2O3", "ceramic", "pure", ["aluminium oxide", "aluminum oxide", "alumina", "Al2O3", "α-Al2O3"]),
    ("Si3N4", "ceramic", "pure", ["silicon nitride", "Si3N4"]),
    ("ZrO2", "ceramic", "pure", ["zirconium dioxide", "zirconia", "ZrO2"]),
    ("YSZ", "ceramic", "pure", ["yttria-stabilized zirconia", "YSZ"]),
    ("AlN", "ceramic", "pure", ["aluminium nitride", "aluminum nitride", "AlN"]),
    ("B4C", "ceramic", "pure", ["boron carbide", "B4C"]),
    ("BN", "ceramic", "pure", ["boron nitride", "h-BN", "c-BN", "hexagonal boron nitride", "cubic boron nitride"]),
    ("TiC", "ceramic", "pure", ["titanium carbide", "TiC"]),
    ("TiN", "ceramic", "pure", ["titanium nitride", "TiN"]),
    ("TiB2", "ceramic", "pure", ["titanium diboride", "TiB2"]),
    ("WC", "ceramic", "pure", ["tungsten carbide", "WC-Co", "WC"]),
    ("Cr3C2", "ceramic", "pure", ["chromium carbide", "Cr3C2"]),
    ("HfC", "ceramic", "pure", ["hafnium carbide", "HfC"]),
    ("TaC", "ceramic", "pure", ["tantalum carbide", "TaC"]),
    ("MoSi2", "ceramic", "pure", ["molybdenum disilicide", "MoSi2"]),
    ("BeO", "ceramic", "pure", ["beryllium oxide", "beryllia", "BeO"]),
    ("SiO2", "ceramic", "pure", ["silicon dioxide", "silica", "SiO2"]),
    ("MgO", "ceramic", "pure", ["magnesium oxide", "magnesia", "MgO"]),
    ("TiO2", "ceramic", "pure", ["titanium dioxide", "titania", "TiO2"]),
    ("Cast iron", "metal/alloy", "alloy", [
        "gray cast iron",
        "grey cast iron",
        "ductile cast iron",
        "nodular cast iron",
        "white cast iron",
        "compacted graphite iron",
        "cast iron",
    ]),
    ("Ti-6Al-4V", "metal/alloy", "alloy", ["Ti-6Al-4V", "Ti6Al4V", "Ti 6Al 4V", "Grade 5 titanium"]),
    ("TiAl", "metal/alloy", "alloy", ["titanium aluminide", "gamma-TiAl", "γ-TiAl", "TiAl"]),
    ("Inconel 718", "metal/alloy", "alloy", ["Inconel 718", "IN718", "IN-718"]),
    ("Inconel 625", "metal/alloy", "alloy", ["Inconel 625", "IN625", "IN-625"]),
    ("Inconel 600", "metal/alloy", "alloy", ["Inconel 600", "IN600"]),
    ("Inconel 738", "metal/alloy", "alloy", ["Inconel 738", "IN738"]),
    ("Hastelloy C-276", "metal/alloy", "alloy", ["Hastelloy C-276", "Hastelloy C276"]),
    ("Hastelloy X", "metal/alloy", "alloy", ["Hastelloy X"]),
    ("SS316L", "metal/alloy", "alloy", [
        "stainless steel 316L",
        "316L stainless steel",
        "AISI 316L",
        "SS316L",
        "SS 316L",
        "316L",
    ]),
    ("SS316", "metal/alloy", "alloy", [
        "stainless steel 316",
        "316 stainless steel",
        "AISI 316",
        "SS316",
        "SS 316",
    ]),
    ("SS304L", "metal/alloy", "alloy", [
        "stainless steel 304L",
        "304L stainless steel",
        "AISI 304L",
        "SS304L",
        "304L",
    ]),
    ("SS304", "metal/alloy", "alloy", [
        "stainless steel 304",
        "304 stainless steel",
        "AISI 304",
        "SS304",
        "SS 304",
    ]),
    ("Al6061", "metal/alloy", "alloy", [
        "Al6061-T6",
        "AA6061-T6",
        "6061-T6 aluminum",
        "6061-T6 aluminium",
        "6061 aluminum",
        "6061 aluminium",
        "Al6061",
        "AA6061",
        "Al 6061",
        "6061-T6",
    ]),
    ("Al7075", "metal/alloy", "alloy", [
        "Al7075-T651",
        "AA 7075-T651",
        "AA7075-T651",
        "Al7075-T6",
        "AA7075-T6",
        "7075-T6 aluminum",
        "7075-T6 aluminium",
        "7075 aluminum",
        "7075 aluminium",
        "Al7075",
        "AA7075",
        "AA 7075",
        "Al 7075",
        "7075-T6",
        "7075-T651",
    ]),
    ("AlSi10Mg", "metal/alloy", "alloy", ["AlSi10Mg"]),
    ("Al2024", "metal/alloy", "alloy", [
        "AA 2024-T351",
        "AA2024-T351",
        "2024-T351",
        "AA2024",
        "AA 2024",
        "Al2024",
        "2024-T3",
        "2024 aluminum",
    ]),
    ("A356", "metal/alloy", "alloy", ["A356 aluminum", "A356 aluminium", "A356-T6", "A356"]),
    ("AZ31", "metal/alloy", "alloy", ["AZ31B", "Mg-AZ31", "AZ31"]),
    ("AZ91", "metal/alloy", "alloy", ["AZ91D", "Mg-AZ91", "AZ91"]),
    ("AISI 4140", "metal/alloy", "alloy", ["AISI 4140", "4140 steel"]),
    ("AISI 1045", "metal/alloy", "alloy", ["AISI 1045", "1045 steel"]),
    ("AISI 4340", "metal/alloy", "alloy", ["AISI 4340", "4340 steel"]),
    ("H13 tool steel", "metal/alloy", "alloy", ["H13 tool steel", "AISI H13", "H13 steel"]),
    ("Maraging steel", "metal/alloy", "alloy", ["maraging steel"]),
    ("Stainless steel", "metal/alloy", "alloy", ["austenitic stainless steel", "martensitic stainless steel", "duplex stainless steel", "stainless steel"]),
    ("Carbon steel", "metal/alloy", "alloy", ["low carbon steel", "high carbon steel", "carbon steel"]),
    ("Tool steel", "metal/alloy", "alloy", ["tool steel"]),
    ("Carbon-carbon", "carbon", "composite", ["carbon-carbon composite", "C/C composite", "carbon-carbon", "C/C"]),
    ("Graphite", "carbon", "pure", ["flake graphite", "pyrolytic graphite", "graphite"]),
    ("Graphene", "carbon", "pure", ["graphene"]),
    ("Copper", "metal/alloy", "pure", ["OFHC copper", "copper", "CuCrZr"]),
    ("Aluminum", "metal/alloy", "pure", ["aluminium", "aluminum"]),
    ("Titanium", "metal/alloy", "pure", ["commercially pure titanium", "titanium"]),
    ("Nickel", "metal/alloy", "pure", ["nickel"]),
    ("Tungsten", "metal/alloy", "pure", ["tungsten"]),
    ("Molybdenum", "metal/alloy", "pure", ["molybdenum"]),
    ("Magnesium", "metal/alloy", "pure", ["magnesium"]),
    ("Bronze", "metal/alloy", "alloy", ["phosphor bronze", "aluminum bronze", "bronze"]),
    ("Brass", "metal/alloy", "alloy", ["brass"]),
    ("PEEK", "polymer", "pure", ["polyetheretherketone", "PEEK"]),
    ("PTFE", "polymer", "pure", ["polytetrafluoroethylene", "PTFE"]),
    ("Polyimide", "polymer", "pure", ["polyimide"]),
]

# Pre-build alias lookup sorted longest-first to avoid partial substring collisions.
_ALIAS_ENTRIES = []
_CANONICAL_INFO = {}
for _canon, _mtype, _dform, _aliases in CANONICAL_LEXICON:
    _CANONICAL_INFO[_canon.lower()] = {
        "canonical": _canon,
        "material_type": _mtype,
        "default_form": _dform,
        "aliases": list(dict.fromkeys(_aliases)),
    }
    for _alias in _aliases:
        _ALIAS_ENTRIES.append((_alias, _canon))
_ALIAS_ENTRIES.sort(key=lambda pair: len(pair[0]), reverse=True)

_ALIAS_PATTERNS = [
    (
        alias,
        canon,
        re.compile(rf"(?<![\w-]){re.escape(alias)}(?![\w-])", re.IGNORECASE),
    )
    for alias, canon in _ALIAS_ENTRIES
]

# Valid periodic table element symbols for unseen chemical formula validation.
_ELEMENTS = {
    "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne",
    "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar", "K", "Ca",
    "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn",
    "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr", "Y", "Zr",
    "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn",
    "Sb", "Te", "I", "Xe", "Cs", "Ba", "La", "Ce", "Pr", "Nd",
    "Pm", "Sm", "Eu", "Gd", "Tb", "Dy", "Ho", "Er", "Tm", "Yb",
    "Lu", "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg",
    "Tl", "Pb", "Bi", "Po", "At", "Rn", "Fr", "Ra", "Ac", "Th",
    "Pa", "U", "Np", "Pu", "Am", "Cm",
}

_FORMULA_STOPLIST = {
    "api", "doi", "fea", "cfd", "dft", "sem", "tem", "xrd", "eds", "edx",
    "dsc", "tga", "afm", "xps", "astm", "iso", "din", "sae", "nasa", "nist",
    "aist", "ieee", "asme", "gpa", "mpa", "kpa", "hv", "hrc", "hrb", "uv",
    "ir", "led", "pcb", "ev", "ac", "dc", "cnc", "pvd", "cvd", "edm", "tig",
    "mig", "mmc", "cmc", "tbc", "pcm", "no", "in", "as", "at", "on", "or",
    "is", "it", "be", "he", "os", "po", "so", "am", "pm", "co", "hi", "ho",
    "oh", "cs", "sc", "al", "cu", "fe", "ni", "ti", "si", "mg", "zn", "cr",
    "mn", "sn", "pb", "ag", "au", "pt", "w", "mo", "ta", "nb", "zr", "hf",
    "ca", "na", "ba", "sr", "la", "ce", "nd", "gd", "bi", "sb", "ga", "ge",
    "ph", "ra", "rb", "re", "rf", "rh", "rn", "ru", "se", "sg", "sm", "tc",
    "te", "th", "tl", "tm", "xe", "yb", "ar", "ac", "us", "uk", "eu", "cn",
    "jp", "de", "fr", "ca", "id", "ai", "ml", "dl", "llm", "rag", "api",
    "pdf", "csv", "xml", "sql", "url", "uri", "ram", "rom", "cpu", "gpu",
    "tpu", "iot", "rf", "rpm", "ppm", "wt", "vol", "max", "min", "avg",
    "std", "err", "ref", "fig", "tab", "eq", "no", "vs", "etc", "via",
    "all", "bar", "bus", "car", "fan", "gas", "hot", "ice", "ion", "key",
    "lab", "law", "low", "new", "oil", "one", "out", "pan", "raw", "red",
    "run", "set", "six", "sun", "ten", "top", "two", "use", "way", "wet",
    "non", "sub", "pre", "pro", "bin", "can", "con", "fin", "nan", "pin",
    "sin", "tan", "tin", "win", "sin", "cos", "log", "exp", "abs", "sum",
    "val", "var", "num", "str", "int", "deg", "kel", "cal", "jou", "wat",
    "sec", "day", "mon", "age", "end", "mid", "not", "yes", "yet", "nor",
}

_COMPOSITE_CONTEXT_RE = re.compile(
    r"\b(composite|composites|hybrid|reinforced|reinforcement|matrix|blend|mixture)\b",
    re.IGNORECASE,
)
_COATED_CONTEXT_RE = re.compile(
    r"\b(coating|coatings|coated|film|layer|cladding|deposited)\b",
    re.IGNORECASE,
)
_ALLOY_CONTEXT_RE = re.compile(
    r"\b(alloy|alloys|superalloy|steel|iron|bronze|brass)\b",
    re.IGNORECASE,
)

# Unseen multi-element chemical formulas (e.g., NbC, La2Zr2O7, Fe3O4, GaN, CuCrZr)
_FORMULA_RE = re.compile(r"\b([A-Z][a-z]?\d*(?:[A-Z][a-z]?\d*)+)\b")
# Unseen alloy grades (e.g., Inconel 825, AA5083, AISI 321, Ti-6Al-2Sn-4Zr-2Mo)
_ALLOY_GRADE_RE = re.compile(
    r"\b((?:Inconel|Hastelloy|Monel|Waspaloy|Rene|Haynes|Stellite|AISI|ASTM|AA)\s*[A-Z]?\d[\w-]*|"
    r"Ti-\d+[A-Z][a-z]?(?:-\d+[A-Z][a-z]?)+)\b"
)


def _is_valid_formula(token):
    if token.lower() in _FORMULA_STOPLIST:
        return False
    if len(token) < 3 or len(token) > 16:
        return False
    # Reject all-caps words that don't have digits (likely acronyms unless <=4 chars & explicitly common)
    has_digit = any(ch.isdigit() for ch in token)
    has_lower = any(ch.islower() for ch in token)
    if not has_digit and not has_lower:
        return False
    parts = re.findall(r"([A-Z][a-z]?)(\d*)", token)
    if "".join(el + num for el, num in parts) != token:
        return False
    if len(parts) < 2:
        return False
    elements = [el for el, _ in parts]
    if not all(el in _ELEMENTS for el in elements):
        return False
    # Must contain at least two distinct elements, and cap runaway specimen codes (e.g. Zn2Mg0Cr1Cu1FP2)
    distinct = set(elements)
    if len(distinct) < 2 or len(parts) > 5 or len(token) > 12:
        return False
    # Reject all-uppercase two-element codes followed by a large integer (sample IDs like CO10, SF10, NO12)
    if not has_lower and len(parts) == 2:
        nums = [int(n) for _, n in parts if n]
        if any(n >= 10 for n in nums):
            return False
    # Reject "0" stoichiometry subscripts (e.g. Mg0)
    if any(n == "0" for _, n in parts):
        return False
    return True


def classify_sentence_form(sentence, default_form="unspecified"):
    """Classify whether a sentence describes composite, coated, alloy, or pure material."""
    if not sentence:
        return default_form
    if _COMPOSITE_CONTEXT_RE.search(sentence):
        return "composite"
    if _COATED_CONTEXT_RE.search(sentence):
        return "coated"
    if _ALLOY_CONTEXT_RE.search(sentence):
        return "alloy"
    return default_form


def material_search_names(name):
    """Return the candidate name and useful scientific synonyms."""
    key = name.strip().lower()
    if key in _CANONICAL_INFO:
        return list(dict.fromkeys([_CANONICAL_INFO[key]["canonical"], *_CANONICAL_INFO[key]["aliases"][:2]]))
    aliases = MATERIAL_ALIASES.get(key, [name.strip()])
    return list(dict.fromkeys(aliases))


def get_canonical_aliases(name):
    """Return all known aliases for a canonical material name."""
    key = str(name or "").strip().lower()
    if key in _CANONICAL_INFO:
        return list(_CANONICAL_INFO[key]["aliases"])
    if key in MATERIAL_ALIASES:
        return list(MATERIAL_ALIASES[key])
    # Also check if `name` itself is an alias of a canonical entry
    for info in _CANONICAL_INFO.values():
        if any(a.lower() == key for a in info["aliases"]):
            return list(info["aliases"])
    clean = str(name or "").strip()
    return [clean] if clean else []


def is_chemical_formula(name):
    """Check whether a material string looks like a simple chemical formula."""
    return bool(re.fullmatch(r"(?:[A-Z][a-z]?\d*){2,}", str(name or "").strip()))


_PROPERTY_UNIT_HINTS = {
    "Yield strength": "MPa",
    "Thermal conductivity": "W/mK",
    "Hardness": "HV",
    "Density": "g/cm3",
}


def build_queries(req):
    """Build literature search queries.

    In automatic discovery mode (no manual candidates), queries are constructed
    solely from engineering requirements with materials/unit focus so OpenAlex
    returns property-bearing scientific papers instead of unrelated design papers.
    """
    component = str(req.get("component") or "").strip()
    application = str(req.get("application") or "").strip()
    prop = str(req.get("property") or "Thermal conductivity").strip()
    unit_hint = _PROPERTY_UNIT_HINTS.get(prop, "")
    extra_props = req.get("required_properties") or [prop]
    temp = req.get("temperature_c")
    environment = str(req.get("environment") or "Not specified").strip()
    candidates = req.get("candidates") or []

    queries = []

    if not candidates:
        # Automatic discovery mode: combine property + unit hints with domain/component.
        if component:
            queries.append(f"{component} material {prop}".strip())
            if unit_hint:
                queries.append(f"{component} {prop} {unit_hint}".strip())
        if application and application.lower() != "general":
            queries.append(f"{application} structural alloy {prop} {unit_hint}".strip())
            queries.append(f"{application} material selection {prop}".strip())
        for p in extra_props:
            p_str = str(p).strip()
            if p_str and p_str != prop and component:
                queries.append(f"{component} materials {p_str}".strip())
        if temp is not None and temp >= 300:
            queries.append(f"{component} high temperature materials {prop}".strip())
        if environment and environment.lower() != "not specified":
            queries.append(f"{component} {environment.lower()} materials {prop}".strip())
        if not queries and application:
            queries.append(f"{application} materials {prop} {unit_hint}".strip())
    else:
        # Advanced Manual Comparison mode: expand each user-specified candidate.
        if component:
            queries.append(f"{component} {prop}")
        for material in candidates:
            for alias in material_search_names(material):
                queries.append(f"{alias} {prop}")
                queries.append(f"{alias} {prop} experimental measurement")

    return list(dict.fromkeys(q.strip() for q in queries if q.strip()))


def build_query_groups(req):
    """Return query breakdown per scope/candidate for UI inspection."""
    prop = req.get("property", "Thermal conductivity")
    component = req.get("component", "")
    candidates = req.get("candidates") or []

    groups = []
    if not candidates:
        discovery_queries = build_queries(req)
        groups.append({
            "scope": "Automatic Discovery",
            "candidate": component or req.get("application", "Engineering requirement"),
            "aliases": [req.get("application", "General"), *(req.get("required_properties") or [prop])],
            "queries": discovery_queries,
        })
        return groups

    groups.append({
        "scope": "Application",
        "candidate": component,
        "aliases": [component] if component else [],
        "queries": [f"{component} {prop}".strip()] if component else [],
    })
    for material in candidates:
        aliases = material_search_names(material)
        q_list = []
        for alias in aliases:
            q_list.append(f"{alias} {prop}")
            q_list.append(f"{alias} {prop} experimental measurement")
        groups.append({
            "scope": "Candidate (Manual)",
            "candidate": material,
            "aliases": aliases,
            "queries": list(dict.fromkeys(q_list)),
        })
    return groups


def _extract_mentions_from_text(text):
    """Extract normalized material mentions from a single text block using longest-match."""
    if not text:
        return []

    found = []
    occupied = []

    def _overlaps(start, end):
        return any(not (end <= s or start >= e) for s, e in occupied)

    # 1. Canonical scientific lexicon (longest alias first).
    for alias, canon, pattern in _ALIAS_PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if _overlaps(start, end):
                continue
            occupied.append((start, end))
            info = _CANONICAL_INFO[canon.lower()]
            found.append({
                "canonical": canon,
                "surface": match.group(0),
                "material_type": info["material_type"],
                "default_form": info["default_form"],
                "span": (start, end),
            })

    # 2. Unseen alloy grade designations (e.g., Inconel 825, AA5083, Ti-6Al-2Sn-4Zr-2Mo).
    for match in _ALLOY_GRADE_RE.finditer(text):
        start, end = match.span()
        if _overlaps(start, end):
            continue
        surface = match.group(0).strip()
        if len(surface) < 4:
            continue
        occupied.append((start, end))
        found.append({
            "canonical": surface,
            "surface": surface,
            "material_type": "metal/alloy",
            "default_form": "alloy",
            "span": (start, end),
        })

    # 3. Unseen chemical formulas (e.g., Fe3O4, La2Zr2O7, NbC, GaN).
    for match in _FORMULA_RE.finditer(text):
        start, end = match.span()
        if _overlaps(start, end):
            continue
        token = match.group(0)
        if not _is_valid_formula(token):
            continue
        occupied.append((start, end))
        found.append({
            "canonical": token,
            "surface": token,
            "material_type": "compound",
            "default_form": "pure",
            "span": (start, end),
        })

    return found


def discover_materials(papers, req=None, records=None, max_materials=20):
    """Discover, normalize, and deduplicate candidate materials strictly from retrieved literature.

    No material name is invented: every returned candidate must appear in at least
    one retrieved paper title/abstract (or matched JARVIS metadata record linked to a paper).
    """
    papers = papers or []
    records = records or []
    req = req or {}
    manual_set = {str(c).strip().lower() for c in (req.get("candidates") or []) if str(c).strip()}
    discovery_mode = req.get("discovery_mode") or ("manual" if manual_set else "auto")

    registry = {}  # canonical_lower -> entry dict

    def _register(canon, surface, mtype, default_form, paper_idx, paper, sentence_form, from_title=False):
        key = canon.lower()
        entry = registry.get(key)
        if entry is None:
            entry = {
                "name": canon,
                "aliases_found": [],
                "known_aliases": get_canonical_aliases(canon),
                "material_type": mtype,
                "forms_seen": [],
                "form_classification": default_form,
                "source_papers": [],
                "source_titles": [],
                "mention_count": 0,
                "pure_mentions": 0,
                "composite_or_coated_mentions": 0,
                "title_hits": 0,
                "is_formula": is_chemical_formula(canon),
                "discovery_source": "manual" if (discovery_mode == "manual" and key in manual_set) else "literature",
                "jarvis_record_count": 0,
                "aist_url": aist_reference(canon, req.get("property"))["url"],
            }
            registry[key] = entry

        if surface and surface not in entry["aliases_found"]:
            # Avoid case-only duplicates while preserving exact casing first seen
            if not any(a.lower() == surface.lower() for a in entry["aliases_found"]):
                entry["aliases_found"].append(surface)

        entry["mention_count"] += 1
        if from_title:
            entry["title_hits"] += 1

        if sentence_form in ("composite", "coated", "reinforced", "matrix", "blend"):
            entry["composite_or_coated_mentions"] += 1
        else:
            entry["pure_mentions"] += 1

        if sentence_form and sentence_form not in entry["forms_seen"]:
            entry["forms_seen"].append(sentence_form)

        if paper_idx is not None and paper_idx not in entry["source_papers"]:
            entry["source_papers"].append(paper_idx)
            entry["source_titles"].append({
                "paper": paper_idx,
                "title": paper.get("title") or "Untitled paper",
                "year": paper.get("year"),
                "doi": paper.get("doi"),
                "source_url": paper.get("source_url"),
                "crossref_verified": bool(paper.get("crossref_metadata")),
            })

    for paper_idx, paper in enumerate(papers):
        if not isinstance(paper, dict):
            continue
        title = str(paper.get("title") or "")
        abstract = str(paper.get("abstract") or "")

        # Scan title
        title_form = classify_sentence_form(title, "unspecified")
        for hit in _extract_mentions_from_text(title):
            s_form = title_form if title_form != "unspecified" else hit["default_form"]
            _register(
                hit["canonical"],
                hit["surface"],
                hit["material_type"],
                hit["default_form"],
                paper_idx,
                paper,
                s_form,
                from_title=True,
            )

        # Scan abstract sentence-by-sentence so composite context stays scoped accurately
        for sentence in re.split(r"(?<=[.!?])\s+", abstract):
            if not sentence.strip():
                continue
            for hit in _extract_mentions_from_text(sentence):
                s_form = classify_sentence_form(sentence, hit["default_form"])
                _register(
                    hit["canonical"],
                    hit["surface"],
                    hit["material_type"],
                    hit["default_form"],
                    paper_idx,
                    paper,
                    s_form,
                    from_title=False,
                )

    # Link any JARVIS records to matching discovered materials (never invent standalone records).
    for rec in records:
        if not isinstance(rec, dict):
            continue
        q_name = str(rec.get("query") or rec.get("formula") or "").strip().lower()
        if q_name in registry:
            registry[q_name]["jarvis_record_count"] += 1
            if registry[q_name]["discovery_source"] == "literature":
                registry[q_name]["discovery_source"] = "literature+jarvis"

    # Finalize entries: drop overly generic umbrella terms only if a more specific variant of same family exists
    discovered = []
    present_keys = set(registry.keys())
    skip_generic = set()
    if any(k in present_keys for k in ("ss316l", "ss316", "ss304l", "ss304")):
        skip_generic.add("stainless steel")
    if any(k in present_keys for k in ("ti-6al-4v", "tial")):
        skip_generic.add("titanium")
    if any(k in present_keys for k in ("al6061", "al7075", "alsi10mg", "al2024", "a356", "al2o3", "aln")):
        skip_generic.add("aluminum")
    if any(k in present_keys for k in ("az31", "az91", "mgo")):
        skip_generic.add("magnesium")
    if any(k in present_keys for k in ("inconel 718", "inconel 625", "inconel 600", "inconel 738")):
        skip_generic.add("nickel")

    for key, entry in registry.items():
        if key in skip_generic and entry["mention_count"] <= 1 and key not in manual_set:
            continue

        # Determine dominant form accurately
        if entry["pure_mentions"] > 0 and entry["composite_or_coated_mentions"] > 0:
            form_class = f"{entry['form_classification']} (also seen in composite/coated context)"
            composite_only = False
        elif entry["composite_or_coated_mentions"] > 0 and entry["pure_mentions"] == 0:
            form_class = "composite/coated"
            composite_only = True
        else:
            form_class = entry["form_classification"]
            composite_only = False

        discovered.append({
            "name": entry["name"],
            "aliases_found": entry["aliases_found"],
            "known_aliases": entry["known_aliases"],
            "material_type": entry["material_type"],
            "form_classification": form_class,
            "composite_only": composite_only,
            "source_papers": entry["source_papers"],
            "source_titles": entry["source_titles"],
            "paper_count": len(entry["source_papers"]),
            "mention_count": entry["mention_count"],
            "title_hits": entry["title_hits"],
            "is_formula": entry["is_formula"],
            "discovery_source": entry["discovery_source"],
            "jarvis_record_count": entry["jarvis_record_count"],
            "aist_url": entry["aist_url"],
        })

    # Sort deterministically: pure/literature multi-paper hits first, then mention count, then name.
    discovered.sort(
        key=lambda d: (
            1 if d["composite_only"] else 0,
            -d["paper_count"],
            -d["title_hits"],
            -d["mention_count"],
            d["name"].lower(),
        )
    )
    return discovered[:max_materials]


def retrieve_detailed(req, limit=10):
    """Retrieve papers, discover candidate materials automatically, and query metadata sources."""
    queries = build_queries(req)
    query_groups = build_query_groups(req)
    manual_candidates = list(req.get("candidates") or [])
    discovery_mode = req.get("discovery_mode") or ("manual" if manual_candidates else "auto")

    # Retrieve papers concurrently from OpenAlex (capture a copy of main thread's context per worker
    # so request-scoped error reporting works safely across threads).
    oa_contexts = [contextvars.copy_context() for _ in queries]
    with ThreadPoolExecutor(max_workers=5) as pool:
        batches = list(
            pool.map(
                lambda pair: pair[0].run(search_openalex, pair[1], limit=limit),
                zip(oa_contexts, queries),
            )
        )

    # Merge duplicate papers and record hit count per query.
    found = {}
    query_stats = []

    for query, batch in zip(queries, batches):
        new_added = 0
        for paper in batch:
            identity = (
                paper.get("openalex_id")
                or paper.get("doi")
                or paper.get("title")
            )
            if identity and identity not in found:
                paper = {**paper, "matched_queries": [query]}
                found[identity] = paper
                new_added += 1
            elif identity and identity in found:
                mq = found[identity].setdefault("matched_queries", [])
                if query not in mq:
                    mq.append(query)
        query_stats.append({
            "query": query,
            "returned": len(batch),
            "unique_added": new_added,
        })

    papers = list(found.values())[:40]

    # Verify publication metadata using Crossref (capture a copy of main thread's context per worker).
    dois = [paper.get("doi") for paper in papers]
    cr_contexts = [contextvars.copy_context() for _ in dois]
    with ThreadPoolExecutor(max_workers=5) as pool:
        metadata = list(
            pool.map(
                lambda pair: pair[0].run(crossref_lookup, pair[1]),
                zip(cr_contexts, dois),
            )
        )

    for paper, crossref_data in zip(papers, metadata):
        paper["crossref_metadata"] = crossref_data

    # Automatic material discovery from retrieved scientific papers (no fabrication).
    discovered_materials = discover_materials(papers, req, records=[])

    # Determine which material names to query in NIST JARVIS OPTIMADE.
    if discovery_mode == "manual" and manual_candidates:
        jarvis_targets = manual_candidates
    else:
        jarvis_targets = [d["name"] for d in discovered_materials if d.get("is_formula")][:6]

    records = []
    jarvis_queries = []

    for name in jarvis_targets:
        if is_chemical_formula(name):
            try:
                results = search_jarvis(name.strip(), limit=3)
                jarvis_queries.append({"candidate": name, "queried": True, "count": len(results)})
                for record in results:
                    records.append({
                        **record,
                        "query": name,
                    })
            except Exception:
                jarvis_queries.append({"candidate": name, "queried": True, "count": 0})
                continue
        else:
            jarvis_queries.append({
                "candidate": name,
                "queried": False,
                "count": 0,
                "reason": "Not a simple chemical formula; skipped OPTIMADE element query.",
            })

    # Re-link JARVIS record counts onto discovered materials without inventing new entries.
    if records:
        counts_by_mat = {}
        for r in records:
            q_key = str(r.get("query") or "").strip().lower()
            counts_by_mat[q_key] = counts_by_mat.get(q_key, 0) + 1
        for d in discovered_materials:
            cnt = counts_by_mat.get(d["name"].lower(), 0)
            if cnt > 0:
                d["jarvis_record_count"] = cnt
                d["discovery_source"] = "literature+jarvis"

    # Provide safe AIST TPDS reference links for discovered materials.
    aist_refs = [
        aist_reference(d["name"], req.get("property"))
        for d in discovered_materials[:10]
    ]

    meta = {
        "discovery_mode": discovery_mode,
        "discovery_method": "Literature-grounded canonical lexicon, alloy grade & chemical formula extraction",
        "discovered_materials": discovered_materials,
        "discovered_count": len(discovered_materials),
        "queries": queries,
        "query_groups": query_groups,
        "query_stats": query_stats,
        "total_queries": len(queries),
        "total_raw_hits": sum(item["returned"] for item in query_stats),
        "unique_papers": len(papers),
        "with_abstract": sum(1 for p in papers if p.get("abstract")),
        "crossref_confirmed": sum(1 for p in papers if p.get("crossref_metadata")),
        "open_access": sum(1 for p in papers if p.get("is_open_access")),
        "jarvis_records": len(records),
        "jarvis_queries": jarvis_queries,
        "aist_references": aist_refs,
    }

    return papers, records, meta


def retrieve(req, limit=10):
    """Retrieve papers and available computational material records."""
    papers, records, _ = retrieve_detailed(req, limit=limit)
    return papers, records
