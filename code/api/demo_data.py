"""Preset engineering scenarios and clearly labeled offline demo datasets.

All demo records are SIMULATED fixtures designed so every agent page
(including unit normalization, composite rejection, temperature checks, and
evidence verification auditing) works out of the box without API keys or
internet access. They are ALWAYS flagged as demo data in API responses.
"""

PRESETS = [
    {
        "id": "brake-disc",
        "name": "Automotive Brake Disc",
        "description": "Automatic discovery & high thermal conductivity screening at 500 °C.",
        "component": "Automotive brake disc",
        "application": "Automotive",
        "property": "Thermal conductivity",
        "threshold": 40.0,
        "temperature_c": 500.0,
        "environment": "Not specified",
        "max_density": 0.0,
        "discovery_mode": "auto",
        "candidates": [],
        "sample_manual_candidates": ["SiC", "Al2O3", "cast iron"],
        "weights": {"relevance": 30, "condition": 50, "completeness": 20},
    },
    {
        "id": "turbine-blade",
        "name": "Aerospace Structural Bracket",
        "description": "Automatic discovery & yield strength screening (GPa → MPa) at 25 °C.",
        "component": "Airframe structural bracket",
        "application": "Aerospace",
        "property": "Yield strength",
        "threshold": 450.0,
        "temperature_c": 25.0,
        "environment": "Not specified",
        "max_density": 0.0,
        "discovery_mode": "auto",
        "candidates": [],
        "sample_manual_candidates": ["Ti-6Al-4V", "Inconel 718", "Al6061"],
        "weights": {"relevance": 25, "condition": 55, "completeness": 20},
    },
    {
        "id": "ev-cold-plate",
        "name": "EV Battery Cold Plate",
        "description": "Automatic discovery & lightweight density screening (kg/m³ → g/cm³).",
        "component": "EV battery cooling plate",
        "application": "Energy",
        "property": "Density",
        "threshold": 3.5,
        "temperature_c": 0.0,
        "environment": "Not specified",
        "max_density": 0.0,
        "discovery_mode": "auto",
        "candidates": [],
        "sample_manual_candidates": ["Al6061", "SiC", "SS316L"],
        "weights": {"relevance": 30, "condition": 50, "completeness": 20},
    },
    {
        "id": "wear-die",
        "name": "Industrial Forming Die",
        "description": "Automatic discovery & hardness screening in corrosive environment.",
        "component": "Industrial forming die",
        "application": "Manufacturing",
        "property": "Hardness",
        "threshold": 350.0,
        "temperature_c": 20.0,
        "environment": "Corrosive",
        "max_density": 0.0,
        "discovery_mode": "auto",
        "candidates": [],
        "sample_manual_candidates": ["SiC", "Al2O3", "SS316L"],
        "weights": {"relevance": 30, "condition": 50, "completeness": 20},
    },
]


_DEMO_FIXTURES = {
    "Thermal conductivity": {
        "papers": [
            {
                "title": "[DEMO] High-Temperature Thermal Transport in Sintered Silicon Carbide",
                "authors": ["A. Demo", "B. Researcher"],
                "year": 2024,
                "doi": "https://doi.org/10.0000/demo-sic-tc-2024",
                "openalex_id": "https://openalex.org/W_DEMO_001",
                "is_open_access": True,
                "fulltext_available": True,
                "source_url": "https://doi.org/10.0000/demo-sic-tc-2024",
                "crossref_metadata": {"publisher": "Demo Materials Press", "journal": "Simulated Ceramics Journal", "doi": "10.0000/demo-sic-tc-2024"},
                "matched_queries": ["Automotive brake disc Thermal conductivity", "SiC Thermal conductivity experimental measurement"],
                "abstract": (
                    "Silicon carbide ceramics are widely investigated for high-temperature braking systems. "
                    "The measured thermal conductivity of SiC was 68.5 W/mK at 500 °C. "
                    "At elevated temperature of 800 °C, the thermal conductivity of SiC decreased to 44 W/(m·K)."
                ),
            },
            {
                "title": "[DEMO] Thermophysical Characterization of Sintered Alumina",
                "authors": ["C. Example", "D. Engineer"],
                "year": 2023,
                "doi": "https://doi.org/10.0000/demo-al2o3-tc-2023",
                "openalex_id": "https://openalex.org/W_DEMO_002",
                "is_open_access": True,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-al2o3-tc-2023",
                "crossref_metadata": {"publisher": "Demo Ceramics Society", "journal": "Simulated Oxide Reviews", "doi": "10.0000/demo-al2o3-tc-2023"},
                "matched_queries": ["Al2O3 Thermal conductivity", "alumina Thermal conductivity experimental measurement"],
                "abstract": (
                    "Dense alumina specimens were tested using laser flash analysis. "
                    "The thermal conductivity of Al2O3 was 12.4 W/mK at 500 °C. "
                    "Room-temperature tests showed thermal conductivity of Al2O3 reached 30 W/mK at 25 °C."
                ),
            },
            {
                "title": "[DEMO] Cast Iron Brake Rotor Heat Dissipation Study",
                "authors": ["E. Foundry", "F. Analyst"],
                "year": 2022,
                "doi": "https://doi.org/10.0000/demo-ci-tc-2022",
                "openalex_id": "https://openalex.org/W_DEMO_003",
                "is_open_access": False,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-ci-tc-2022",
                "crossref_metadata": None,
                "matched_queries": ["cast iron Thermal conductivity", "gray cast iron Thermal conductivity"],
                "abstract": (
                    "Conventional automotive rotors commonly use flake graphite microstructures. "
                    "The thermal conductivity of cast iron was 46.2 W/mK at 200 °C. "
                    "No 500 °C measurement was reported in this abstract."
                ),
            },
            {
                "title": "[DEMO] SiC/Cast Iron Composite Rotor Thermal Properties",
                "authors": ["G. Hybrid", "H. Lab"],
                "year": 2025,
                "doi": "https://doi.org/10.0000/demo-comp-2025",
                "openalex_id": "https://openalex.org/W_DEMO_004",
                "is_open_access": True,
                "fulltext_available": True,
                "source_url": "https://doi.org/10.0000/demo-comp-2025",
                "crossref_metadata": {"publisher": "Demo Composites Ltd", "journal": "Simulated MMC Letters", "doi": "10.0000/demo-comp-2025"},
                "matched_queries": ["Automotive brake disc Thermal conductivity"],
                "abstract": (
                    "The thermal conductivity of the SiC/gray cast iron composite was 58.0 W/mK at 500 °C. "
                    "This hybrid matrix improves wear stability during repeated stops."
                ),
            },
            {
                "title": "[DEMO] Overview of Automotive Disc Braking Materials (No Abstract Data)",
                "authors": ["I. Reviewer"],
                "year": 2021,
                "doi": "https://doi.org/10.0000/demo-review-2021",
                "openalex_id": "https://openalex.org/W_DEMO_005",
                "is_open_access": True,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-review-2021",
                "crossref_metadata": None,
                "matched_queries": ["Automotive brake disc Thermal conductivity"],
                "abstract": None,
            },
        ],
        "records": [
            {
                "material_id": "JVASP-DEMO-107",
                "formula": "SiC",
                "elements": ["Si", "C"],
                "source": "NIST JARVIS (DEMO FIXTURE)",
                "property_type": "Computational structure metadata",
                "source_url": "https://jarvis.nist.gov/jarvisdft/",
                "density": None,
                "query": "SiC",
                "note": "Simulated structure/composition metadata only; no experimental property inferred.",
            },
            {
                "material_id": "JVASP-DEMO-032",
                "formula": "Al2O3",
                "elements": ["Al", "O"],
                "source": "NIST JARVIS (DEMO FIXTURE)",
                "property_type": "Computational structure metadata",
                "source_url": "https://jarvis.nist.gov/jarvisdft/",
                "density": None,
                "query": "Al2O3",
                "note": "Simulated structure/composition metadata only; no experimental property inferred.",
            },
        ],
        "simulated_bad_claims": [
            {
                "paper": 3,
                "material": "SiC",
                "value": 58.0,
                "unit": "W/mK",
                "temperature_c": 500.0,
                "excerpt": "The thermal conductivity of the SiC/gray cast iron composite was 58.0 W/mK at 500 °C.",
                "method": "Demo adversarial claim (composite)",
            },
            {
                "paper": 0,
                "material": "SiC",
                "value": 999.0,
                "unit": "W/mK",
                "temperature_c": 500.0,
                "excerpt": "The measured thermal conductivity of SiC was 68.5 W/mK at 500 °C.",
                "method": "Demo adversarial claim (hallucinated value)",
            },
        ],
        "extra_unvalidated_unit_claims": [
            {
                "paper": 0,
                "material": "SiC",
                "value": 68.5,
                "unit": "BTU/(hr·ft·°F)",
                "temperature_c": 500.0,
                "excerpt": "The measured thermal conductivity of SiC was 68.5 W/mK at 500 °C.",
                "method": "Demo adversarial claim (unsupported unit)",
            }
        ],
    },
    "Yield strength": {
        "papers": [
            {
                "title": "[DEMO] Tensile Yield Strength of Wrought Ti-6Al-4V at Ambient Temperature",
                "authors": ["A. Aero", "B. Struct"],
                "year": 2024,
                "doi": "https://doi.org/10.0000/demo-ti64-ys-2024",
                "openalex_id": "https://openalex.org/W_DEMO_101",
                "is_open_access": True,
                "fulltext_available": True,
                "source_url": "https://doi.org/10.0000/demo-ti64-ys-2024",
                "crossref_metadata": {"publisher": "Demo Aero Press", "journal": "Simulated Alloys", "doi": "10.0000/demo-ti64-ys-2024"},
                "matched_queries": ["Airframe structural bracket Yield strength", "Ti-6Al-4V Yield strength"],
                "abstract": (
                    "Wrought Ti-6Al-4V coupons were evaluated under uniaxial tension. "
                    "The yield strength of Ti-6Al-4V was 0.88 GPa at 25 °C."
                ),
            },
            {
                "title": "[DEMO] Precipitation-Hardened Inconel 718 Mechanical Properties",
                "authors": ["C. Superalloy"],
                "year": 2023,
                "doi": "https://doi.org/10.0000/demo-in718-ys-2023",
                "openalex_id": "https://openalex.org/W_DEMO_102",
                "is_open_access": True,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-in718-ys-2023",
                "crossref_metadata": {"publisher": "Demo Metallurgy", "journal": "Simulated High-Temp Metals", "doi": "10.0000/demo-in718-ys-2023"},
                "matched_queries": ["Inconel 718 Yield strength"],
                "abstract": (
                    "Aged nickel superalloy bars demonstrated strong load capability. "
                    "The yield strength of Inconel 718 was 1030 MPa at 25 °C."
                ),
            },
            {
                "title": "[DEMO] Structural Evaluation of Al6061-T6 Brackets",
                "authors": ["D. Lightalloy"],
                "year": 2022,
                "doi": "https://doi.org/10.0000/demo-al6061-ys-2022",
                "openalex_id": "https://openalex.org/W_DEMO_103",
                "is_open_access": False,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-al6061-ys-2022",
                "crossref_metadata": None,
                "matched_queries": ["Al6061 Yield strength"],
                "abstract": (
                    "Aluminum brackets offer low mass for secondary mounts. "
                    "The yield strength of Al6061 was 276 MPa at 25 °C."
                ),
            },
        ],
        "records": [],
        "simulated_bad_claims": [
            {
                "paper": 0,
                "material": "Ti-6Al-4V",
                "value": 1.4,
                "unit": "GPa",
                "temperature_c": 25.0,
                "excerpt": "Invented sentence not present in source abstract.",
                "method": "Demo adversarial claim (missing excerpt)",
            }
        ],
        "extra_unvalidated_unit_claims": [],
    },
    "Density": {
        "papers": [
            {
                "title": "[DEMO] Density Measurements of Al6061 Cooling Plate Alloy",
                "authors": ["A. Thermal"],
                "year": 2024,
                "doi": "https://doi.org/10.0000/demo-al6061-den-2024",
                "openalex_id": "https://openalex.org/W_DEMO_201",
                "is_open_access": True,
                "fulltext_available": True,
                "source_url": "https://doi.org/10.0000/demo-al6061-den-2024",
                "crossref_metadata": {"publisher": "Demo Energy Press", "journal": "Simulated EV Materials", "doi": "10.0000/demo-al6061-den-2024"},
                "matched_queries": ["EV battery cooling plate Density", "Al6061 Density"],
                "abstract": (
                    "Cold plates require low mass and good fabricability. "
                    "The density of Al6061 was 2700 kg/m³."
                ),
            },
            {
                "title": "[DEMO] Bulk Density of Pressureless-Sintered SiC",
                "authors": ["B. Ceramic"],
                "year": 2023,
                "doi": "https://doi.org/10.0000/demo-sic-den-2023",
                "openalex_id": "https://openalex.org/W_DEMO_202",
                "is_open_access": True,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-sic-den-2023",
                "crossref_metadata": {"publisher": "Demo Ceramics", "journal": "Simulated Ceramics", "doi": "10.0000/demo-sic-den-2023"},
                "matched_queries": ["SiC Density"],
                "abstract": (
                    "Sintered carbide discs exhibited low porosity. "
                    "The density of SiC was 3.21 g/cm³."
                ),
            },
            {
                "title": "[DEMO] Density of Austenitic Stainless Steel SS316L",
                "authors": ["C. Steel"],
                "year": 2022,
                "doi": "https://doi.org/10.0000/demo-316l-den-2022",
                "openalex_id": "https://openalex.org/W_DEMO_203",
                "is_open_access": False,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-316l-den-2022",
                "crossref_metadata": None,
                "matched_queries": ["SS316L Density"],
                "abstract": (
                    "Corrosion-resistant plates are heavier than aluminum alloys. "
                    "The density of SS316L was 8.0 g/cm³."
                ),
            },
        ],
        "records": [
            {
                "material_id": "JVASP-DEMO-107",
                "formula": "SiC",
                "elements": ["Si", "C"],
                "source": "NIST JARVIS (DEMO FIXTURE)",
                "property_type": "Computational structure metadata",
                "source_url": "https://jarvis.nist.gov/jarvisdft/",
                "density": None,
                "query": "SiC",
                "note": "Simulated structure record only; no experimental density inferred.",
            }
        ],
        "simulated_bad_claims": [
            {
                "paper": 1,
                "material": "Al6061",
                "value": 3.21,
                "unit": "g/cm³",
                "temperature_c": None,
                "excerpt": "The density of SiC was 3.21 g/cm³.",
                "method": "Demo adversarial claim (wrong material)",
            }
        ],
        "extra_unvalidated_unit_claims": [],
    },
    "Hardness": {
        "papers": [
            {
                "title": "[DEMO] Vickers Hardness of Dense SiC",
                "authors": ["A. Tribology"],
                "year": 2024,
                "doi": "https://doi.org/10.0000/demo-sic-hv-2024",
                "openalex_id": "https://openalex.org/W_DEMO_301",
                "is_open_access": True,
                "fulltext_available": True,
                "source_url": "https://doi.org/10.0000/demo-sic-hv-2024",
                "crossref_metadata": {"publisher": "Demo Wear Press", "journal": "Simulated Tribology", "doi": "10.0000/demo-sic-hv-2024"},
                "matched_queries": ["Industrial forming die Hardness", "SiC Hardness"],
                "abstract": (
                    "Ceramic tooling resists abrasive wear. "
                    "The Vickers hardness of SiC was 2500 HV at 20 °C."
                ),
            },
            {
                "title": "[DEMO] Vickers Hardness of Sintered Al2O3",
                "authors": ["B. Oxide"],
                "year": 2023,
                "doi": "https://doi.org/10.0000/demo-al2o3-hv-2023",
                "openalex_id": "https://openalex.org/W_DEMO_302",
                "is_open_access": True,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-al2o3-hv-2023",
                "crossref_metadata": {"publisher": "Demo Ceramics", "journal": "Simulated Ceramics", "doi": "10.0000/demo-al2o3-hv-2023"},
                "matched_queries": ["Al2O3 Hardness"],
                "abstract": (
                    "Alumina tooling provides strong indentation resistance. "
                    "The hardness of Al2O3 was 1500 HV at 20 °C."
                ),
            },
            {
                "title": "[DEMO] Surface Hardness of Annealed SS316L",
                "authors": ["C. Steel"],
                "year": 2022,
                "doi": "https://doi.org/10.0000/demo-316l-hv-2022",
                "openalex_id": "https://openalex.org/W_DEMO_303",
                "is_open_access": False,
                "fulltext_available": False,
                "source_url": "https://doi.org/10.0000/demo-316l-hv-2022",
                "crossref_metadata": None,
                "matched_queries": ["SS316L Hardness"],
                "abstract": (
                    "Annealed austenitic stainless steel is softer than ceramic die inserts. "
                    "The hardness of SS316L was 190 HV at 20 °C."
                ),
            },
        ],
        "records": [],
        "simulated_bad_claims": [
            {
                "paper": 0,
                "material": "SiC",
                "value": 2500.0,
                "unit": "HV",
                "temperature_c": 20.0,
                "excerpt": "A hard SiC coating on steel gave 2500 HV.",
                "method": "Demo adversarial claim (coating/composite)",
            }
        ],
        "extra_unvalidated_unit_claims": [],
    },
}


def get_demo_literature(req):
    """Return clearly labeled demo papers, records, and metadata for the requested property."""
    prop = req.get("property", "Thermal conductivity")
    fixture = _DEMO_FIXTURES.get(prop, _DEMO_FIXTURES["Thermal conductivity"])
    papers = [dict(p) for p in fixture["papers"]]
    records = [dict(r) for r in fixture["records"]]
    bad_claims = [dict(c) for c in fixture.get("simulated_bad_claims", [])]
    extra_unit = [dict(c) for c in fixture.get("extra_unvalidated_unit_claims", [])]

    return papers, records, bad_claims, extra_unit
