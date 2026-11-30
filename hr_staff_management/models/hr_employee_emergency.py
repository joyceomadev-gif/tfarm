from odoo import models, fields


class HrEmployeeEmergency(models.Model):
    """Section J: Emergency Contact Information."""
    _name = 'hr.employee.emergency'
    _description = 'Employee Emergency Contact'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    full_name = fields.Char(string='Full Name', required=True)
    relationship = fields.Char(string='Relationship', required=True)
    primary_phone = fields.Char(string='Primary Phone Number', required=True)
    alt_phone = fields.Char(string='Alternative Phone Number')
    residential_address = fields.Text(string='Residential Address')
    is_primary = fields.Boolean(string='Primary Emergency Contact', default=False)
