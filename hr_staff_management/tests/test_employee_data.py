from datetime import date

from odoo.exceptions import ValidationError

from .common import HrStaffCase


class TestEmployeeName(HrStaffCase):
    """T-01 / PD-01: composed name from the split parts."""

    def test_split_only_create_composes_name(self):
        employee = self.env['hr.employee'].create({
            'surname': 'Bello',
            'first_name': 'Musa',
        })
        self.assertEqual(employee.name, 'Bello Musa')

    def test_full_split_composes_name(self):
        employee = self.env['hr.employee'].create({
            'surname': 'Bello',
            'first_name': 'Musa',
            'other_names': 'Ibrahim',
        })
        self.assertEqual(employee.name, 'Bello Musa Ibrahim')

    def test_changing_a_part_updates_name(self):
        employee = self.env['hr.employee'].create({
            'surname': 'Bello',
            'first_name': 'Musa',
        })
        employee.write({'first_name': 'Aminu'})
        self.assertEqual(employee.name, 'Bello Aminu')

    def test_server_action_splits_existing_name(self):
        employee = self.env['hr.employee'].create({'name': 'Chidi Nwosu Emeka'})
        self.assertFalse(employee.surname)
        employee.action_split_name()
        self.assertEqual(employee.first_name, 'Chidi')
        self.assertEqual(employee.other_names, 'Nwosu')
        self.assertEqual(employee.surname, 'Emeka')


class TestEmployeeIdentityValidation(HrStaffCase):
    """PD-07: NUBAN, NIN and BVN lengths."""

    def test_valid_nuban_is_accepted(self):
        bank = self.env['hr.employee.bank'].create({
            'employee_id': self.employee.id,
            'bank_name': 'Zenith',
            'account_type': 'savings',
            'account_name': 'Ada Okoro',
            'nuban': '0123456789',
        })
        self.assertEqual(bank.nuban, '0123456789')

    def test_invalid_nuban_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hr.employee.bank'].create({
                'employee_id': self.employee.id,
                'bank_name': 'Zenith',
                'account_type': 'savings',
                'account_name': 'Ada Okoro',
                'nuban': '12345',
            })

    def test_invalid_nin_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hr.employee.statutory'].create({
                'employee_id': self.employee.id,
                'nin': '123',
            })

    def test_invalid_bvn_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hr.employee.statutory'].create({
                'employee_id': self.employee.id,
                'bvn': '012345678901',
            })


class TestEmployeePeriods(HrStaffCase):
    """PD-08: real dates and year fields with ordered periods."""

    def test_reversed_education_period_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hr.employee.education'].create({
                'employee_id': self.employee.id,
                'institution': 'University of Lagos',
                'qualification': 'B.Sc',
                'date_from': date(2020, 9, 1),
                'date_to': date(2019, 9, 1),
            })

    def test_ordered_education_period_is_accepted(self):
        line = self.env['hr.employee.education'].create({
            'employee_id': self.employee.id,
            'institution': 'University of Lagos',
            'qualification': 'B.Sc',
            'date_from': date(2016, 9, 1),
            'date_to': date(2020, 7, 1),
        })
        self.assertEqual(line.date_to.year, 2020)

    def test_reversed_work_experience_period_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hr.employee.work.experience'].create({
                'employee_id': self.employee.id,
                'employer': 'Acme',
                'position': 'Analyst',
                'date_from': date(2021, 1, 1),
                'date_to': date(2020, 1, 1),
            })

    def test_qualification_year_is_an_integer(self):
        line = self.env['hr.employee.professional.qual'].create({
            'employee_id': self.employee.id,
            'awarding_body': 'ICAN',
            'certification': 'ACA',
            'year': 2019,
        })
        self.assertEqual(line.year, 2019)
        with self.assertRaises(ValidationError):
            line.year = 1500


class TestEmployeeChildren(HrStaffCase):
    """PD-04: children count cannot diverge from the dependants table."""

    def test_count_without_rows_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hr.employee'].create({
                'surname': 'Eze',
                'first_name': 'Ngozi',
                'has_children': 'yes',
                'number_of_children': 3,
            })

    def test_count_matching_rows_is_accepted(self):
        employee = self.env['hr.employee'].create({
            'surname': 'Eze',
            'first_name': 'Ngozi',
            'has_children': 'yes',
            'number_of_children': 3,
            'dependant_ids': [
                (0, 0, {'full_name': 'Child One', 'relationship': 'child'}),
                (0, 0, {'full_name': 'Child Two', 'relationship': 'child'}),
                (0, 0, {'full_name': 'Child Three', 'relationship': 'child'}),
            ],
        })
        self.assertEqual(employee.number_of_children, 3)

    def test_rows_without_count_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hr.employee'].create({
                'surname': 'Eze',
                'first_name': 'Ngozi',
                'has_children': 'yes',
                'number_of_children': 0,
                'dependant_ids': [
                    (0, 0, {'full_name': 'Child One', 'relationship': 'child'}),
                ],
            })


class TestAppointmentHistory(HrStaffCase):
    """PD-05: per-appointment records drive the employee fields."""

    def test_first_appointment_created_with_employee(self):
        employee = self.env['hr.employee'].create({
            'surname': 'Danjuma',
            'first_name': 'Halima',
            'department_id': self.department.id,
        })
        self.assertEqual(len(employee.appointment_ids), 1)
        self.assertTrue(employee.appointment_ids.is_current)

    def test_second_appointment_keeps_the_first(self):
        job_a = self.env['hr.job'].create({'name': 'Field Officer'})
        job_b = self.env['hr.job'].create({'name': 'Farm Manager'})
        employee = self.env['hr.employee'].create({
            'surname': 'Danjuma',
            'first_name': 'Halima',
            'job_id': job_a.id,
            'department_id': self.department.id,
        })
        default_department = employee.department_id
        other_department = self.env['hr.department'].create({'name': 'Production'})
        self.env['hr.employee.appointment'].create({
            'employee_id': employee.id,
            'job_id': job_b.id,
            'department_id': other_department.id,
            'start_date': date(2026, 1, 1),
            'appointment_type': 'promotion',
            'is_current': True,
        })
        self.assertEqual(len(employee.appointment_ids), 2)
        first = employee.appointment_ids.filtered(lambda a: a.job_id == job_a)
        self.assertEqual(len(first), 1)
        self.assertFalse(first.is_current)
        self.assertEqual(employee.job_id, job_b)
        self.assertEqual(employee.department_id, other_department)
        self.assertNotEqual(default_department, employee.department_id)

    def test_reversed_appointment_dates_are_rejected(self):
        with self.assertRaises(ValidationError):
            self.env['hr.employee.appointment'].create({
                'employee_id': self.employee.id,
                'start_date': date(2026, 1, 1),
                'end_date': date(2025, 1, 1),
            })


class TestEmploymentFields(HrStaffCase):
    """OFF-02 / TRN-01: employee ID, grade and work location exist and save."""

    def test_grade_and_work_location_save(self):
        grade = self.env['hr.employee.grade'].create({'name': 'Level 4', 'code': 'L4'})
        self.employee.write({
            'grade_id': grade.id,
            'work_location_duty_station': 'Abuja Depot',
        })
        self.assertEqual(self.employee.grade_id, grade)
        self.assertEqual(self.employee.work_location_duty_station, 'Abuja Depot')
        self.assertEqual(self.employee.employee_id_number, 'ZG-0001')

class TestCurrentAppointmentDrivesEmployee(HrStaffCase):
    """DECISION 9: the current appointment drives the employee fields."""

    def test_new_current_appointment_updates_employee(self):
        first = self.employee.appointment_ids
        self.assertEqual(len(first), 1)
        new_department = self.env['hr.department'].create({'name': 'Finance'})
        job = self.env['hr.job'].create({'name': 'Finance Officer'})
        self.env['hr.employee.appointment'].create({
            'employee_id': self.employee.id,
            'job_id': job.id,
            'department_id': new_department.id,
            'appointment_type': 'promotion',
            'is_current': True,
        })
        self.employee.invalidate_recordset()
        self.assertEqual(self.employee.department_id, new_department)
        self.assertEqual(self.employee.job_id, job)
        self.assertFalse(first.is_current)
        self.assertEqual(len(self.employee.appointment_ids), 2)
        self.assertEqual(
            self.employee.appointment_id,
            self.employee.appointment_ids.filtered('is_current'))

    def test_editing_the_current_appointment_updates_employee(self):
        current = self.employee.appointment_ids.filtered('is_current')
        other_department = self.env['hr.department'].create({'name': 'Logistics'})
        current.write({'department_id': other_department.id})
        self.employee.invalidate_recordset()
        self.assertEqual(self.employee.department_id, other_department)
