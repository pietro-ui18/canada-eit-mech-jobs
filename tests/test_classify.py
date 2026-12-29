import unittest

from eitjobs.classify import annual_salary, classify, hours_midpoint, normalize_title, tag_skills


class TitleTest(unittest.TestCase):
    def kept(self, title: str, field: str | None = None):
        slugs = classify(title)
        self.assertTrue(slugs, f'{title!r} should be kept')
        if field:
            self.assertIn(field, slugs, title)

    def dropped(self, title: str):
        self.assertEqual(classify(title), [], f'{title!r} should be dropped')

    def test_junior_mechanical_and_eit_titles_are_kept(self):
        for t in ['Mechanical Engineer', 'Junior Mechanical Engineer', 'Mechanical Engineer (EIT)',
                  'Mechanical Engineer E.I.T.', 'Graduate Engineer', 'Engineer in Training',
                  'Engineer-in-Training I, Project Planning', 'Mechanical Engineer I', 'Ingénieur junior',
                  'Ingénieur mécanique', 'Engineer I - Mechanical']:
            self.kept(t, 'mechanical-general')

    def test_eit_rung_is_not_a_level_to_skip(self):
        self.kept('Engineer in Training II')          # an EIT job, though it has a Roman numeral
        self.dropped('Mechanical Engineer II')         # a licensed ladder rung

    def test_mechanic_is_not_mechanical(self):
        self.dropped('Heavy Duty Mechanic')
        self.dropped('Automotive Mechanic')
        self.kept('Mechanical Designer')               # "mechanic" must not catch "mechanical"

    def test_seniors_students_and_licensed_titles_are_dropped(self):
        for t in ['Senior Mechanical Engineer', 'Lead Mechanical Engineer', 'Principal Engineer',
                  'Mechanical Engineering Manager', 'Mechanical Engineer, P.Eng.', 'Professional Engineer - Mechanical',
                  'Mechanical Engineering Intern', 'Mechanical Engineer Co-op', 'Summer Student, Mechanical',
                  'Licensed Mechanical Engineer']:
            self.dropped(t)

    def test_technicians_trades_and_software_are_dropped(self):
        for t in ['Mechanical Engineering Technologist', 'HVAC Technician', 'Millwright', 'Machinist',
                  'Stationary Engineer', 'Power Engineer', 'Software Engineer', 'Embedded Engineer',
                  'Site Reliability Engineer', 'Data Engineer', 'CAD Draftsperson']:
            self.dropped(t)

    def test_other_disciplines_are_dropped_unless_mechanical_is_named(self):
        for t in ['Civil Engineer', 'Electrical Design Engineer', 'Structural Engineer', 'Chemical Process Engineer',
                  'Geotechnical Engineer', 'Environmental Engineer']:
            self.dropped(t)
        self.kept('Civil / Mechanical Engineer')
        self.kept('Electromechanical Engineer')

    def test_fields(self):
        self.kept('HVAC Engineer', 'hvac-building')
        self.kept('Piping Engineer', 'piping-pressure-energy')
        self.kept('Rotating Equipment Engineer', 'reliability-maintenance')
        self.kept('Manufacturing Engineer', 'manufacturing-process')
        self.kept('Product Development Engineer', 'design-product')
        self.kept('Field Service Engineer', 'project-field-test')

    def test_job_bank_backwards_titles(self):
        self.assertEqual(normalize_title('engineer, manufacturing'), 'manufacturing engineer')
        self.kept('engineer, manufacturing', 'manufacturing-process')

    def test_abbreviations_are_normalised(self):
        self.assertEqual(normalize_title('Mechanical Engineer, P. Eng.'), 'mechanical engineer, peng')
        self.assertEqual(normalize_title('Engineer E.I.T'), 'engineer eit')


class SkillsAndSalaryTest(unittest.TestCase):
    def test_skills(self):
        got = tag_skills('Proficient in SolidWorks and FEA (ANSYS). Knowledge of GD&T and ASME B31.3. Python is an asset.')
        for s in ['SolidWorks', 'FEA', 'GD&T', 'Python']:
            self.assertIn(s, got)
        self.assertIn('ASME / API / CSA codes', got)

    def test_short_skills_need_word_boundaries(self):
        self.assertNotIn('ERP (SAP)', tag_skills('Sapling nursery'))
        self.assertNotIn('FEA', tag_skills('We are fearless'))

    def test_salary(self):
        self.assertEqual(annual_salary(40.0, 'HOUR', 40), 83200)
        self.assertEqual(annual_salary(85000, 'YEAR', None), 85000)
        self.assertIsNone(annual_salary(None, 'HOUR', 40))
        self.assertEqual(hours_midpoint('30 to 40 hours per week'), 35.0)


if __name__ == '__main__':
    unittest.main()
