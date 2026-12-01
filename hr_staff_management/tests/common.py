from odoo import fields
from odoo.tests.common import TransactionCase


class HrStaffCase(TransactionCase):
    """Shared fixtures: named roles plus an employee ready for offboarding."""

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
        cls.hr_officer = cls._make_user('hr_officer', [
            'base.group_user',
            'hr.group_hr_user',
            'hr_staff_management.group_hr_staff_user',
        ])
        cls.hr_manager = cls._make_user('hr_manager', [
            'base.group_user',
            'hr.group_hr_user',
            'hr.group_hr_manager',
            'hr_staff_management.group_hr_staff_manager',
        ])
        cls.finance_officer = cls._make_user('finance_officer', [
            'base.group_user',
            'hr_staff_management.group_hr_finance_officer',
        ])
        cls.finance_manager = cls._make_user('finance_manager', [
            'base.group_user',
            'hr_staff_management.group_hr_finance_manager',
        ])
        cls.department_head = cls._make_user('department_head', [
            'base.group_user',
        ])

        cls.department = cls.env['hr.department'].create({'name': 'Operations'})
        cls.employee = cls.env['hr.employee'].create({
            'surname': 'Okoro',
            'first_name': 'Ada',
            'department_id': cls.department.id,
            'employee_id_number': 'ZG-0001',
        })

    def _new_offboarding(self, **vals):
        values = {
            'employee_id': self.employee.id,
            'exit_type': 'resignation',
            'exit_initiation_date': fields.Date.today(),
            'exit_notice_date': fields.Date.today(),
            'last_working_day': fields.Date.today(),
            'effective_exit_date': fields.Date.today(),
        }
        values.update(vals)
        return self.env['hr.offboarding.record'].with_user(self.hr_manager).create(values)

    def _walk_to(self, record, state):
        """Drive the workflow forward until it reaches ``state``."""
        record = record.with_user(self.hr_manager)
        record.action_initiate()
        record.write({'hr_notice_confirmed': True})
        record.action_to_hr_review()
        if state == 'initiated':
            return record
        record.action_to_handover()
        if state == 'hr_review':
            return record
        record.action_to_asset_recovery()
        if state == 'handover':
            return record
        record.action_to_it_clearance()
        if state == 'asset_recovery':
            return record
        record.action_to_dept_clearance()
        if state == 'it_clearance':
            return record
        record.action_to_exit_interview()
        if state == 'dept_clearance':
            return record
        record.action_to_finance_settlement()
        if state == 'exit_interview':
            return record
        record.action_to_exception_mgmt()
        if state == 'finance_settlement':
            return record
        record.action_to_documentation()
        return record

    def _clear_everything(self, record):
        """Satisfy the closure gates without touching settlement."""
        for line in record.it_access_ids:
            line.revocation_status = 'not_applicable'
        for line in record.dept_clearance_ids:
            line.action_not_applicable()