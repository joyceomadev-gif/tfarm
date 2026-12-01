from odoo import fields
from odoo.tests.common import TransactionCase


class TrainingCase(TransactionCase):
    @classmethod
    def _make_user(cls, login, groups):
        return cls.env['res.users'].with_context(no_reset_password=True).create({
            'name': login,
            'login': login,
            'email': '%s@example.com' % login,
            'group_ids': [(6, 0, [cls.env.ref(g).id for g in groups])],
        })

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.training_officer = cls._make_user('training_officer', [
            'base.group_user',
            'hr.group_hr_user',
            'hr_training_management.group_hr_training_officer',
        ])
        cls.hr_manager = cls._make_user('training_hr_manager', [
            'base.group_user',
            'hr.group_hr_user',
            'hr.group_hr_manager',
            'hr_training_management.group_hr_training_officer',
        ])
        cls.supervisor_user = cls._make_user('training_supervisor', ['base.group_user'])
        cls.other_user = cls._make_user('training_other', ['base.group_user'])
        cls.employee_user = cls._make_user('training_employee', ['base.group_user'])

        cls.department = cls.env['hr.department'].create({'name': 'Farm Operations'})
        cls.supervisor = cls.env['hr.employee'].create({
            'surname': 'Supervisor',
            'first_name': 'Sam',
            'user_id': cls.supervisor_user.id,
            'department_id': cls.department.id,
        })
        cls.employee = cls.env['hr.employee'].create({
            'surname': 'Trainee',
            'first_name': 'Tola',
            'user_id': cls.employee_user.id,
            'parent_id': cls.supervisor.id,
            'department_id': cls.department.id,
        })

    def _new_nomination(self, **vals):
        values = {
            'employee_id': self.employee.id,
            'training_title': 'Poultry Health Management',
            'training_category': 'technical',
            'skills_gap': 'Limited disease diagnosis skills.',
            'initiated_by': 'supervisor',
            'estimated_cost': 500.0,
            'date_of_recommendation': fields.Date.today(),
        }
        values.update(vals)
        return self.env['hr.training.nomination'].create(values)

    def _walk_to_management_approval(self, nomination):
        nomination.action_submit()
        nomination.action_to_supervisor_review()
        nomination.with_user(self.supervisor_user).action_supervisor_recommend()
        nomination.with_user(self.training_officer).action_recommend_hr()
        return nomination