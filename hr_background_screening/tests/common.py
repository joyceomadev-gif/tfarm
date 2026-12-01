from odoo.tests.common import TransactionCase


class ScreeningCase(TransactionCase):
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
        cls.officer = cls._make_user('screening_officer', [
            'base.group_user',
            'hr_background_screening.group_screening_officer',
        ])
        cls.managing_director = cls._make_user('screening_md', [
            'base.group_user',
            'hr_background_screening.group_screening_md',
        ])
        cls.hr_manager = cls._make_user('screening_hr_manager', [
            'base.group_user',
            'hr.group_hr_user',
            'hr.group_hr_manager',
        ])
        cls.plain_user = cls._make_user('screening_plain', ['base.group_user'])

        cls.department = cls.env['hr.department'].create({'name': 'Logistics'})

    def _employee(self, job_name, department=None):
        job = self.env['hr.job'].create({'name': job_name})
        return self.env['hr.employee'].create({
            'surname': 'Candidate',
            'first_name': job_name.split()[0],
            'job_id': job.id,
            'department_id': (department or self.department).id,
        })

    def _case(self, job_name, department=None):
        employee = self._employee(job_name, department=department)
        return self.env['hr.screening.case'].with_user(self.officer).create({
            'employee_id': employee.id,
        })