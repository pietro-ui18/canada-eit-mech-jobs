import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'plugin' / 'skills' / 'match-eit-jobs' / 'scripts'))
import match_jobs  # noqa: E402

JOBS = [
    {'id': '1', 'title': 'Mechanical Engineer', 'url': 'u1', 'province': 'AB', 'city': 'Edmonton',
     'description': 'SolidWorks and FEA', 'fields': ['mechanical-general'], 'licence': 'eit', 'years_min': 1,
     'skills': ['SolidWorks', 'FEA', 'GD&T', 'Python', 'Excel', 'ISO 9001 / AS9100', 'DFM / DFA', 'Lean / Six Sigma']},
    {'id': '2', 'title': 'Design Engineer', 'url': 'u2', 'province': 'ON', 'city': 'Toronto',
     'description': 'SolidWorks', 'fields': ['design-product'], 'licence': 'none', 'years_min': 2, 'skills': ['SolidWorks']},
    {'id': '3', 'title': 'Product Engineer', 'url': 'u3', 'province': 'ON', 'city': 'Ottawa',
     'description': 'SolidWorks', 'fields': ['design-product'], 'licence': 'preferred', 'years_min': None,
     'skills': ['SolidWorks']},
]


def run(*args) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        jobs = Path(tmp) / 'jobs.json'
        jobs.write_text(json.dumps({'updated': 'x', 'jobs': JOBS}), encoding='utf-8')
        out = io.StringIO()
        with redirect_stdout(out):
            match_jobs.main(['--json', '--jobs-file', str(jobs), '--skills-file', str(ROOT / 'config' / 'skills.toml'), *args])
    return json.loads(out.getvalue())


class MatchJobsTest(unittest.TestCase):
    def test_title_match_is_kept_despite_many_listed_skills(self):
        result = run('--roles', 'mechanical engineer', '--skills', 'SolidWorks')
        self.assertIn('1', [m['id'] for m in result['matches']])
        self.assertIn('SolidWorks', result['resume_skills'])

    def test_eit_only(self):
        result = run('--skills', 'SolidWorks', '--eit-only')
        self.assertEqual([m['id'] for m in result['matches']], ['1'])

    def test_max_years_keeps_jobs_that_do_not_state_years(self):
        result = run('--skills', 'SolidWorks', '--max-years', '1')
        self.assertEqual(sorted(m['id'] for m in result['matches']), ['1', '3'])

    def test_province(self):
        result = run('--skills', 'SolidWorks', '--province', 'ON')
        self.assertEqual(sorted(m['id'] for m in result['matches']), ['2', '3'])


if __name__ == '__main__':
    unittest.main()
