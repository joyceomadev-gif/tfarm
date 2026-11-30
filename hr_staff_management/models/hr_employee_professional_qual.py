from odoo import models, fields


class HrEmployeeProfessionalQual(models.Model):
    """Section F: Professional Qualifications and Memberships."""
    _name = 'hr.employee.professional.qual'
    _description = 'Employee Professional Qualifications & Memberships'
    _order = 'year DESC'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    sequence = fields.Integer(string='S/N', default=10)
    awarding_body = fields.Char(string='Awarding Body / Institution', required=True)
    certification = fields.Char(string='Certification / Membership', required=True)
    membership_number = fields.Char(string='Membership Number')
    year = fields.Char(string='Year')
    expiry_date = fields.Date(string='Expiry / Renewal Date')
