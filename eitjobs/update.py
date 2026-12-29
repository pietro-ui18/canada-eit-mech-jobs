"""Daily update: search every source, keep junior mechanical / EIT titles, read each
new posting, drop the ones that require a P.Eng or too much experience, drop the
closed ones, and write data/ and the README tables.

    python -m eitjobs.update                 # full run (what the GitHub Action does)
    python -m eitjobs.update --max-details 20 --keywords 2   # quick local test
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date, timedelta

from . import employers, jobbank
from .classify import annual_salary, classify, hours_midpoint, tag_skills
from .config import ROOT, fields
from .eligibility import evaluate
from .render import render_all

DATA = ROOT / 'data'
JOBS_JSON = DATA / 'jobs.json'
SKIPPED_JSON = DATA / 'skipped.json'
JOBS_CSV = DATA / 'jobs.csv'
STALE_AFTER_DAYS = 3        # not seen in any search for this long -> assume closed
MAX_AGE_DAYS = 60           # never keep a posting older than this
DESCRIPTION_LIMIT = 6000
# A skipped posting is remembered by a short record, so that it is not read again tomorrow.
SKIPPED_KEYS = ('id', 'title', 'employer', 'url', 'source', 'posted', 'first_seen', 'last_seen', 'skip', 'description')


def load() -> dict[str, dict]:
    jobs: dict[str, dict] = {}
    for path in (JOBS_JSON, SKIPPED_JSON):
        if path.exists():
            jobs.update({j['id']: j for j in json.loads(path.read_text(encoding='utf-8'))['jobs']})
    return jobs


def _newest_first(jobs) -> list[dict]:
    return sorted(jobs, key=lambda j: (j.get('posted') or '', j['id']), reverse=True)


def save(jobs: dict[str, dict], today: date) -> list[dict]:
    """Write data/. Returns the postings that have been checked and are open to an EIT."""
    DATA.mkdir(exist_ok=True)
    kept = _newest_first(j for j in jobs.values() if not j.get('skip'))
    skipped = _newest_first(j for j in jobs.values() if j.get('skip'))
    checked = [j for j in kept if 'licence' in j]   # the rest are waiting for their posting to be read
    payload = {'updated': today.isoformat(), 'count': len(checked),
               'fields': {f.slug: f.name for f in fields()}, 'jobs': kept}
    JOBS_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    SKIPPED_JSON.write_text(json.dumps(
        {'updated': today.isoformat(), 'count': len(skipped),
         'jobs': [{k: j[k] for k in SKIPPED_KEYS if k in j} for j in skipped]},
        ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    columns = ['id', 'title', 'employer', 'city', 'province', 'work_location', 'fields', 'licence', 'years_min',
               'salary_text', 'annual_salary_min', 'posted', 'expires', 'skills', 'url']
    with JOBS_CSV.open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, columns, extrasaction='ignore')
        w.writeheader()
        for j in checked:
            w.writerow({**j, 'fields': ';'.join(j['fields']), 'skills': ';'.join(j.get('skills', []))})
    return checked


def collect(keyword_limit: int | None, max_pages: int, log, today: date,
            with_employers: bool = True) -> tuple[dict[str, dict], set[str]]:
    """Run every search. Returns the postings with a fitting title and the sources that failed."""
    found: dict[str, dict] = {}
    failed: set[str] = set()
    keywords = sorted({k for f in fields() for k in f.keywords})
    if keyword_limit:
        keywords = keywords[:keyword_limit]
    for i, kw in enumerate(keywords, 1):
        try:
            results = jobbank.search(kw, max_pages=max_pages)
        except Exception as err:  # keep going; one failed search must not stop the run
            failed.add('Job Bank')
            log(f'  ! search "{kw}" failed: {err}')
            continue
        kept = 0
        for job in results:
            slugs = classify(job['title'])
            if slugs and job['id'] not in found:
                job['fields'] = slugs
                found[job['id']] = job
                kept += 1
        log(f'  [{i}/{len(keywords)}] {kw}: {len(results)} results, {kept} new with a fitting title')

    for emp in (employers.employers() if with_employers else []):
        list_jobs, _ = employers.SYSTEMS[emp['system']]
        try:
            results = list_jobs(emp, today)
        except Exception as err:
            failed.add(emp['name'])
            log(f'  ! {emp["name"]} failed: {err}')
            continue
        kept = 0
        for job in results:
            slugs = classify(job['title'])
            if slugs and job['id'] not in found:
                found[job['id']] = {**job, 'fields': slugs, 'system': emp['system']}
                kept += 1
        log(f'  {emp["name"]}: {len(results)} postings in Canada, {kept} with a fitting title')
    return found, failed


def details(job: dict) -> dict:
    system = job.get('system')
    if system in employers.SYSTEMS:
        return employers.SYSTEMS[system][1](job)
    return jobbank.details(job)


def check(job: dict, text: str) -> None:
    """Judge a posting from its full text: P.Eng required? too many years? Skipped ones keep only a short record."""
    verdict = evaluate({**job, 'description': text})
    job['licence'], job['years_min'] = verdict.licence, verdict.years_min
    if verdict.ok:
        job.pop('skip', None)
        job['description'] = text[:DESCRIPTION_LIMIT]
    else:
        job['skip'] = verdict.reason
        job['description'] = ''


def run(max_details: int, keyword_limit: int | None, max_pages: int, today: date | None = None,
        with_employers: bool = True) -> int:
    today = today or date.today()
    log = lambda msg: print(msg, flush=True)
    jobs = load()
    log(f'Loaded {len(jobs)} existing postings')

    found, failed = collect(keyword_limit, max_pages, log, today, with_employers)
    for jid, job in found.items():
        if jid in jobs:
            jobs[jid].update(last_seen=today.isoformat(), fields=job['fields'],
                            **{k: v for k, v in job.items() if k in ('api_url', 'system')})
        else:
            jobs[jid] = {**job, 'first_seen': today.isoformat(), 'last_seen': today.isoformat()}

    # Read the postings that have not been read yet, newest first.
    pending = [j for j in jobs.values() if 'description' not in j]
    # Employer postings first: there are few of them and Job Bank rarely has them.
    pending.sort(key=lambda j: (j.get('system') is not None, j.get('posted') or ''), reverse=True)
    for n, job in enumerate(pending[:max_details], 1):
        try:
            d = details(job)
        except Exception as err:
            if getattr(err, 'code', None) in (404, 410):  # the posting has been taken down
                job['expires'] = (today - timedelta(days=1)).isoformat()
                job['description'] = ''
                continue
            log(f'  ! details {job["id"]} failed: {err}')
            continue
        text = d.pop('description') or ''
        job.update({k: v for k, v in d.items() if v is not None})
        job['skills'] = tag_skills(f"{job['title']}. {text}")
        job['annual_salary_min'] = annual_salary(job.get('salary_min'), job.get('salary_unit'),
                                                 hours_midpoint(job.get('hours')))
        check(job, text)
        if n % 25 == 0:
            log(f'  details {n}/{min(len(pending), max_details)}')
    log(f'Read {min(len(pending), max_details)} of {len(pending)} unread postings')

    # A posting kept from before the eligibility check existed has text but no verdict yet.
    for job in jobs.values():
        if 'description' in job and 'licence' not in job and not job.get('skip'):
            check(job, job['description'])

    # Drop closed postings. Only trust "not seen lately" for sources whose searches all worked.
    before = len(jobs)
    cutoff_seen = (today - timedelta(days=STALE_AFTER_DAYS)).isoformat()
    cutoff_age = (today - timedelta(days=MAX_AGE_DAYS)).isoformat()
    for jid in list(jobs):
        j = jobs[jid]
        expired = j.get('expires') and j['expires'] < today.isoformat()
        too_old = (j.get('posted') or j['first_seen']) < cutoff_age
        unseen = j.get('source') not in failed and j['last_seen'] < cutoff_seen
        if expired or too_old or unseen:
            del jobs[jid]
    log(f'Removed {before - len(jobs)} closed postings')

    checked = save(jobs, today)
    skipped = sum(1 for j in jobs.values() if j.get('skip'))
    log(f'{len(checked)} open to an EIT; {skipped} skipped (P.Eng required, too much experience, or not mechanical)')
    render_all(checked, today)
    # A partial run still publishes what it found; only a run where nothing worked fails.
    return 0 if found else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--max-details', type=int, default=500, help='posting pages to read this run (5 s each)')
    ap.add_argument('--keywords', type=int, default=None, help='only run the first N searches (for testing)')
    ap.add_argument('--max-pages', type=int, default=12, help='result pages per search (25 postings each)')
    ap.add_argument('--no-employers', action='store_true', help='skip the employer career sites')
    args = ap.parse_args(argv)
    return run(args.max_details, args.keywords, args.max_pages, with_employers=not args.no_employers)


if __name__ == '__main__':
    sys.exit(main())
