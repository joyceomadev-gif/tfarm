from odoo import models, fields
from odoo.exceptions import ValidationError


class HrEmployeeGuarantor(models.Model):
    """Section M: Guarantor Information (minimum two required)."""
    _name = 'hr.employee.guarantor'
    _description = 'Employee Guarantor'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Guarantor #', default=10)
    full_name = fields.Char(string='Full Name', required=True)
    occupation = fields.Char(string='Occupation', required=True)
    employer_organisation = fields.Char(string='Employer / Organisation')
    designation = fields.Char(string='Designation')
    residential_address = fields.Text(string='Residential Address', required=True)
    office_address = fields.Text(string='Office Address')
    phone = fields.Char(string='Phone Number', required=True)
    alt_phone = fields.Char(string='Alternative Phone Number')
    email = fields.Char(string='Email Address')
    relationship = fields.Char(string='Relationship with Employee', required=True)
    signature = fields.Binary(string='Guarantor Signature')
    signature_date = fields.Date(string='Date Signed')
    guarantor_form_attachment = fields.Many2many(
        'ir.attachment',
        'hr_employee_guarantor_attachment_rel',
        'guarantor_id', 'attachment_id',
        string='Signed Guarantor Form')
    # Verification
    verification_status = fields.Selection([
        ('pending', 'Pending Verification'),
        ('verified', 'Verified'),
        ('failed', 'Verification Failed'),
    ], string='Verification Status', default='pending')
    verification_date = fields.Date(string='Date Verified')
    verification_notes = fields.Text(string='Verification Notes')
