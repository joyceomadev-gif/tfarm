from odoo import models, fields


EXIT_DOCUMENT_TYPES = [
    ('exit_letter', 'Exit Acceptance / Acknowledgement Letter'),
    ('resignation_acceptance', 'Resignation Acceptance / Termination / Retirement Letter'),
    ('handover_report', 'Handover Report'),
    ('asset_return_form', 'Asset Return Form'),
    ('it_revocation', 'IT Access Revocation Confirmation'),
    ('dept_clearance', 'Departmental Clearance Forms'),
    ('confidentiality', 'Confidentiality Reaffirmation Form'),
    ('exit_interview', 'Exit Interview Form'),
    ('final_settlement', 'Final Settlement Statement'),
    ('payment_confirmation', 'Payment Confirmation'),
    ('service_certificate', 'Certificate of Service / Employment'),
    ('other', 'Other Relevant Exit Document'),
]


class HrOffboardingExitDocument(models.Model):
    """Section K: Exit Documentation Issuance Register."""
    _name = 'hr.offboarding.exit.document'
    _description = 'Offboarding Exit Document Register'
    _order = 'sequence'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    sequence = fields.Integer(string='#', default=10)
    document_type = fields.Selection(
        EXIT_DOCUMENT_TYPES, string='Document', required=True)
    document_title = fields.Char(string='Document Title')
    is_mandatory = fields.Boolean(string='Mandatory', default=True)
    status = fields.Selection([
        ('not_generated', 'Not Generated'),
        ('generated', 'Generated'),
        ('issued', 'Issued to Employee'),
    ], string='Status', default='not_generated', required=True)
    is_required = fields.Selection([
        ('yes', 'Yes'),
        ('where_applicable', 'Where Applicable'),
        ('no', 'No'),
    ], string='Required', default='yes')
    generated_or_attached = fields.Boolean(string='Generated / Attached')
    date_issued = fields.Date(string='Date Issued')
    issued_by_id = fields.Many2one('res.users', string='Issued By')
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_exit_doc_attachment_rel',
        'exit_doc_id', 'attachment_id',
        string='Document Files')
    remarks = fields.Text(string='Remarks')

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = rec.document_title or dict(EXIT_DOCUMENT_TYPES).get(
                rec.document_type, 'Document')
