from odoo import models, fields, api
from odoo.exceptions import ValidationError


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

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_from > rec.date_to:
                raise ValidationError("Work Experience Start Date ('From') must be prior to or equal to End Date ('To').")
