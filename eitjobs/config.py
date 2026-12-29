"""Load the field, level and skill definitions from config/*.toml."""
from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / 'config'


@dataclass(frozen=True)
class Field:
    slug: str
    name: str
    titles: re.Pattern
    keywords: tuple[str, ...]


@dataclass(frozen=True)
class Skill:
    label: str
    group: str
    pattern: re.Pattern


@dataclass(frozen=True)
class Rules:
    """The title and level filters from fields.toml, each compiled to one pattern."""
    exclude: re.Pattern            # not an engineering job for an EIT at all
    other_disciplines: re.Pattern  # the title names another discipline
    senior: re.Pattern             # never junior
    level: re.Pattern              # a rung or a licence in the title (skipped unless it says EIT)
    student: re.Pattern            # interns, co-ops, students
    mechanical_title: re.Pattern   # the title names mechanical work outright
    friendly: re.Pattern           # the title is mechanical in practice
    mechanical_text: re.Pattern    # a posting "mentions mechanical"
    max_years: int


def _any(patterns: list[str]) -> re.Pattern:
    return re.compile('|'.join(f'(?:{p})' for p in patterns), re.IGNORECASE)


def _toml(name: str) -> dict:
    return tomllib.loads((CONFIG / name).read_text(encoding='utf-8'))


@lru_cache
def fields() -> tuple[Field, ...]:
    data = _toml('fields.toml')
    return tuple(Field(f['slug'], f['name'], _any(f['titles']), tuple(f['keywords'])) for f in data['field'])


@lru_cache
def rules() -> Rules:
    data = _toml('fields.toml')
    return Rules(
        exclude=_any(data['exclude']['titles']),
        other_disciplines=_any(data['exclude']['other_disciplines']),
        senior=_any(data['level']['senior_titles']),
        level=_any(data['level']['level_titles']),
        student=_any(data['level']['student_titles']),
        mechanical_title=_any(data['mechanical']['title']),
        friendly=_any(data['mechanical']['friendly']),
        mechanical_text=_any(data['mechanical']['text']),
        max_years=int(data['level']['max_years']),
    )


@lru_cache
def skills() -> tuple[Skill, ...]:
    out = []
    for group, entries in _toml('skills.toml').items():
        for label, patterns in entries.items():
            # Word boundaries keep "sap" from matching "sapling", "dfm" from "dfmea".
            pattern = re.compile(r'(?<![\w-])(?:' + '|'.join(patterns) + r')(?![\w-])', re.IGNORECASE)
            out.append(Skill(label, group, pattern))
    return tuple(out)
