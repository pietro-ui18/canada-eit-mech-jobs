"""Write the job tables: a summary in README.md and one page per field in jobs/."""
from __future__ import annotations

import re
from collections import Counter
from datetime import date

from .classify import PROVINCES
from .config import ROOT, fields

README = ROOT / 'README.md'
JOBS_DIR = ROOT / 'jobs'
START, END = '<!-- JOBS:START -->', '<!-- JOBS:END -->'
README_ROWS = 15
EIT_PAGE = 'eit-welcome'

LICENCE_LABEL = {'eit': 'EIT welcome', 'preferred': 'P.Eng not required', 'mixed': 'Check posting'}


def _cell(text) -> str:
    return re.sub(r'\s+', ' ', str(text or '')).replace('|', '/').strip() or '–'


def _salary(job: dict) -> str:
    annual = job.get('annual_salary_min')
    if annual:
        return f'~${annual / 1000:.0f}k/yr'
    return _cell(job.get('salary_text'))


def _where(job: dict) -> str:
    place = ', '.join(p for p in (job.get('city'), job.get('province')) if p)
    work = job.get('work_location')
    return _cell(f'{place} ({work})' if work and work != 'on-site' else place)


def _licence(job: dict) -> str:
    return LICENCE_LABEL.get(job.get('licence'), 'Not stated')


def _experience(job: dict) -> str:
    years = job.get('years_min')
    if years is None:
        return '–'
    return 'Entry' if years == 0 else f'{years}+ yrs'


def _table(jobs: list[dict]) -> list[str]:
    rows = ['| Job | Employer | Location | Salary | Experience | Licence | Posted |',
            '| --- | --- | --- | --- | --- | --- | --- |']
    for j in jobs:
        rows.append(f"| [{_cell(j['title'])}]({j['url']}) | {_cell(j.get('employer'))} | {_where(j)} "
                    f"| {_salary(j)} | {_experience(j)} | {_licence(j)} | {_cell(j.get('posted'))} |")
    return rows


def _newest(jobs: list[dict]) -> list[dict]:
    return sorted(jobs, key=lambda j: (j.get('posted') or '', j['id']), reverse=True)


def _anchor(text: str) -> str:
    return re.sub(r'[^a-z0-9 -]', '', text.lower()).replace(' ', '-')


def page(title: str, jobs: list[dict], today: date) -> str:
    """One page of jobs, grouped by province, newest first."""
    lines = [f'# {title}', '',
             f'{len(jobs)} open postings, updated {today.isoformat()}. '
             'Grouped by province, newest first. [Back to all jobs](../README.md)', '']
    by_prov: dict[str, list[dict]] = {}
    for j in jobs:
        by_prov.setdefault(j.get('province') or '??', []).append(j)
    order = sorted(by_prov, key=lambda p: (-len(by_prov[p]), p))
    name = lambda p: PROVINCES.get(p, 'Various locations')
    lines.append(' · '.join(f'[{name(p)} ({len(by_prov[p])})](#{_anchor(name(p))})' for p in order))
    for p in order:
        lines += ['', f'## {name(p)}', ''] + _table(_newest(by_prov[p]))
    return '\n'.join(lines) + '\n'


def readme_section(all_fields, jobs: list[dict], today: date) -> str:
    if not jobs:
        return '\n'.join([START, '', 'No jobs yet. Run the **Update jobs** workflow (Actions tab) once to fill this in.',
                          '', END])
    by_field = {f.slug: [j for j in jobs if f.slug in j['fields']] for f in all_fields}
    eit = [j for j in jobs if j.get('licence') == 'eit']
    provinces = Counter(j.get('province') or '??' for j in jobs)
    lines = [START, '', f'**{len(jobs)} open postings** · {len(eit)} say EITs are welcome · updated {today.isoformat()}', '',
             '| Field | Open jobs | Full list |', '| --- | --- | --- |',
             f'| **Jobs that say EITs are welcome** | {len(eit)} | [jobs/{EIT_PAGE}.md](jobs/{EIT_PAGE}.md) |']
    for f in all_fields:
        lines.append(f'| {f.name} | {len(by_field[f.slug])} | [jobs/{f.slug}.md](jobs/{f.slug}.md) |')
    lines += ['', 'A job can sit in more than one field, so the fields add up to more than the total.', '',
              'By province: ' + ' · '.join(f'{PROVINCES.get(p, "Various locations")} {n}' for p, n in provinces.most_common())]
    for f in all_fields:
        mine = _newest(by_field[f.slug])
        lines += ['', f'### {f.name}', '']
        if not mine:
            lines.append('No open jobs in this field right now.')
            continue
        lines += _table(mine[:README_ROWS])
        lines += ['', f'[All {len(mine)} in this field →](jobs/{f.slug}.md)' if len(mine) > README_ROWS
                  else f'[Open this field on its own page →](jobs/{f.slug}.md)']
    lines += ['', END]
    return '\n'.join(lines)


def render_all(jobs: list[dict], today: date) -> None:
    """`jobs` are the postings that have been checked and are open to an EIT."""
    all_fields = fields()
    JOBS_DIR.mkdir(exist_ok=True)
    for f in all_fields:
        mine = [j for j in jobs if f.slug in j['fields']]
        (JOBS_DIR / f'{f.slug}.md').write_text(page(f'{f.name} jobs in Canada', mine, today), encoding='utf-8')
    (JOBS_DIR / f'{EIT_PAGE}.md').write_text(
        page('Jobs that say EITs are welcome', [j for j in jobs if j.get('licence') == 'eit'], today), encoding='utf-8')
    text = README.read_text(encoding='utf-8') if README.exists() else f'{START}\n{END}\n'
    section = readme_section(all_fields, jobs, today)
    if START in text and END in text:
        text = text[:text.index(START)] + section + text[text.index(END) + len(END):]
    else:
        text = text.rstrip() + '\n\n' + section + '\n'
    README.write_text(text, encoding='utf-8')
