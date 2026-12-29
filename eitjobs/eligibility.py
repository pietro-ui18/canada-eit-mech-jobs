"""Decide from a posting's own text whether it suits an engineer-in-training (EIT).

Three questions:

* Does it require a P.Eng (or a provincial equivalent)?   -> `licence`
* How many years of experience does it ask for (at least)?  -> `years_min`
* For a broad title such as "Project Engineer", does the posting actually
  want a mechanical engineer?                              -> "not mechanical"

These are text heuristics, not a verdict. They err toward keeping a posting
when the wording is unclear (and then label it "Check posting"), and toward
dropping it when the posting plainly says P.Eng. required.

`licence` is one of:
    eit        the posting says EITs are welcome (or the title says EIT)
    preferred  a P.Eng is mentioned only as an asset, a goal, or a supervisor
    mixed      it asks for a P.Eng in one place and welcomes EITs in another
    none       licensing is not mentioned
    required   it requires a P.Eng or equivalent (the posting is skipped)
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass

from .classify import normalize_title
from .config import rules

# --- Wording --------------------------------------------------------------

# A P.Eng, in the words a posting uses. "Professional engineers" in the plural is deliberately
# not here: "a team of professional engineers" is not a requirement.
STRONG_LICENCE = re.compile(r'''
    \bpeng\b
  | \bprofessional\s+engineer\b
  | \blicen[cs]ed\s+(?:professional\s+)?engineers?\b
  | \bregistered\s+(?:professional\s+)?engineer\b
  | \bengineers\s+(?:and|&)\s+geoscientists\b
  | \bassociation\s+of\s+professional\s+engineers\b
  | \bprofessional\s+engineers\s+(?:ontario|and\s+geoscientists)\b
  | \bordre\s+des\s+ing[ée]nieurs\b
''', re.IGNORECASE | re.VERBOSE)
# A regulator's name alone is not a requirement ("ensure compliance with APEGA standards" is a
# duty). It counts only beside a word about the candidate's registration.
REGULATOR = re.compile(r'\b(?:apega|apegs|egbc|apens|apenb|pegnl|pegpei|oiq|peo)\b(?!-)', re.IGNORECASE)
REGISTRATION = re.compile(r'\b(?:regist\w+|member\w*|licen[cs]\w+|eligib\w+|designation|good\s+standing|certif\w+|ability\s+to)\b',
                          re.IGNORECASE)
LICENCE = STRONG_LICENCE   # kept for callers that only want the unambiguous wording


def mentions_licence(seg: str) -> bool:
    return bool(STRONG_LICENCE.search(seg) or (REGULATOR.search(seg) and REGISTRATION.search(seg)))


# Engineer-in-training, by any of the names the provinces use ("Member-in-Training"
# in Alberta and Saskatchewan, "ingénieur junior" in Quebec).
EIT = re.compile(r'\beits?\b|\bengineers?[\s-]+in[\s-]+training\b|\bmembers?[\s-]+in[\s-]+training\b'
                 r'|\bing[ée]nieure?\s+junior\b', re.IGNORECASE)
NEGATED_EIT = re.compile(r"\b(?:not|no|never|neither|nor|cannot|isn.t|aren.t)\b[^.;]{0,50}?"
                         r"(?:\beits?\b|engineers?[\s-]+in[\s-]+training|members?[\s-]+in[\s-]+training)", re.IGNORECASE)

NOT_REQUIRED = re.compile(r"\bnot\s+(?:required|necessary|essential|mandatory)\b|\bno\s+\w+\s+(?:is\s+)?required\b"
                          r"|\bisn.t\s+required\b|\b(?:doesn.t|does\s+not)\s+require\b", re.IGNORECASE)
MUST = re.compile(r'\b(?:required|requires?|requirement|must|mandatory|essential|minimum|needs?\s+to|needed|necessary)\b',
                  re.IGNORECASE)
SOFT = re.compile(r'\b(?:prefer\w*|assets?|an\s+advantage|advantageous|beneficial|nice\s+to\s+have|bonus|ideal(?:ly)?'
                  r'|desirable|towards?|pursuing|pursue|path\s+to|obtain(?:ing)?'
                  r'|in\s+the\s+process\s+of|apply(?:ing)?\s+for|will\s+(?:support|sponsor|help|assist)|sponsor\w*'
                  r'|support\s+(?:you|your)|within\s+\d+\s+(?:months|years)|aspir\w+|intend\w*|goal\s+of)\b', re.IGNORECASE)
# The P.Eng is someone else: "work under the supervision of a P.Eng", "reports to a P.Eng".
SUPERVISOR = re.compile(r'(?:under\s+(?:the\s+)?(?:supervision|direction|guidance|mentorship|oversight)|supervised\s+by'
                        r'|mentored\s+by|guided\s+by|reports?\s+to|reporting\s+to|alongside|reviewed\s+by|stamped\s+by'
                        r'|signed[\s-]off\s+by|sealed\s+by)[^.;]{0,40}?(?:peng|professional\s+engineer|licen[cs]ed|registered)',
                        re.IGNORECASE)

# A posting that only asks for these in passing is not asking for the years.
SOFT_YEARS = re.compile(r'\b(?:prefer\w*|assets?|an\s+advantage|advantageous|beneficial|nice\s+to\s+have|bonus'
                        r'|ideal(?:ly)?|desirable)\b', re.IGNORECASE)

_WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}
_N = r'(\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)'
# "2 years", "2+ years", "2-3 years", "2 to 4 years", "1 year to less than 2 years".
# Not "4-year degree".
YEARS = re.compile(
    rf'\b{_N}\s*(?:\+|plus)?\s*(?:(?:years?|yrs?)?\s*(?:to|or|-|–|—)\s*(?:less\s+than\s+)?{_N}\s*\+?\s*)?(?:years?|yrs?)\b'
    r'(?![\s-]*(?:degree|diploma|program|programme|university|college|post-?secondary|bachelor|old|ago))',
    re.IGNORECASE)
# Job Bank's own structured line: "Experience: 3 years to less than 5 years."
STRUCTURED_YEARS = re.compile(r'\bExperience:\s*(\d{1,2})\s*years?\b', re.IGNORECASE)
STRUCTURED_NONE = re.compile(r'\bExperience:\s*(?:Experience\s+an\s+asset|\d+\s+to\s+less\s+than\s+\d+\s+months?'
                             r'|will\s+train|no\s+experience)', re.IGNORECASE)

# An EIT the posting is going to mentor or manage is not the person it is hiring.
MENTORED_EIT = re.compile(r'\b(?:mentor\w*|supervis\w*|manag\w*|guid\w*|coach\w*|review\w*|oversee\w*|oversight|direct\w*'
                          r'|develop\w*|support\w*|junior)\b[^.;]{0,50}?'
                          r'(?:\beits?\b|engineers?[\s-]+in[\s-]+training|members?[\s-]+in[\s-]+training)', re.IGNORECASE)
HIRED_EIT = re.compile(r'\b(?:as\s+an?|registered|registration|register|eligible|eligibility|ability\s+to|status|designation'
                       r'|ideal\s+for|open\s+to|welcome\w*|hiring|seeking|looking\s+for|candidates?|you\s+are|you.re)\b'
                       r'[^.;]{0,40}?(?:\beits?\b|engineers?[\s-]+in[\s-]+training|members?[\s-]+in[\s-]+training)',
                       re.IGNORECASE)

# Postings sometimes run sentences together ("...required.Registered with APEGA",
# "...APEGA.10+ years"), so a full stop straight before a capital or a digit also ends a
# segment, as do bullets and semicolons. A digit before the stop is left alone ("3.5 years").
_SPLIT = re.compile(r'[\n\r•·▪●;]+|\s\*+\s|(?<=[A-Za-z\)][.!?])(?=[A-Z0-9])|(?<=\d[.!?])(?=[A-Z])|(?<=[.!?])\s+')


# --- Text cleanup ---------------------------------------------------------

def clean(text: str | None) -> str:
    """Plain text: tags and entities gone, and 'P.Eng.' / 'E.I.T.' written as one word."""
    t = html.unescape(html.unescape(text or ''))   # some sources encode twice
    t = re.sub(r'<\s*(?:br|/p|/li|/ul|/ol|/div|/h\d|/tr)[^>]*>', '\n', t, flags=re.IGNORECASE)
    t = re.sub(r'<[^>]+>', ' ', t).replace('\u00a0', ' ')
    # Swallow the dot after the abbreviation unless a new sentence starts right after it.
    # (?i:...) makes only the abbreviation case-insensitive. The capital-letter test must stay
    # case-sensitive, or "P.Eng. is" would look like the start of a new sentence.
    t = re.sub(r'\b(?i:P\s?\.\s?Eng)\b(?:\.(?!\s*[A-Z]))?', 'PEng', t)
    t = re.sub(r'\b(?i:E\s?\.\s?I\s?\.\s?T)\b(?:\.(?!\s*[A-Z]))?', 'EIT', t)
    return re.sub(r'[ \t]+', ' ', t)


def segments(text: str) -> list[str]:
    return [s.strip() for s in _SPLIT.split(text) if s and s.strip()]


# --- The three checks -----------------------------------------------------

def licence_status(title: str, text: str | None) -> str:
    """'required', 'mixed', 'eit', 'preferred' or 'none' (see the module docstring)."""
    hard = soft = False
    eit = bool(EIT.search(normalize_title(title)))
    for seg in segments(clean(text)):
        has_licence, has_eit = mentions_licence(seg), EIT.search(seg)
        if has_eit and MENTORED_EIT.search(seg) and not HIRED_EIT.search(seg):
            has_eit = None             # "mentor engineers-in-training": the EIT is a report, not the hire
        if not (has_licence or has_eit):
            continue
        if has_eit:
            if NEGATED_EIT.search(seg):
                hard = True            # "this role is not for an engineer-in-training"
            else:
                eit = True
        elif NOT_REQUIRED.search(seg) or SUPERVISOR.search(seg):
            soft = True
        elif MUST.search(seg):
            hard = True
        elif SOFT.search(seg):
            soft = True
        else:
            hard = True                # a bare "P.Eng.", "registered with APEGA", "or eligible for registration"
    if hard and eit:
        return 'mixed'
    if hard:
        return 'required'
    if eit:
        return 'eit'
    return 'preferred' if soft else 'none'


def years_required(text: str | None) -> int | None:
    """The experience (in years) the posting asks for; None if it does not say.

    For a range ("2-3 years") this is the lower bound: that is the least the employer will take.
    When a posting asks for different things in different places, the largest figure counts."""
    text = clean(text)
    found: list[int] = []
    m = STRUCTURED_YEARS.search(text)
    if m:
        found.append(int(m.group(1)))
    elif STRUCTURED_NONE.search(text):
        found.append(0)
    for seg in segments(text):
        if not re.search(r'experience|exp[ée]rience', seg, re.IGNORECASE):
            continue
        if SOFT_YEARS.search(seg) and not MUST.search(seg):
            continue
        for y in YEARS.finditer(seg):
            if re.search(r'\b(?:past|last|since)\s*$', seg[:y.start()], re.IGNORECASE):
                continue               # "over the past 35 years", a company boast
            n = y.group(1).lower()
            n = _WORDS.get(n) or int(n)
            if n < 15:                 # 15 or more is a company's history, not a requirement
                found.append(n)
    return max(found) if found else None


@dataclass(frozen=True)
class Verdict:
    ok: bool
    reason: str | None
    licence: str
    years_min: int | None


def evaluate(job: dict) -> Verdict:
    """Is this posting one an EIT could apply to? `job` needs a title and a description."""
    r = rules()
    title, text = job['title'], job.get('description') or ''
    licence = licence_status(title, text)
    years = years_required(text)
    if licence == 'required':
        return Verdict(False, 'P.Eng required', licence, years)
    if years is not None and years > r.max_years:
        return Verdict(False, f'{years}+ years of experience', licence, years)
    t = normalize_title(title)
    # A title that says "EIT" is kept whatever the discipline wording in the posting: the point of
    # this list is roles open to EITs. Other disciplines were already dropped by title in classify().
    if EIT.search(t):
        return Verdict(True, None, licence, years)
    if not (r.friendly.search(t) or r.mechanical_title.search(t)) and not r.mechanical_text.search(clean(text)):
        return Verdict(False, 'does not mention mechanical', licence, years)
    return Verdict(True, None, licence, years)
