from odoo import models, fields
from odoo.exceptions import ValidationError


class HrEmployeeReference(models.Model):
    """Section K: Personal and Professional References (minimum two required)."""
    _name = 'hr.employee.reference'
    _description = 'Employee Professional Reference'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Ref #', default=10)
    full_name = fields.Char(string='Full Name', required=True)
    designation = fields.Char(string='Designation')
    organisation = fields.Char(string='Organisation / Employer')
    relationship = fields.Char(string='Relationship to Employee')
    phone = fields.Char(string='Phone Number', required=True)
    email = fields.Char(string='Email Address')
    address = fields.Text(string='Contact Address')
    reference_type = fields.Selection([
        ('professional', 'Professional'),
        ('personal', 'Personal / Character'),
    ], string='Reference Type', default='professional', required=True)
    # Verification tracking
    verification_status = fields.Selection([
        ('not_contacted', 'Not Contacted'),
        ('contacted', 'Contacted'),
        ('verified', 'Verified'),
        ('unresponsive', 'Unresponsive'),
        ('adverse', 'Adverse Feedback'),
    ], string='Verification Status', default='not_contacted')
    verification_date = fields.Date(string='Date Verified')
    verification_notes = fields.Text(string='Verification Notes')
