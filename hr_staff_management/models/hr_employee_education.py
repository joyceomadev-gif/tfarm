from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrEmployeeEducation(models.Model):
    """Section E: Educational Background."""
    _name = 'hr.employee.education'
    _description = 'Employee Education History'
    _order = 'date_to DESC'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    sequence = fields.Integer(string='S/N', default=10)
    institution = fields.Char(string='Institution Attended', required=True)
    qualification = fields.Char(string='Qualification Obtained', required=True)
    course = fields.Char(string='Course / Field of Study')
    date_from = fields.Date(string='Start Date')
    date_to = fields.Date(string='End Date')

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for rec in self:
            if rec.date_from and rec.date_to and rec.date_from > rec.date_to:
                raise ValidationError("Education Start Date ('From') must be prior to or equal to End Date ('To').")
