from datetime import date, timedelta

from odoo.exceptions import ValidationError

from .common import TrainingCase


class TestTrainingBudget(TrainingCase):
    """T-10 / TRN-11: approvals are bounded by the authorised budget."""

    def setUp(self):
        super().setUp()
        self.budget = self.env['hr.training.budget'].create({
            'department_id': self.department.id,
            'year': date.today().year,
            'allocated_amount': 1000.0,
        })

    def test_within_budget_is_approved(self):
        nomination = self._new_nomination(estimated_cost=400.0)
        self._walk_to_management_approval(nomination)
        nomination.with_user(self.training_officer).action_approve()
        self.assertEqual(nomination.state, 'approved')
        self.assertEqual(nomination.approval_status, 'approved')
        self.assertTrue(nomination.hr_budget_available)

    def test_over_budget_is_blocked_for_officer(self):
        nomination = self._new_nomination(estimated_cost=5000.0)
        self._walk_to_management_approval(nomination)
        with self.assertRaises(ValidationError):
            nomination.with_user(self.training_officer).action_approve()
        self.assertEqual(nomination.approval_status, 'pending')

    def test_over_budget_is_allowed_by_management(self):
        nomination = self._new_nomination(estimated_cost=5000.0)
        self._walk_to_management_approval(nomination)
        nomination.with_user(self.hr_manager).action_approve()
        self.assertEqual(nomination.state, 'approved')
        self.assertFalse(nomination.hr_budget_available)

    def test_missing_budget_is_blocked_for_officer(self):
        other_department = self.env['hr.department'].create({'name': 'Hatchery'})
        self.employee.department_id = other_department
        nomination = self._new_nomination(estimated_cost=100.0)
        self._walk_to_management_approval(nomination)
        with self.assertRaises(ValidationError):
            nomination.with_user(self.training_officer).action_approve()

    def test_spent_budget_tracks_approved_nominations(self):
        nomination = self._new_nomination(estimated_cost=400.0)
        self._walk_to_management_approval(nomination)
        nomination.with_user(self.training_officer).action_approve()
        self.budget._compute_budget_usage()
        self.assertEqual(self.budget.spent_amount, 400.0)
        self.assertEqual(self.budget.remaining_amount, 600.0)


class TestSupervisorIdentity(TrainingCase):
    """TRN-12: only the employee's supervisor or a configured delegate reviews."""

    def test_non_supervisor_cannot_recommend(self):
        nomination = self._new_nomination()
        nomination.action_submit()
        nomination.action_to_supervisor_review()
        with self.assertRaises(ValidationError):
            nomination.with_user(self.other_user).action_supervisor_recommend()
        self.assertEqual(nomination.state, 'supervisor_review')

    def test_configured_delegate_can_recommend(self):
        nomination = self._new_nomination(supervisor_delegate_id=self.other_user.id)
        nomination.action_submit()
        nomination.action_to_supervisor_review()
        nomination.with_user(self.other_user).action_supervisor_recommend()
        self.assertEqual(nomination.state, 'hr_review')

    def test_non_supervisor_cannot_validate(self):
        nomination = self._new_nomination()
        nomination._approval_write({'state': 'evidence_submitted'})
        with self.assertRaises(ValidationError):
            nomination.with_user(self.other_user).action_supervisor_validate()

    def test_hr_recommendation_is_a_separate_step(self):
        nomination = self._new_nomination()
        nomination.action_submit()
        nomination.action_to_supervisor_review()
        nomination.with_user(self.supervisor_user).action_supervisor_recommend()
        self.assertFalse(nomination.hr_recommended_by)
        nomination.with_user(self.training_officer).action_recommend_hr()
        self.assertEqual(nomination.state, 'management_approval')
        self.assertEqual(nomination.hr_recommended_by, self.training_officer)


class TestValidationTiming(TrainingCase):
    """TRN-07: year-end validation due date and late flag."""

    def test_validation_due_at_end_of_evaluation_year(self):
        nomination = self._new_nomination(date_of_recommendation=date(2026, 5, 1))
        self.assertEqual(nomination.validation_due_date, date(2026, 12, 31))

    def test_late_validation_is_flagged(self):
        nomination = self._new_nomination()
        nomination.validation_due_date = date.today() - timedelta(days=3)
        nomination.validation_status = 'pending'
        nomination.invalidate_recordset(['is_validation_late'])
        self.assertTrue(nomination.is_validation_late)
        nomination.validation_status = 'validated'
        nomination.invalidate_recordset(['is_validation_late'])
        self.assertFalse(nomination.is_validation_late)


class TestReReviewTrainingFixes(TrainingCase):
    """TRN-01 / TRN-04 / TRN-05 / TRN-07 / TRN-14: strict 2-step approval, fields, cron."""

    def test_cannot_approve_without_hr_recommendation(self):
        nomination = self._new_nomination()
        nomination.action_submit()
        nomination.action_to_supervisor_review()
        nomination.with_user(self.supervisor_user).action_supervisor_recommend()
        self.assertEqual(nomination.state, 'hr_review')
        with self.assertRaises(ValidationError):
            nomination.with_user(self.hr_manager).action_approve()

    def test_employee_id_and_grade_retrieved_from_employee(self):
        grade = self.env['hr.employee.grade'].create({'name': 'Grade 5', 'code': 'G5'})
        self.employee.write({'employee_id_number': 'ZG-777', 'grade_id': grade.id})
        nomination = self._new_nomination()
        self.assertEqual(nomination.employee_id_number, 'ZG-777')
        self.assertEqual(nomination.grade_id, grade)

    def test_cron_training_reminders_schedules_activities(self):
        past = date.today() - timedelta(days=5)
        nom_ev = self._new_nomination(proposed_end_date=past)
        nom_ev._approval_write({'state': 'approved', 'completion_status': 'not_attended'})

        nom_val = self._new_nomination(validation_due_date=past)
        nom_val._approval_write({'state': 'evidence_submitted', 'validation_status': 'pending'})

        self.env['hr.training.nomination'].cron_training_reminders()
        self.assertTrue(nom_ev.activity_ids.filtered(lambda a: 'Evidence Submission' in (a.summary or '')))
        self.assertTrue(nom_val.activity_ids.filtered(lambda a: 'Supervisor Validation' in (a.summary or '')))

    def test_supervisor_signatures_save(self):
        nomination = self._new_nomination(sv_signature=b'c3Y=')
        self.assertTrue(nomination.sv_signature)
        validation = self.env['hr.training.validation'].create({
            'nomination_id': nomination.id,
            'supervisor_id': self.supervisor_user.id,
            'effectiveness_assessment': 'Effective.',
            'supervisor_signature': b'dmFs',
        })
        self.assertTrue(validation.supervisor_signature)