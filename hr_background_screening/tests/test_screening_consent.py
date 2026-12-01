from odoo import fields
from odoo.exceptions import ValidationError

from .common import ScreeningCase


class TestSensitiveConsent(ScreeningCase):
    """BGC-08: sensitive checks cannot start without recorded consent."""

    def _sensitive_check(self, category='medical_fitness'):
        case = self._case('Driver')
        return case.check_ids.filtered(lambda c: c.category == category)

    def test_medical_check_is_refused_without_consent(self):
        check = self._sensitive_check()
        self.assertTrue(check)
        with self.assertRaises(ValidationError):
            check.with_user(self.officer).action_start_verification()
        self.assertEqual(check.status, 'not_submitted')

    def test_medical_check_proceeds_with_consent(self):
        check = self._sensitive_check()
        check.with_user(self.officer).write({
            'consent_obtained': True,
            'consent_date': fields.Date.today(),
            'lawful_basis': 'consent',
            'proportionality_justification': 'Required for driver fitness.',
        })
        check.with_user(self.officer).action_start_verification()
        self.assertEqual(check.status, 'pending')
        self.assertEqual(check.verification_officer_id, self.officer)

    def test_drug_check_is_refused_without_consent(self):
        check = self._sensitive_check('substance_drug')
        with self.assertRaises(ValidationError):
            check.with_user(self.officer).action_start_verification()

    def test_non_sensitive_check_needs_no_consent(self):
        case = self._case(
            'Accountant',
            department=self.env['hr.department'].create({'name': 'Finance'}))
        check = case.check_ids.filtered(lambda c: c.category == 'identity')[:1]
        check.with_user(self.officer).action_start_verification()
        self.assertEqual(check.status, 'pending')