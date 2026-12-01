from datetime import date

from .common import TrainingCase


class TestSkillsGapNomination(TrainingCase):
    """T-11 / TRN-10: a skills gap creates exactly one draft nomination."""

    def _evaluation(self, **vals):
        cycle = self.env['hr.performance.cycle'].create({
            'name': '2026 Cycle',
            'start_date': date(2026, 1, 1),
            'goal_submission_deadline': date(2026, 1, 31),
        })
        goal = self.env['hr.performance.goal'].create({
            'cycle_id': cycle.id,
            'employee_id': self.employee.id,
            'goal_code': 'G-01',
            'goal_description': 'Improve flock health monitoring',
            'objective': 'Reduce mortality',
            'kpi': 'Mortality rate',
            'measurement_criteria': 'Below 3%',
            'weight': 20.0,
            'start_date': date(2026, 1, 1),
            'end_date': date(2026, 12, 31),
        })
        values = {
            'cycle_id': cycle.id,
            'goal_id': goal.id,
            'evaluator_id': self.supervisor.id,
            'goal_achievement_score': 50.0,
            'quality_of_work_score': 60.0,
            'productivity_score': 55.0,
            'innovation_score': 45.0,
        }
        values.update(vals)
        return self.env['hr.technical.evaluation'].create(values)

    def test_skills_gap_creates_one_draft_nomination(self):
        evaluation = self._evaluation(
            skills_gap_identified=True,
            skills_gap_description='Cannot read lab culture results.',
        )
        self.assertEqual(len(evaluation.training_nomination_ids), 1)
        nomination = evaluation.training_nomination_ids
        self.assertEqual(nomination.state, 'draft')
        self.assertTrue(nomination.is_auto_generated)
        self.assertEqual(nomination.training_source, 'appraisal_gap')
        self.assertEqual(nomination.employee_id, self.employee)

    def test_recording_the_gap_again_does_not_duplicate(self):
        evaluation = self._evaluation()
        self.assertFalse(evaluation.training_nomination_ids)
        evaluation.write({
            'skills_gap_identified': True,
            'skills_gap_description': 'Cannot read lab culture results.',
        })
        evaluation.write({'skills_gap_description': 'Cannot read lab results.'})
        self.assertEqual(len(evaluation.training_nomination_ids), 1)

    def test_evaluation_without_gap_creates_nothing(self):
        evaluation = self._evaluation()
        self.assertFalse(evaluation.training_nomination_ids)


class TestTrainingRecordAccess(TrainingCase):
    """TRN-16: supervisors read their own reports' training records only."""

    def setUp(self):
        super().setUp()
        other_employee = self.env['hr.employee'].create({
            'surname': 'Unrelated',
            'first_name': 'Uche',
            'department_id': self.department.id,
        })
        self.own_record = self.env['hr.training.record'].create({
            'employee_id': self.employee.id,
            'training_programme': 'Poultry Health Management',
        })
        self.other_record = self.env['hr.training.record'].create({
            'employee_id': other_employee.id,
            'training_programme': 'Biosecurity Basics',
        })

    def test_supervisor_reads_report_records_only(self):
        visible = self.env['hr.training.record'].with_user(
            self.supervisor_user).search([])
        self.assertIn(self.own_record, visible)
        self.assertNotIn(self.other_record, visible)

    def test_unrelated_user_reads_no_records(self):
        visible = self.env['hr.training.record'].with_user(self.other_user).search([])
        self.assertFalse(visible)


class TestTrainingCalendar(TrainingCase):
    """TRN-13: a calendar view exists with planned and actual dates."""

    def test_calendar_view_is_available(self):
        views = self.env['hr.training.nomination'].get_views([(False, 'calendar')])
        self.assertIn('calendar', views['views'])
        arch = views['views']['calendar']['arch']
        self.assertIn('proposed_start_date', arch)
        self.assertIn('proposed_end_date', arch)
