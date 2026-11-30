from odoo import models, fields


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
    date_from = fields.Char(string='From (Year)')
    date_to = fields.Char(string='To (Year)')
