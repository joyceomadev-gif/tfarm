from odoo import models, fields


class HrEmployeeWorkExperience(models.Model):
    """Section G: Previous Work Experience."""
    _name = 'hr.employee.work.experience'
    _description = 'Employee Previous Work Experience'
    _order = 'date_to DESC'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    sequence = fields.Integer(string='S/N', default=10)
    employer = fields.Char(string='Employer / Organisation', required=True)
    position = fields.Char(string='Position Held', required=True)
    date_from = fields.Date(string='From')
    date_to = fields.Date(string='To')
    reason_for_leaving = fields.Char(string='Reason for Leaving')
