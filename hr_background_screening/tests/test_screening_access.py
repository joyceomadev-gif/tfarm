from odoo.exceptions import AccessError

from .common import ScreeningCase


class TestRoleAssignment(ScreeningCase):
    """T-13 / BGC-10: the assignment record grants and removes screening access."""

    def test_assignment_grants_officer_access(self):
        officer_group = self.env.ref('hr_background_screening.group_screening_officer')
        assignment = self.env['hr.screening.role.assignment'].with_user(
            self.hr_manager).create({
                'user_id': self.plain_user.id,
                'role': 'officer',
            })
        self.assertIn(officer_group, self.plain_user.group_ids)
        self.assertEqual(assignment.assigned_by_id, self.hr_manager)

    def test_md_assignment_implies_officer(self):
        officer_group = self.env.ref('hr_background_screening.group_screening_officer')
        md_group = self.env.ref('hr_background_screening.group_screening_md')
        self.env['hr.screening.role.assignment'].with_user(self.hr_manager).create({
            'user_id': self.plain_user.id,
            'role': 'md',
        })
        self.assertIn(md_group, self.plain_user.group_ids)
        self.assertIn(officer_group, self.plain_user.group_ids)

    def test_ending_assignment_removes_access(self):
        officer_group = self.env.ref('hr_background_screening.group_screening_officer')
        assignment = self.env['hr.screening.role.assignment'].with_user(
            self.hr_manager).create({
                'user_id': self.plain_user.id,
                'role': 'officer',
            })
        assignment.with_user(self.hr_manager).write({'active': False})
        self.assertNotIn(officer_group, self.plain_user.group_ids)

    def test_plain_user_cannot_read_cases(self):
        self._case('Driver')
        with self.assertRaises(AccessError):
            self.env['hr.screening.case'].with_user(self.plain_user).search([])

    def test_officer_can_read_cases(self):
        case = self._case('Driver')
        visible = self.env['hr.screening.case'].with_user(self.officer).search([])
        self.assertIn(case, visible)