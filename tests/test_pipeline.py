"""The scrapers, the check step and the README writer, run against saved pages with no network."""
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from eitjobs import jobbank, render, update

FIXTURES = Path(__file__).parent / 'fixtures'
TODAY = date(2026, 12, 21)


def job(**kw):
    base = {'id': 'x1', 'title': 'Mechanical Engineer', 'employer': 'Acme', 'city': 'Edmonton', 'province': 'AB',
            'url': 'https://example.com/1', 'source': 'Job Bank', 'posted': '2026-12-18', 'fields': ['mechanical-general'],
            'first_seen': '2026-12-18', 'last_seen': '2026-12-21'}
    return {**base, **kw}


class ScraperFixtureTest(unittest.TestCase):
    def test_search_page_parses(self):
        found = jobbank.parse_results((FIXTURES / 'search_sample.html').read_text(encoding='utf-8'))
        self.assertGreater(len(found), 5)
        self.assertTrue(all(j['id'].startswith('jobbank-') and j['url'] for j in found))

    def test_posting_page_parses(self):
        posting = jobbank.parse_posting((FIXTURES / 'posting_sample.html').read_text(encoding='utf-8'))
        self.assertTrue(posting['description'])
        self.assertEqual(posting['salary_unit'], 'HOUR')


class CheckStepTest(unittest.TestCase):
    def test_a_posting_that_requires_a_peng_keeps_only_a_short_record(self):
        j = job()
        update.check(j, 'Registered as a Professional Engineer with APEGA required.')
        self.assertEqual(j['skip'], 'P.Eng required')
        self.assertEqual(j['description'], '')

    def test_an_open_posting_keeps_its_text(self):
        j = job()
        update.check(j, 'Design pumps. EITs welcome. 1 year of experience.')
        self.assertNotIn('skip', j)
        self.assertEqual((j['licence'], j['years_min']), ('eit', 1))
        self.assertIn('Design pumps', j['description'])


class RenderTest(unittest.TestCase):
    def test_readme_and_pages(self):
        jobs = [job(licence='eit', years_min=1, annual_salary_min=72000),
                job(id='x2', title='HVAC Engineer', fields=['hvac-building'], licence='preferred', province='ON',
                    city='Toronto', url='https://example.com/2'),
                job(id='x3', title='Piping | Engineer', fields=['piping-pressure-energy'], licence='none',
                    salary_text='$30 | hourly', url='https://example.com/3')]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(render, 'README', root / 'README.md'), mock.patch.object(render, 'JOBS_DIR', root / 'jobs'):
                (root / 'README.md').write_text('# Title\n\nIntro.\n\n<!-- JOBS:START -->\nold\n<!-- JOBS:END -->\n\nFooter.\n',
                                                encoding='utf-8')
                render.render_all(jobs, TODAY)
                readme = (root / 'README.md').read_text(encoding='utf-8')
                self.assertIn('Intro.', readme)
                self.assertIn('Footer.', readme)
                self.assertNotIn('old', readme)
                self.assertIn('**3 open postings** · 1 say EITs are welcome', readme)
                self.assertIn('~$72k/yr', readme)
                self.assertIn('EIT welcome', readme)
                self.assertIn('Piping / Engineer', readme)   # a pipe would break the table
                eit_page = (root / 'jobs' / 'eit-welcome.md').read_text(encoding='utf-8')
                self.assertIn('Mechanical Engineer', eit_page)
                self.assertNotIn('HVAC Engineer', eit_page)
                self.assertTrue((root / 'jobs' / 'hvac-building.md').exists())
                self.assertIn('No open jobs in this field right now.', readme)   # e.g. design-product here
                self.assertNotIn('| --- | --- | --- | --- | --- | --- | --- |\n\n', readme)   # no empty tables

    def test_empty_list_renders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with mock.patch.object(render, 'README', root / 'README.md'), mock.patch.object(render, 'JOBS_DIR', root / 'jobs'):
                render.render_all([], TODAY)
                self.assertIn('No jobs yet', (root / 'README.md').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
