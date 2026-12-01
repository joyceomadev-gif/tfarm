from odoo import models, fields, api
from odoo.exceptions import AccessError


DOCUMENT_TYPES = [
    ('passport_photo', 'Passport Photograph'),
    ('cv', 'Curriculum Vitae (CV)'),
    ('educational_cert', 'Educational Certificates'),
    ('professional_cert', 'Professional Certificates'),
    ('birth_certificate', 'Birth Certificate / Age Declaration'),
    ('means_of_id', 'Means of Identification'),
    ('previous_employment', 'Previous Employment Documents'),
    ('guarantor_form', 'Guarantor Forms'),
    ('medical_report', 'Medical Information / Report'),
    ('other', 'Other Supporting Documents'),
]

DOCUMENT_STATUS = [
    ('not_submitted', 'Not Submitted'),
    ('submitted', 'Submitted'),
    ('pending_verification', 'Pending Verification'),
    ('verified', 'Verified'),
    ('discrepancy', 'Discrepancy Identified'),
    ('rejected', 'Rejected'),
    ('not_applicable', 'Not Applicable'),
]


class HrOnboardingDocument(models.Model):
    """
    Section O-II: Onboarding Document Received and Verification Checklist.
    One record per document type per employee.
    """
    _name = 'hr.onboarding.document'
    _description = 'Employee Onboarding Document Checklist'
    _order = 'sequence'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    sequence = fields.Integer(string='S/N', default=10)
    document_type = fields.Selection(
        DOCUMENT_TYPES, string='Document Description', required=True)
    custom_description = fields.Char(string='Custom Description')
    status = fields.Selection(
        DOCUMENT_STATUS, string='Status',
        default='not_submitted', required=True)
    date_received = fields.Date(string='Date Received')
    received_by_id = fields.Many2one('res.users', string='Received By')
    date_verified = fields.Date(string='Date Verified')
    verified_by_id = fields.Many2one('res.users', string='Verified By')
    remarks = fields.Text(string='Remarks')
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_onboarding_doc_attachment_rel',
        'doc_id', 'attachment_id',
        string='Attached Documents')

    def _check_manager(self, action):
        if self.env.su or self.env.user.has_group('hr.group_hr_manager'):
            return
        raise AccessError(
            "Only HR Managers can %s onboarding document checklist items." % action)

    @api.model_create_multi
    def create(self, vals_list):
        self._check_manager('add')
        return super().create(vals_list)

    def write(self, vals):
        self._check_manager('modify')
        return super().write(vals)

    def unlink(self):
        self._check_manager('delete')
        return super().unlink()

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = dict(DOCUMENT_TYPES).get(rec.document_type, rec.custom_description or 'Document')
