from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrEmployeeAppointment(models.Model):
    """
    Employee Appointment History.
    Tracks appointments, promotions, transfers, and redeployments.
    The current active appointment drives the primary employee fields.
    """
    _name = 'hr.employee.appointment'
    _description = 'Employee Appointment Record'
    _order = 'start_date DESC, id DESC'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    job_id = fields.Many2one(
        'hr.job', string='Job Title / Position')
    department_id = fields.Many2one(
        'hr.department', string='Department')
    manager_id = fields.Many2one(
        'hr.employee', string='Reporting Officer / Supervisor')
    grade_id = fields.Many2one(
        'hr.employee.grade', string='Grade')
    duty_station = fields.Char(string='Duty Station / Work Location')
    work_location_id = fields.Many2one(
        'hr.work.location', string='Work Location')
    employment_type = fields.Selection([
        ('permanent', 'Permanent'),
        ('contract', 'Contract'),
        ('probation', 'Probation'),
        ('intern', 'Intern'),
        ('part_time', 'Part Time'),
        ('casual', 'Casual'),
        ('temporary', 'Temporary'),
    ], string='Employment Type', default='permanent')
    start_date = fields.Date(string='Start Date', required=True, default=fields.Date.today)
    end_date = fields.Date(string='End Date')
    confirmation_date = fields.Date(string='Date of Confirmation')
    appointment_type = fields.Selection([
        ('initial', 'Initial Appointment'),
        ('promotion', 'Promotion'),
        ('transfer', 'Transfer / Redeployment'),
        ('redesignation', 'Redesignation'),
        ('acting', 'Acting Capacity'),
    ], string='Appointment Type', default='initial')
    is_current = fields.Boolean(
        string='Current Appointment', default=True)
    notes = fields.Text(string='Notes / Terms')

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for rec in self:
            if rec.start_date and rec.end_date and rec.start_date > rec.end_date:
                raise ValidationError("Appointment Start Date must be prior to or equal to End Date.")

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            if rec.is_current:
                other_appointments = self.search([
                    ('employee_id', '=', rec.employee_id.id),
                    ('id', '!=', rec.id),
                    ('is_current', '=', True),
                ])
                if other_appointments:
                    other_appointments.write({'is_current': False})
                rec._sync_to_employee()
        return records

    def write(self, vals):
        res = super().write(vals)
        if vals.get('is_current'):
            for rec in self:
                other_appointments = self.search([
                    ('employee_id', '=', rec.employee_id.id),
                    ('id', '!=', rec.id),
                    ('is_current', '=', True),
                ])
                if other_appointments:
                    other_appointments.write({'is_current': False})
                rec._sync_to_employee()
        elif any(f in vals for f in ('job_id', 'department_id', 'manager_id', 'grade_id', 'duty_station', 'employment_type', 'confirmation_date')):
            for rec in self:
                if rec.is_current:
                    rec._sync_to_employee()
        return res

    def _sync_to_employee(self):
        """Synchronize current appointment fields into hr.employee."""
        for rec in self:
            emp_vals = {}
            if rec.job_id:
                emp_vals['job_id'] = rec.job_id.id
            if rec.department_id:
                emp_vals['department_id'] = rec.department_id.id
            if rec.manager_id:
                emp_vals['parent_id'] = rec.manager_id.id
            if rec.grade_id:
                emp_vals['grade_id'] = rec.grade_id.id
            if rec.duty_station:
                emp_vals['work_location_duty_station'] = rec.duty_station
            if rec.work_location_id:
                emp_vals['work_location_id'] = rec.work_location_id.id
            if rec.employment_type:
                emp_vals['employment_type'] = rec.employment_type
            if rec.confirmation_date:
                emp_vals['date_of_confirmation'] = rec.confirmation_date
            if emp_vals:
                rec.employee_id.sudo().write(emp_vals)

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.job_id.name or 'Appointment'} - {rec.start_date}"
