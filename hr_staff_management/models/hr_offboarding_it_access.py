from odoo import models, fields, api
from odoo.exceptions import ValidationError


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
    due_date = fields.Date(
        related='offboarding_id.last_working_day', store=True,
        string='Target Revocation Date (LWD)', readonly=True)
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

    is_revoked_after_lwd = fields.Boolean(
        string='Revoked After Last Working Day?',
        compute='_compute_revoked_after_lwd',
        store=True,
    )
    exception_reason = fields.Text(string='Late Revocation Exception Reason')
    exception_approver_id = fields.Many2one('res.users', string='Exception Approver')

    @api.depends('revocation_datetime', 'offboarding_id.last_working_day')
    def _compute_revoked_after_lwd(self):
        for rec in self:
            if rec.revocation_datetime and rec.offboarding_id.last_working_day:
                revocation_date = fields.Date.to_date(rec.revocation_datetime)
                rec.is_revoked_after_lwd = revocation_date > rec.offboarding_id.last_working_day
            else:
                rec.is_revoked_after_lwd = False

    @api.constrains('is_revoked_after_lwd', 'exception_reason', 'exception_approver_id', 'revocation_status')
    def _check_late_revocation_exception(self):
        for rec in self:
            if rec.revocation_status == 'revoked' and rec.is_revoked_after_lwd:
                if not rec.exception_reason or not rec.exception_approver_id:
                    raise ValidationError(
                        f"IT access revocation for '{rec.system_name}' occurred after the Last Working Day ({rec.offboarding_id.last_working_day}). "
                        "An exception reason and exception approver are required for late revocation."
                    )

