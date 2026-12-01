from odoo.exceptions import AccessError

from .common import ScreeningCase


class TestScreeningStateGuard(ScreeningCase):
    """The case state may only move through the screening actions."""

    def test_officer_cannot_write_state_directly(self):
        case = self._case('Driver')
        with self.assertRaises(AccessError):
            case.write({'state': 'cleared'})

    def test_managing_director_cannot_write_state_directly(self):
        case = self._case('Driver')
        with self.assertRaises(AccessError):
            case.with_user(self.managing_director).write({'state': 'cleared'})

    def test_cannot_create_case_in_a_final_state(self):
        employee = self._employee('Driver')
        with self.assertRaises(AccessError):
            self.env['hr.screening.case'].with_user(self.officer).create({
                'employee_id': employee.id,
                'state': 'cleared',
            })

    def test_action_still_moves_the_state(self):
        case = self._case('Driver')
        case.action_start_screening()
        self.assertEqual(case.state, 'in_progress')


class TestScreeningCompletedFlag(ScreeningCase):
    """DECISION 8: onboarding approvers see a flag, never the outcomes."""

    def test_flag_follows_case_state(self):
        case = self._case('Driver')
        employee = case.employee_id.sudo()
        employee.invalidate_recordset()
        self.assertFalse(employee.screening_completed)
        case._approval_write({'state': 'cleared'})
        employee.invalidate_recordset()
        self.assertTrue(employee.screening_completed)

    def test_hr_manager_reads_the_flag_but_not_the_case(self):
        case = self._case('Driver')
        case._approval_write({'state': 'cleared'})
        employee = case.employee_id.with_user(self.hr_manager)
        employee.invalidate_recordset()
        self.assertTrue(employee.screening_completed)
        with self.assertRaises(AccessError):
            case.with_user(self.hr_manager).read(['state'])
