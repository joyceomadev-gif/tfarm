from odoo import models, fields, api
from odoo.exceptions import ValidationError

CHECK_CATEGORIES = [
    ('identity', '1. Identity and Personal Information Verification'),
    ('guarantor_reference', '2. Guarantor and Reference Verification'),
    ('employment_history', '3. Employment History Verification'),
    ('education', '4. Educational Qualification Verification'),
    ('professional_license', '5. Professional Qualification and Licensing Verification'),
    ('character_security', '6. Character and Security Verification'),
    ('financial_credit', '7. Financial Integrity and Credit Verification'),
    ('corporate_directorship', '8. Corporate Directorship and Conflict-of-Interest Verification'),
    ('regulatory_sanctions', '9. Regulatory, Sanctions and Watchlist Screening'),
    ('digital_footprint', '10. Digital Footprint and Social Media Verification'),
    ('medical_fitness', '11. Medical, Health and Fitness Verification'),
    ('substance_drug', '12. Substance and Drug Screening'),
    ('legal_litigation', '13. Legal and Litigation Verification'),
    ('psychometric_competency', '14. Psychometric and Competency Assessment'),
    ('source_register', '15. Source Document Verification Register'),
]

SENSITIVE_CATEGORIES = [
    'medical_fitness',
    'financial_credit',
    'character_security',
    'substance_drug',
    'digital_footprint',
]

VERIFICATION_STATUSES = [
    ('not_submitted', 'Not Submitted'),
    ('submitted', 'Submitted'),
    ('pending', 'Pending Verification'),
    ('verified', 'Verified / Authenticated'),
    ('discrepancy', 'Discrepancy Identified'),
    ('rejected', 'Rejected / Failed'),
    ('not_applicable', 'Not Applicable'),
    ('closed', 'Approved / Closed'),
]


class HrScreeningCheck(models.Model):
    """
    Section 15: Source Document Verification Register.
    Individual verification record for each check item of an employee.
    """
    _name = 'hr.screening.check'
    _description = 'Screening & Verification Item'
    _order = 'category, sequence'

    case_id = fields.Many2one(
        'hr.screening.case', string='Screening Case', required=True, ondelete='cascade')
    employee_id = fields.Many2one(
        related='case_id.employee_id', store=True, readonly=True)
    sequence = fields.Integer(string='Sequence', default=10)

    category = fields.Selection(
        CHECK_CATEGORIES, string='Check Category', required=True)
    verification_item = fields.Char(
        string='Verification Item', required=True)
    is_mandatory = fields.Boolean(
        string='Mandatory', default=True)

    # Document details
    source_document = fields.Char(
        string='Source Document Submitted',
        help='E.g., National ID Card, Degree Certificate, CAC Certificate, etc.')
    document_reference_number = fields.Char(
        string='Document Reference / Certificate / ID Number')
    issuing_authority = fields.Char(
        string='Issuing Authority / Institution')
    date_submitted = fields.Date(string='Date Received / Submitted')

    # Verification workflow
    verification_required = fields.Boolean(
        string='Verification Required', default=True)
    verification_method = fields.Selection([
        ('online', 'Online / Portal Verification'),
        ('physical', 'Physical Inspection / In-person Visit'),
        ('written', 'Written Confirmation'),
        ('third_party', 'Third-Party Verification Agency'),
    ], string='Verification Method', default='online')

    status = fields.Selection(
        VERIFICATION_STATUSES, string='Verification Status',
        default='not_submitted', required=True)

    # Responsibility & Accountability
    verification_officer_id = fields.Many2one(
        'res.users', string='Assigned Verification Officer')
    verification_officer_dept = fields.Char(
        string="Officer's Department", default='Human Resources')
    date_verified = fields.Date(string='Date Verified')
    verification_remarks = fields.Text(string='Findings & Observations')

    # Supporting Evidence
    supporting_evidence = fields.Many2many(
        'ir.attachment',
        'hr_screening_check_evidence_rel',
        'check_id', 'attachment_id',
        string='Verification Report / Evidence Attachment')

    # Approving Officer
    reviewer_officer_id = fields.Many2one(
        'res.users', string='Reviewer / Approving Officer')
    approval_date = fields.Date(string='Approval Date')

    # BGC-08: Sensitive Checks Consent & Justification
    consent_obtained = fields.Boolean(
        string='Consent Obtained', default=False)
    consent_date = fields.Date(string='Consent Date')
    consent_document_ids = fields.Many2many(
        'ir.attachment',
        'hr_screening_consent_attachment_rel',
        'check_id', 'attachment_id',
        string='Signed Consent Document')
    lawful_basis = fields.Selection([
        ('consent', 'Explicit Data Subject Consent'),
        ('legal_obligation', 'Legal / Regulatory Obligation'),
        ('employment_contract', 'Employment Contract / Pre-contractual'),
        ('legitimate_interest', 'Legitimate Business Interest'),
    ], string='Lawful Basis / Purpose', default='consent')
    proportionality_justification = fields.Text(
        string='Proportionality Justification',
        help='Justification why this sensitive check is necessary and proportionate to the role.')

    def action_mark_submitted(self):
        for rec in self:
            rec.status = 'submitted'
            rec.date_submitted = fields.Date.today()

    def action_start_verification(self):
        for rec in self:
            if rec.category in SENSITIVE_CATEGORIES and not rec.consent_obtained:
                raise ValidationError(
                    f"Consent is required before starting verification for sensitive category '{dict(CHECK_CATEGORIES).get(rec.category)}'. "
                    "Please record employee consent, consent date, and proportionality justification.")
            rec.status = 'pending'
            if not rec.verification_officer_id:
                rec.verification_officer_id = self.env.user

    def action_mark_verified(self):
        for rec in self:
            rec.status = 'verified'
            rec.date_verified = fields.Date.today()
            if not rec.verification_officer_id:
                rec.verification_officer_id = self.env.user

    def action_mark_discrepancy(self):
        for rec in self:
            rec.status = 'discrepancy'
            rec.date_verified = fields.Date.today()

    def action_mark_rejected(self):
        for rec in self:
            rec.status = 'rejected'
            rec.date_verified = fields.Date.today()

    def action_mark_not_applicable(self):
        for rec in self:
            rec.status = 'not_applicable'

    def action_approve_close(self):
        for rec in self:
            rec.status = 'closed'
            rec.reviewer_officer_id = self.env.user
            rec.approval_date = fields.Date.today()
