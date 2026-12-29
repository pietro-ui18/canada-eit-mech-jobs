import unittest

from eitjobs.eligibility import evaluate, licence_status, years_required


def status(text: str, title: str = 'Mechanical Engineer') -> str:
    return licence_status(title, text)


class LicenceTest(unittest.TestCase):
    def test_required(self):
        for text in [
            'Professional Engineer (PEng) designation in Ontario is required',
            'Registered as a Professional Engineer with APEGA.',
            'Registered, or eligible for registration, as a Professional Engineer (PEng) with APEGNB',
            'Eligibility for membership in the Association of Professional Engineers of Nova Scotia (APENS)',
            'Registered with APEGA or ASET.',
            'P.Eng. required',
            'Must hold an active P.Eng. licence',
            'Be a registered PEng.',
            'Membre de l\'Ordre des ingénieurs du Québec (OIQ)',
            'Registered, or eligible to register, with EGBC as a Professional Engineer',
        ]:
            self.assertEqual(status(text), 'required', text)

    def test_eit_welcome(self):
        for text in [
            'Registered, or eligible to register, with APEGA as an Engineer-in-Training (EIT)',
            'This role is ideal for an Engineer-in-Training (EIT) or early-career engineer',
            'Engineers in training are welcome to apply',
            'EIT or MIT status with APEGA',
        ]:
            self.assertEqual(status(text), 'eit', text)
        self.assertEqual(status('Great benefits.', title='Mechanical Engineer (EIT)'), 'eit')
        self.assertEqual(status('Great benefits.', title='Engineer in Training II'), 'eit')

    def test_the_licence_is_only_an_asset_or_a_goal(self):
        for text in [
            'A P.Eng. is considered an asset.',
            'P.Eng. designation preferred.',
            'Opportunity to work toward your P.Eng. with mentorship and support',
            'You will work under the supervision of a P.Eng.',
            'Reports to a licensed Professional Engineer',
            'PEng not required.',
            'This role provides excellent opportunities for professional development and progression toward PEng licensure.',
            'We will sponsor your registration as a Professional Engineer.',
        ]:
            self.assertEqual(status(text), 'preferred', text)

    def test_mixed(self):
        self.assertEqual(status('Registration as a PEng. Current registration or ability to register as an EIT.'),
                         'mixed')

    def test_not_for_an_eit_is_a_requirement(self):
        self.assertEqual(status('This role is for a Structural Engineer only, and is not for an Engineer-in-Training (EIT).'),
                         'required')

    def test_mentoring_eits_is_not_hiring_one(self):
        text = 'Provide guidance and mentoring to Engineers-in-Training and student interns'
        self.assertEqual(status(text), 'none')
        # ...but a line that does welcome EITs still counts
        self.assertEqual(status(text + '. Registered, or eligible to register, with APEGA as an EIT or PEng.'), 'eit')

    def test_a_regulator_named_in_a_duty_is_not_a_requirement(self):
        self.assertEqual(status('Ensure compliance with APEGA regulatory standards (authentication, validation).'), 'none')
        self.assertEqual(status('Registered with APEGA.'), 'required')
        self.assertEqual(status('Must be a member in good standing of EGBC.'), 'required')

    def test_a_team_of_professional_engineers_is_not_a_requirement(self):
        self.assertEqual(status('Join a team of professional engineers building the future.'), 'none')

    def test_html_and_double_encoded_text(self):
        self.assertEqual(status('<li>Registered with APEGA as a P.Eng.</li><li>5 years</li>'), 'required')
        self.assertEqual(status('Valid &amp;lt;b&amp;gt;P.Eng.&amp;lt;/b&amp;gt; required'), 'required')

    def test_run_together_sentences(self):
        self.assertEqual(status('Strong CAD skills.Registered with APEGA as a PEng.'), 'required')


class YearsTest(unittest.TestCase):
    def test_years(self):
        cases = {
            '3+ years of related experience': 3,
            '2-3 years of experience in design': 2,
            '3-5 years of experience': 3,
            'Minimum of five years experience': 5,
            '1 year to less than 2 years of experience': 1,
            'Experience: 1 year to less than 2 years': 1,
            'Experience: 5 years or more': 5,
            '0-2 years of experience': 0,
            'Recent graduates welcome. No experience required.': None,
            'A 4-year degree in Mechanical Engineering': None,
            'Over the past 35 years we have built great products': None,
            'Experience in CAD is an asset': None,
            '5 years of experience is an asset': None,
            'Experience: Experience an asset': 0,
        }
        for text, want in cases.items():
            self.assertEqual(years_required(text), want, text)

    def test_takes_the_largest(self):
        self.assertEqual(years_required('2 years of design experience and 6 years of site experience'), 6)

    def test_experience_line_alone_is_not_enough_without_the_word(self):
        self.assertIsNone(years_required('Our team has 20 years in business'))


class EvaluateTest(unittest.TestCase):
    def job(self, title, text):
        return {'title': title, 'description': text}

    def test_keeps_a_clean_junior_job(self):
        v = evaluate(self.job('Mechanical Engineer', 'Design pumps. 0-2 years of experience. EIT welcome.'))
        self.assertTrue(v.ok)
        self.assertEqual((v.licence, v.years_min), ('eit', 0))

    def test_skips_peng_required(self):
        v = evaluate(self.job('Mechanical Engineer', 'Registered as a Professional Engineer with APEGA.'))
        self.assertFalse(v.ok)
        self.assertEqual(v.reason, 'P.Eng required')

    def test_skips_too_much_experience(self):
        v = evaluate(self.job('Mechanical Engineer', 'Minimum 5 years of experience in rotating equipment.'))
        self.assertFalse(v.ok)
        self.assertIn('5+ years', v.reason)

    def test_two_years_is_the_limit(self):
        self.assertTrue(evaluate(self.job('Mechanical Engineer', '2 years of experience')).ok)
        self.assertFalse(evaluate(self.job('Mechanical Engineer', '3 years of experience')).ok)

    def test_a_range_counts_by_its_lower_bound(self):
        self.assertTrue(evaluate(self.job('Mechanical Engineer', '1-3 years of experience')).ok)
        self.assertFalse(evaluate(self.job('Mechanical Engineer', '3-5 years of experience')).ok)

    def test_broad_title_needs_mechanical_in_the_posting(self):
        self.assertFalse(evaluate(self.job('Project Engineer', 'Manage electrical substation upgrades.')).ok)
        self.assertTrue(evaluate(self.job('Project Engineer', 'Mechanical engineering degree required.')).ok)

    def test_mechanical_friendly_title_does_not(self):
        self.assertTrue(evaluate(self.job('Manufacturing Engineer', 'Improve the line.')).ok)

    def test_eit_title_is_kept_without_the_word_mechanical(self):
        v = evaluate(self.job('Site Operations Engineer-in-Training', 'Support production targets at a process site.'))
        self.assertTrue(v.ok)

    def test_the_whole_description_is_read(self):
        text = 'Great culture. ' * 400 + 'Registered Professional Engineer (PEng) required.'
        self.assertFalse(evaluate(self.job('Mechanical Engineer', text)).ok)


if __name__ == '__main__':
    unittest.main()
