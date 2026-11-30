from odoo import models, fields
from odoo.exceptions import ValidationError


class HrEmployeeKin(models.Model):
    """Section H: Next of Kin Information."""
    _name = 'hr.employee.kin'
    _description = 'Employee Next of Kin'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    full_name = fields.Char(string='Full Name', required=True)
    relationship = fields.Char(string='Relationship', required=True)
    phone = fields.Char(string='Phone Number', required=True)
    alt_phone = fields.Char(string='Alternative Phone Number')
    occupation = fields.Char(string='Occupation')
    email = fields.Char(string='Email Address')
    residential_address = fields.Text(string='Residential Address')
    is_primary = fields.Boolean(string='Primary Next of Kin', default=False)
