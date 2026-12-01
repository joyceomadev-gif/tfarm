from datetime import date

from odoo.exceptions import ValidationError

from .common import TrainingCase


class TestTrainingEvidence(TrainingCase):
    """TRN-06: the evidence set is mandatory and statuses are never overwritten."""

    def _approved_nomination(self, attended):
        nomination = self._new_nomination(estimated_cost=100.0)
        self.env['hr.training.budget'].create({
            'department_id': self.department.id,
            'year': date.today().year,
            'allocated_amount': 1000.0,
        })
        self._walk_to_management_approval(nomination)
        nomination.with_user(self.training_officer).action_approve()
        self.env['hr.training.attendance'].create({
            'nomination_id': nomination.id,
            'attended': attended,
            'actual_start_date': date.today(),
            'actual_end_date': date.today(),
        })
        return nomination

    def test_partial_attendance_is_preserved(self):
        nomination = self._approved_nomination('partially_attended')
        nomination.action_mark_attended()
        self.assertEqual(nomination.completion_status, 'partially_attended')
        attendance = nomination.attendance_id[0]
        attendance.certificate_attachment = [(0, 0, {'name': 'cert.pdf'})]
        attendance.attendance_evidence = [(0, 0, {'name': 'signin.pdf'})]
        attendance.training_report = [(0, 0, {'name': 'report.pdf'})]
        nomination.action_evidence_submitted()
        self.assertEqual(nomination.completion_status, 'partially_attended')

    def test_missing_evidence_is_refused(self):
        nomination = self._approved_nomination('attended')
        nomination.action_mark_attended()
        nomination.attendance_id[0].certificate_attachment = [(0, 0, {'name': 'cert.pdf'})]
        with self.assertRaises(ValidationError):
            nomination.action_evidence_submitted()
        self.assertEqual(nomination.state, 'training_attended')

    def test_not_attended_is_preserved(self):
        nomination = self._approved_nomination('not_attended')
        nomination.action_mark_attended()
        attendance = nomination.attendance_id[0]
        attendance.certificate_attachment = [(0, 0, {'name': 'cert.pdf'})]
        attendance.attendance_evidence = [(0, 0, {'name': 'signin.pdf'})]
        attendance.training_report = [(0, 0, {'name': 'report.pdf'})]
        nomination.action_evidence_submitted()
        self.assertEqual(nomination.completion_status, 'not_attended')