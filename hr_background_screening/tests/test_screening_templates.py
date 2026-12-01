from datetime import date

from .common import ScreeningCase


class TestTemplateSelection(ScreeningCase):
    """T-14 / BGC-06: the template follows the role, with a safe baseline."""

    def test_driver_case_gets_driver_checks(self):
        case = self._case('Driver')
        categories = set(case.check_ids.mapped('category'))
        self.assertIn('professional_license', categories)
        self.assertIn('medical_fitness', categories)
        self.assertIn('substance_drug', categories)
        self.assertEqual(
            case.template_id,
            self.env.ref('hr_background_screening.template_driver'))

    def test_food_handler_case_gets_handling_fitness_only(self):
        case = self._case('Food Handler')
        items = case.check_ids.mapped('verification_item')
        self.assertTrue(any('Food Handler' in item for item in items))
        self.assertNotIn('professional_license', case.check_ids.mapped('category'))
        self.assertEqual(
            case.template_id,
            self.env.ref('hr_background_screening.template_food_handler'))

    def test_unmatched_role_gets_baseline_without_medical_or_drug(self):
        case = self._case(
            'Accountant',
            department=self.env['hr.department'].create({'name': 'Finance'}))
        categories = set(case.check_ids.mapped('category'))
        self.assertNotIn('medical_fitness', categories)
        self.assertNotIn('substance_drug', categories)
        self.assertIn('identity', categories)
        self.assertEqual(
            case.template_id,
            self.env.ref('hr_background_screening.template_baseline'))

    def test_checks_are_mandatory_on_creation(self):
        case = self._case('Driver')
        self.assertTrue(all(case.check_ids.mapped('is_mandatory')))
        self.assertEqual(case.total_checks_count, len(case.check_ids))


class TestReScreening(ScreeningCase):
    """BGC-11: next review date, re-screen action and cron reminder."""

    def test_rescreen_creates_linked_case(self):
        case = self._case('Driver')
        case.with_user(self.officer).action_rescreen()
        new_case = self.env['hr.screening.case'].search(
            [('previous_case_id', '=', case.id)])
        self.assertEqual(len(new_case), 1)
        self.assertEqual(new_case.employee_id, case.employee_id)
        self.assertEqual(new_case.template_id, case.template_id)

    def test_cron_creates_reminder_activity(self):
        case = self._case('Driver')
        case.write({
            'next_review_date': date.today(),
            'assigned_officer_id': self.officer.id,
        })
        case._approval_write({'state': 'cleared'})
        self.env['hr.screening.case'].cron_screening_rereview_reminders()
        activities = self.env['mail.activity'].search([
            ('res_model', '=', 'hr.screening.case'),
            ('res_id', '=', case.id),
        ])
        self.assertTrue(activities)
        self.assertEqual(activities.user_id, self.officer)