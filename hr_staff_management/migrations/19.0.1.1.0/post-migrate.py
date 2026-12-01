# -*- coding: utf-8 -*-
"""Data migrations for the 19.0.1.1.0 release of hr_staff_management.

* Backfills the first appointment record for employees that existed before the
  appointment history model (DECISION 9 - reuse hr.version data as the first
  appointment instead of splitting existing names).
* Creates the settlement summary for offboardings that already carry
  settlement lines, so existing records reach the new closure gate.
"""
from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})

    employees = env['hr.employee'].with_context(active_test=False).search([
        ('appointment_ids', '=', False),
    ])
    Appointment = env['hr.employee.appointment']
    for employee in employees:
        if not (employee.job_id or employee.department_id):
            continue
        Appointment.create({
            'employee_id': employee.id,
            'job_id': employee.job_id.id,
            'department_id': employee.department_id.id,
            'manager_id': employee.parent_id.id,
            'grade_id': employee.grade_id.id,
            'duty_station': employee.work_location_duty_station,
            'work_location_id': employee.work_location_id.id,
            'employment_type': employee.employment_type or 'permanent',
            'start_date': (
                employee.date_of_first_appointment
                or (employee.create_date and employee.create_date.date())
            ),
            'confirmation_date': employee.date_of_confirmation,
            'appointment_type': 'initial',
            'is_current': True,
        })

    records = env['hr.offboarding.record'].search([
        ('settlement_ids', '!=', False),
        ('settlement_summary_ids', '=', False),
    ])
    Summary = env['hr.offboarding.settlement.summary']
    for record in records:
        Summary.create({'offboarding_id': record.id})
