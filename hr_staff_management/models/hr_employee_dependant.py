from odoo import models, fields


class HrEmployeeDependant(models.Model):
    """Section I: Spouse and Dependant Information."""
    _name = 'hr.employee.dependant'
    _description = 'Employee Dependants (Spouse, Children, Parents)'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    sequence = fields.Integer(string='S/N', default=10)
    full_name = fields.Char(string='Full Name', required=True)
    relationship = fields.Selection([
        ('spouse', 'Spouse'),
        ('child', 'Child'),
        ('parent', 'Parent'),
        ('other', 'Other'),
    ], string='Relationship', required=True)
    date_of_birth = fields.Date(string='Date of Birth')
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
    ], string='Gender')
    phone = fields.Char(string='Phone Number')
    occupation = fields.Char(string='Occupation')
    residential_address = fields.Text(string='Residential Address')
