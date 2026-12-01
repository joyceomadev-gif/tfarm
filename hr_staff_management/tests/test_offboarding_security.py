from odoo.exceptions import AccessError
from odoo.tests import Form

from .common import HrStaffCase


class TestClearanceSegregation(HrStaffCase):
    """OFF-10 / OFF-11: officer clearance and head approval are separate."""

    def setUp(self):
        super().setUp()
        self.record = self._new_offboarding().with_user(self.hr_manager)
        self.record.action_initiate()
        self.finance_line = self.record.dept_clearance_ids.filtered(
            lambda line: line.department_name == 'Finance / Accounts')
        self.finance_line.write({
            'responsible_officer_id': self.finance_officer.id,
            'dept_head_id': self.department_head.id,
        })

    def test_officer_cannot_clear_finance(self):
        with self.assertRaises(AccessError):
            self.finance_line.with_user(self.hr_officer).action_clear()
        self.assertEqual(self.finance_line.clearance_status, 'pending')

    def test_assigned_officer_can_clear(self):
        self.finance_line.with_user(self.finance_officer).action_clear()
        self.assertEqual(self.finance_line.clearance_status, 'cleared')

    def test_clearing_never_approves_as_head(self):
        self.finance_line.with_user(self.finance_officer).action_clear()
        self.assertFalse(self.finance_line.dept_head_approved)

    def test_officer_cannot_approve_as_head(self):
        self.finance_line.with_user(self.finance_officer).action_clear()
        with self.assertRaises(AccessError):
            self.finance_line.with_user(self.hr_officer).action_approve_head()
        self.assertFalse(self.finance_line.dept_head_approved)

    def test_head_can_approve(self):
        self.finance_line.with_user(self.finance_officer).action_clear()
        self.finance_line.with_user(self.department_head).action_approve_head()
        self.assertTrue(self.finance_line.dept_head_approved)
        self.assertEqual(self.finance_line.dept_head_id, self.department_head)

    def test_member_of_configured_group_can_clear(self):
        group = self.env.ref('hr_staff_management.group_hr_finance_officer')
        self.finance_line.write({
            'responsible_officer_id': False,
            'responsible_group_id': group.id,
        })
        self.finance_line.with_user(self.finance_officer).action_clear()
        self.assertEqual(self.finance_line.clearance_status, 'cleared')


class TestRestrictedEmployeeData(HrStaffCase):
    """T-16: restricted tables stay closed to ordinary HR users."""

    def test_officer_cannot_read_guarantor_data(self):
        with self.assertRaises(AccessError):
            self.env['hr.employee.guarantor'].with_user(self.hr_officer).search([])

    def test_officer_cannot_read_next_of_kin(self):
        with self.assertRaises(AccessError):
            self.env['hr.employee.kin'].with_user(self.hr_officer).search([])

    def test_officer_cannot_read_references(self):
        with self.assertRaises(AccessError):
            self.env['hr.employee.reference'].with_user(self.hr_officer).search([])

    def test_manager_can_read_guarantor_data(self):
        self.env['hr.employee.guarantor'].create({
            'employee_id': self.employee.id,
            'full_name': 'John Doe',
            'occupation': 'Engineer',
            'residential_address': 'Lagos',
            'phone': '08000000000',
            'relationship': 'Uncle',
        })
        records = self.env['hr.employee.guarantor'].with_user(self.hr_manager).search([])
        self.assertEqual(len(records), 1)


class TestRestrictedSettlement(HrStaffCase):
    """WP2: settlement lines and summary belong to finance and HR management."""

    def setUp(self):
        super().setUp()
        self.record = self._new_offboarding().with_user(self.hr_manager)
        self.record.action_initiate()
        self.record._ensure_settlement_summary()
        self.line = self.env['hr.offboarding.settlement'].create({
            'offboarding_id': self.record.id,
            'settlement_type': 'entitlement',
            'description': 'Leave encashment',
            'amount': 400.0,
        })

    def test_officer_cannot_read_settlement_lines(self):
        with self.assertRaises(AccessError):
            self.env['hr.offboarding.settlement'].with_user(self.hr_officer).search([])

    def test_officer_cannot_read_settlement_summary(self):
        with self.assertRaises(AccessError):
            self.env['hr.offboarding.settlement.summary'].with_user(
                self.hr_officer).search([])

    def test_finance_officer_can_read_settlement_lines(self):
        records = self.env['hr.offboarding.settlement'].with_user(
            self.finance_officer).search([])
        self.assertIn(self.line, records)

    def test_finance_manager_can_approve_summary(self):
        summary = self.record.settlement_summary_id
        summary.with_user(self.finance_manager).action_finance_manager_approve()
        self.assertEqual(summary.settlement_approved_by, self.finance_manager)


class TestReReviewSecurityFixes(HrStaffCase):
    """PD-17 / XC-01: checklist access, form UI safety and child record rules."""

    def test_officer_cannot_read_onboarding_checklist(self):
        with self.assertRaises(AccessError):
            self.env['hr.onboarding.document'].with_user(self.hr_officer).search([])

    def test_officer_can_open_employee_form_without_access_error(self):
        self.env['hr.employee.kin'].create({
            'employee_id': self.employee.id,
            'full_name': 'Kin One',
            'relationship': 'Sibling',
            'phone': '08000000011',
        })
        self.env['hr.employee.guarantor'].create({
            'employee_id': self.employee.id,
            'full_name': 'Guarantor Form',
            'occupation': 'Accountant',
            'residential_address': 'Abuja',
            'phone': '08000000022',
            'relationship': 'Mentor',
        })
        form = Form(self.employee.with_user(self.hr_officer))
        self.assertEqual(form.surname, 'Okoro')

    def test_officer_scoped_on_education_and_offboarding_child_models(self):
        other_dept = self.env['hr.department'].create({'name': 'Secret Dept'})
        other_emp = self.env['hr.employee'].create({
            'surname': 'Secret',
            'first_name': 'Staff',
            'department_id': other_dept.id,
        })
        edu = self.env['hr.employee.education'].create({
            'employee_id': other_emp.id,
            'institution': 'Unilag',
            'qualification': 'B.Sc',
        })
        self.assertNotIn(
            edu, self.env['hr.employee.education'].with_user(self.hr_officer).search([]))
        self.assertIn(
            edu, self.env['hr.employee.education'].with_user(self.hr_manager).search([]))

        record = self._new_offboarding(employee_id=other_emp.id).with_user(self.hr_manager)
        record.action_initiate()
        self.assertFalse(
            self.env['hr.offboarding.handover'].with_user(self.hr_officer).search(
                [('offboarding_id', '=', record.id)]))
        self.assertFalse(
            self.env['hr.offboarding.asset'].with_user(self.hr_officer).search(
                [('offboarding_id', '=', record.id)]))
        self.assertFalse(
            self.env['hr.offboarding.it.access'].with_user(self.hr_officer).search(
                [('offboarding_id', '=', record.id)]))
        self.assertFalse(
            self.env['hr.offboarding.exit.document'].with_user(self.hr_officer).search(
                [('offboarding_id', '=', record.id)]))