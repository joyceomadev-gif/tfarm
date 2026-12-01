from odoo.exceptions import AccessError

from .common import TrainingCase


class TestTrainingApprovalGuard(TrainingCase):
    """Approval and stage fields may only change through the training actions."""

    def test_officer_cannot_write_approval_status(self):
        nomination = self._new_nomination()
        with self.assertRaises(AccessError):
            nomination.with_user(self.training_officer).write({
                'approval_status': 'approved',
            })

    def test_hr_manager_cannot_write_approval_status(self):
        nomination = self._new_nomination()
        with self.assertRaises(AccessError):
            nomination.with_user(self.hr_manager).write({
                'approval_status': 'approved',
            })

    def test_officer_cannot_write_stage(self):
        nomination = self._new_nomination()
        with self.assertRaises(AccessError):
            nomination.with_user(self.training_officer).write({'state': 'approved'})

    def test_officer_cannot_write_validation_status(self):
        nomination = self._new_nomination()
        with self.assertRaises(AccessError):
            nomination.with_user(self.training_officer).write({
                'validation_status': 'validated',
            })

    def test_cannot_create_nomination_already_approved(self):
        with self.assertRaises(AccessError):
            self.env['hr.training.nomination'].with_user(self.training_officer).create({
                'employee_id': self.employee.id,
                'training_title': 'Pre-approved Course',
                'training_category': 'technical',
                'skills_gap': 'Pre-approved, no gap recorded.',
                'approval_status': 'approved',
            })

    def test_approval_action_still_records_approval(self):
        nomination = self._walk_to_management_approval(self._new_nomination())
        nomination.with_user(self.hr_manager).action_approve()
        self.assertEqual(nomination.approval_status, 'approved')
        self.assertEqual(nomination.state, 'approved')
