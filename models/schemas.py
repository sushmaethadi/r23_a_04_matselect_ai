"""Shared data-shape documentation for the prototype.

The agents currently exchange Python dictionaries so the first version stays
easy to understand. These shapes can later be formalized with Pydantic.
"""
REQUIREMENT_FIELDS = [
    "original_question", "application_domain", "component",
    "max_temperature_c", "min_yield_strength_mpa",
    "max_density_g_cm3", "corrosion_requirement", "cost_priority"
]
