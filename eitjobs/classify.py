"""Sort a job into fields by its title, and tag the skills it asks for.

The title steps here are cheap and run on every search result. What needs the
full posting (does it require a P.Eng? how many years?) is in eligibility.py.
"""
from __future__ import annotations

import re

from .config import fields, rules, skills

PROVINCES = {
    'AB': 'Alberta', 'BC': 'British Columbia', 'MB': 'Manitoba', 'NB': 'New Brunswick',
    'NL': 'Newfoundland and Labrador', 'NS': 'Nova Scotia', 'NT': 'Northwest Territories',
    'NU': 'Nunavut', 'ON': 'Ontario', 'PE': 'Prince Edward Island', 'QC': 'Quebec',
    'SK': 'Saskatchewan', 'YT': 'Yukon',
}

EIT_TITLE = re.compile(r'\beit\b|engineers?[\s-]+in[\s-]+training', re.IGNORECASE)

# Job Bank writes some titles backwards: "engineer, manufacturing" is a manufacturing engineer.
_BACKWARDS = re.compile(r'^(engineer|designer|specialist|analyst|technologist|technician)\s*,\s*(.+)$')


def normalize_title(title: str) -> str:
    t = re.sub(r'\s+', ' ', title).strip().lower()
    t = re.sub(r'\bp\s?\.\s?eng\b\.?', 'peng', t)
    t = re.sub(r'\be\s?\.\s?i\s?\.\s?t\b\.?', 'eit', t)
    return _BACKWARDS.sub(r'\2 \1', t)


def classify(title: str) -> list[str]:
    """Slugs of every field the title belongs to; [] if it is not a junior mechanical / EIT title."""
    r = rules()
    t = normalize_title(title)
    if r.exclude.search(t) or r.student.search(t) or r.senior.search(t):
        return []
    if r.level.search(t) and not EIT_TITLE.search(t):
        return []
    if r.other_disciplines.search(t) and not r.mechanical_title.search(t):
        return []
    return [f.slug for f in fields() if f.titles.search(t)]


def tag_skills(text: str) -> list[str]:
    if not text:
        return []
    return [s.label for s in skills() if s.pattern.search(text)]


HOURS_PER_YEAR = 52


def annual_salary(amount: float | None, unit: str | None, hours_per_week: float | None) -> int | None:
    """Turn a posted rate into an approximate annual figure in CAD."""
    if amount is None or not unit:
        return None
    unit = unit.upper()
    if unit.startswith('HOUR'):
        return round(amount * (hours_per_week or 37.5) * HOURS_PER_YEAR)
    if unit.startswith('WEEK'):
        return round(amount * HOURS_PER_YEAR)
    if unit.startswith('MONTH'):
        return round(amount * 12)
    if unit.startswith(('YEAR', 'ANNUAL')):
        return round(amount)
    return None


def hours_midpoint(text: str | None) -> float | None:
    """'30 to 40 hours per week' -> 35.0"""
    if not text:
        return None
    nums = [float(n) for n in re.findall(r'\d+(?:\.\d+)?', text)]
    if not nums:
        return None
    return sum(nums[:2]) / len(nums[:2])
