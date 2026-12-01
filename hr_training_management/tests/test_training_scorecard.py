from odoo.exceptions import ValidationError

from .common import TrainingCase


class TestScorecardTrainingGate(TrainingCase):
    """TRN-15: a scorecard cannot be finalised over unvalidated training."""

    def _scorecard(self):
        cycle = self.env['hr.performance.cycle'].create({
            'name': '2026 Appraisal Cycle',
            'start_date': '2026-01-01',
            'goal_submission_deadline': '2026-01-31',
        })
        nomination = self._walk_to_management_approval(
            self._new_nomination(cycle_id=cycle.id))
        nomination.with_user(self.hr_manager).action_approve()
        self.assertEqual(nomination.approval_status, 'approved')
        self.assertNotEqual(nomination.validation_status, 'validated')
        scorecard = self.env['hr.final.scorecard'].create({
            'cycle_id': cycle.id,
            'employee_id': self.employee.id,
        })
        scorecard.status = 'employee_review'
        # Keep this test on the training gate only; the low-score PIP path is
        # covered by the performance module's own behaviour.
        scorecard.write({'requires_pip': False})
        return scorecard, nomination

    def test_finalisation_blocked_by_unvalidated_training(self):
        scorecard, _nomination = self._scorecard()
        with self.assertRaises(ValidationError):
            scorecard.with_user(self.hr_manager).action_hr_approve()
        self.assertNotEqual(scorecard.status, 'closed')

    def test_deferral_reason_allows_finalisation(self):
        scorecard, _nomination = self._scorecard()
        scorecard.training_deferral_reason = 'Validation scheduled for Q1.'
        scorecard.with_user(self.hr_manager).action_hr_approve()
        self.assertEqual(scorecard.status, 'closed')

    def test_validated_training_needs_no_deferral(self):
        scorecard, nomination = self._scorecard()
        nomination._approval_write({'validation_status': 'validated'})
        scorecard.with_user(self.hr_manager).action_hr_approve()
        self.assertEqual(scorecard.status, 'closed')
