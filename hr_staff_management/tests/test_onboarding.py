from datetime import date

from odoo.exceptions import AccessError, ValidationError

from .common import HrStaffCase


class TestOnboardingChecklist(HrStaffCase):
    """PD-14 / PD-15 / PD-16: checklist seeding, submission and sign-off order."""

    def _new_employee(self):
        return self.env['hr.employee'].create({
            'surname': 'Adeyemi',
            'first_name': 'Tunde',
            'department_id': self.department.id,
        })

    def test_start_seeds_ten_documents(self):
        employee = self._new_employee()
        employee.with_user(self.hr_officer).action_start_onboarding()
        self.assertEqual(len(employee.onboarding_document_ids), 10)
        self.assertEqual(
            set(employee.onboarding_document_ids.mapped('status')), {'not_submitted'})

    def test_display_name_is_readable(self):
        employee = self._new_employee()
        employee.with_user(self.hr_officer).action_start_onboarding()
        names = employee.onboarding_document_ids.mapped('display_name')
        self.assertNotIn('hr.onboarding.document,1', names)
        self.assertIn('Curriculum Vitae (CV)', names)

    def test_approval_blocked_when_documents_not_submitted(self):
        employee = self._new_employee()
        employee.with_user(self.hr_officer).action_start_onboarding()
        employee.with_user(self.hr_officer).action_hr_officer_signoff()
        employee.with_user(self.department_head).action_manager_signoff()
        employee.write({'data_consent': True})
        for index in range(2):
            self.env['hr.employee.reference'].create({
                'employee_id': employee.id,
                'full_name': 'Reference %s' % index,
                'phone': '0800000000%s' % index,
            })
            self.env['hr.employee.guarantor'].create({
                'employee_id': employee.id,
                'full_name': 'Guarantor %s' % index,
                'occupation': 'Engineer',
                'residential_address': 'Lagos',
                'phone': '0900000000%s' % index,
                'relationship': 'Uncle',
            })
        with self.assertRaises(ValidationError):
            employee.with_user(self.hr_manager).action_approve_onboarding()
        self.assertEqual(employee.onboarding_status, 'verified')

    def test_signoffs_are_recorded_in_order(self):
        employee = self._new_employee()
        employee.with_user(self.hr_officer).action_start_onboarding()
        with self.assertRaises(ValidationError):
            employee.with_user(self.department_head).action_manager_signoff()
        employee.with_user(self.hr_officer).action_hr_officer_signoff()
        self.assertEqual(employee.onboarding_status, 'under_review')
        self.assertEqual(employee.onboarding_officer_id, self.hr_officer)
        employee.with_user(self.department_head).action_manager_signoff()
        self.assertEqual(employee.onboarding_status, 'verified')
        self.assertEqual(employee.reporting_manager_signoff_date, date.today())

    def test_full_approval_when_everything_is_verified(self):
        employee = self._new_employee()
        employee.with_user(self.hr_officer).action_start_onboarding()
        employee.write({'data_consent': True, 'has_children': 'no'})
        employee.onboarding_document_ids.sudo().write({'status': 'verified'})
        for index in range(2):
            self.env['hr.employee.reference'].create({
                'employee_id': employee.id,
                'full_name': 'Reference %s' % index,
                'phone': '0800000000%s' % index,
            })
            self.env['hr.employee.guarantor'].create({
                'employee_id': employee.id,
                'full_name': 'Guarantor %s' % index,
                'occupation': 'Engineer',
                'residential_address': 'Lagos',
                'phone': '0900000000%s' % index,
                'relationship': 'Uncle',
            })
        employee.with_user(self.hr_officer).action_hr_officer_signoff()
        employee.with_user(self.department_head).action_manager_signoff()
        employee.with_user(self.hr_manager).action_approve_onboarding()
        self.assertEqual(employee.onboarding_status, 'approved')
        self.assertEqual(employee.final_onboarding_approval_id, self.hr_manager)

    def test_officer_cannot_write_checklist_items(self):
        employee = self._new_employee()
        employee.with_user(self.hr_officer).action_start_onboarding()
        document = employee.onboarding_document_ids[0]
        with self.assertRaises(AccessError):
            document.with_user(self.hr_officer).write({'status': 'verified'})
        with self.assertRaises(AccessError):
            self.env['hr.onboarding.document'].with_user(self.hr_officer).create({
                'employee_id': employee.id,
                'document_type': 'cv',
            })

    def test_officer_cannot_flip_onboarding_status_directly(self):
        employee = self._new_employee()
        with self.assertRaises(AccessError):
            employee.with_user(self.hr_officer).write({'onboarding_status': 'approved'})

class TestSectionOAndDeclaration(HrStaffCase):
    """PD-14/PD-15/PD-16: declaration, consent, guarantor signature, Section O."""

    def _new_employee(self):
        return self.env['hr.employee'].create({
            'surname': 'Adeyemi',
            'first_name': 'Tunde',
            'department_id': self.department.id,
        })

    def test_declaration_consent_and_section_o_fields_save(self):
        employee = self._new_employee()
        employee.with_user(self.hr_manager).write({
            'data_consent': True,
            'consent_notice_text': 'NDPR notice, version 2.',
            'consent_date': date.today(),
            'consent_recorded_by_id': self.hr_manager.id,
            'consent_notice_version': 'NDPR-2026-v2',
            'consent_purpose': 'Payroll and HR governance.',
            'data_retention_period': '6 years post-exit.',
            'declaration_text': 'I declare the particulars are true.',
            'declarant_name': 'Adeyemi Tunde',
            'employee_declaration_signature': b'ZGVjbGFyYXRpb24=',
            'employee_declaration_date': date.today(),
            'hr_officer_designation': 'HR Officer, ZGIL',
            'employee_id_number': 'ZG-9001',
        })
        self.assertEqual(employee.consent_notice_version, 'NDPR-2026-v2')
        self.assertEqual(employee.consent_purpose, 'Payroll and HR governance.')
        self.assertEqual(employee.data_retention_period, '6 years post-exit.')
        self.assertEqual(employee.declarant_name, 'Adeyemi Tunde')
        self.assertTrue(employee.employee_declaration_signature)
        self.assertEqual(employee.employee_declaration_date, date.today())
        self.assertEqual(employee.hr_officer_designation, 'HR Officer, ZGIL')
        self.assertEqual(employee.employee_id_number, 'ZG-9001')

    def test_guarantor_signature_saves(self):
        employee = self._new_employee()
        guarantor = self.env['hr.employee.guarantor'].create({
            'employee_id': employee.id,
            'full_name': 'Guarantor One',
            'occupation': 'Engineer',
            'residential_address': 'Lagos',
            'phone': '09000000001',
            'relationship': 'Uncle',
            'signature': b'Z3VhcmFudG9y',
            'signature_date': date.today(),
        })
        self.assertTrue(guarantor.signature)
        self.assertEqual(guarantor.signature_date, date.today())

    def test_section_o_signoffs_record_their_dates(self):
        employee = self._new_employee()
        employee.with_user(self.hr_officer).action_start_onboarding()
        employee.with_user(self.hr_manager).write({
            'hr_officer_designation': 'HR Officer, ZGIL',
        })
        employee.with_user(self.hr_officer).action_hr_officer_signoff()
        self.assertEqual(employee.hr_officer_signoff_date, date.today())
        employee.with_user(self.department_head).action_manager_signoff()
        self.assertEqual(employee.reporting_manager_signoff_date, date.today())
