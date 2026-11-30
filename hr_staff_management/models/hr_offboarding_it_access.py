from odoo import models, fields


class HrOffboardingItAccess(models.Model):
    """
    Section E: IT and Physical Access Revocation Register.
    Design rule: IT revocation does NOT wait for Finance clearance.
    It proceeds independently from the asset_recovery or handover stage.
    """
    _name = 'hr.offboarding.it.access'
    _description = 'Offboarding IT & Physical Access Revocation'
    _order = 'sequence'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    sequence = fields.Integer(string='#', default=10)
    system_name = fields.Char(string='System / Access Description', required=True)
    access_type = fields.Selection([
        ('email', 'Official Email Account'),
        ('erp', 'ERP / Business Application'),
        ('network', 'Company Network Access'),
        ('vpn', 'VPN / Remote Access'),
        ('cloud', 'Cloud Storage'),
        ('banking', 'Financial / Banking System'),
        ('website', 'Company Website / Admin'),
        ('biometric', 'Biometric Access'),
        ('building', 'Building / Office Access Card'),
        ('cctv', 'CCTV / Security System'),
        ('shared_accounts', 'Shared Account Credentials'),
        ('third_party', 'Third-Party Application'),
        ('other', 'Other'),
    ], string='Access Type')
    employee_username = fields.Char(string='Employee Account / Username')
    revocation_datetime = fields.Datetime(string='Date and Time of Revocation')
    responsible_it_officer_id = fields.Many2one(
        'res.users', string='Responsible IT Officer')
    revocation_status = fields.Selection([
        ('pending', 'Pending'),
        ('revoked', 'Revoked'),
        ('not_applicable', 'Not Applicable'),
    ], string='Status', default='pending', required=True)
    remarks = fields.Text(string='Remarks')
    confirmation_attachment = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_it_attachment_rel',
        'it_id', 'attachment_id',
        string='IT Revocation Confirmation')
