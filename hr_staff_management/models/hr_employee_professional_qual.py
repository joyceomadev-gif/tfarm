from odoo import models, fields, api
from odoo.exceptions import ValidationError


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
    year = fields.Integer(string='Year Awarded')
    expiry_date = fields.Date(string='Expiry / Renewal Date')

    @api.constrains('year')
    def _check_year(self):
        for rec in self:
            if rec.year and (rec.year < 1900 or rec.year > 2100):
                raise ValidationError("Year Awarded must be a valid 4-digit calendar year (e.g. 1900 to 2100).")
