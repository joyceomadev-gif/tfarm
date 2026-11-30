from odoo import models, fields, api
from odoo.exceptions import ValidationError

CASE_STATUSES = [
    ('draft', 'Draft Case'),
    ('in_progress', 'Screening In Progress'),
    ('review_pending', 'Under Review'),
    ('discrepancy_raised', 'Discrepancy Raised'),
    ('cleared', 'Cleared / Approved'),
    ('failed', 'Screening Failed / Rejected'),
    ('closed', 'Closed & Archived'),
]


class HrScreeningCase(models.Model):
    """
    Master background screening case per employee.
    Linked to the employee's onboarding record and retained throughout employment.
    Access strictly restricted to Designated HR Screening Officer & Managing Director.
    """
    _name = 'hr.screening.case'
    _description = 'Employee Background Screening & Due Diligence Case'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date DESC'
    _rec_name = 'reference'

    reference = fields.Char(
        string='Case Reference', readonly=True, copy=False, default=lambda self: 'New')
    state = fields.Selection(
        CASE_STATUSES, string='Case Status', default='draft', tracking=True)

    # Employee linkage
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, tracking=True, ondelete='restrict')
    department_id = fields.Many2one(
        related='employee_id.department_id', store=True, readonly=True)
    job_id = fields.Many2one(
        related='employee_id.job_id', store=True, readonly=True)
    employment_type = fields.Selection(
        related='employee_id.employment_type', store=True, readonly=True)
    date_of_appointment = fields.Date(
        related='employee_id.date_of_first_appointment', store=True, readonly=True)

    # Template
    template_id = fields.Many2one(
        'hr.screening.template', string='Screening Profile Template',
        help='Populates mandatory and role-specific checks.')

    # Responsibility
    assigned_officer_id = fields.Many2one(
        'res.users', string='Lead Verification Officer', tracking=True)
    date_assigned = fields.Date(
        string='Date Assigned', default=fields.Date.today)
    start_date = fields.Date(string='Screening Commencement Date')
    completion_date = fields.Date(string='Screening Completion Date')

    # Review & Final Sign-off
    reviewed_by_id = fields.Many2one(
        'res.users', string='Reviewed By (HR Manager / Officer)', tracking=True)
    review_date = fields.Date(string='Review Date')
    approved_by_id = fields.Many2one(
        'res.users', string='Final Approval By (Managing Director)', tracking=True)
    approval_date = fields.Date(string='Final Approval Date')
    final_screening_report = fields.Text(string='Executive Screening Summary & Report')

    # Check Lines
    check_ids = fields.One2many(
        'hr.screening.check', 'case_id', string='Screening & Verification Checks')

    # Summary metrics
    total_checks_count = fields.Integer(
        string='Total Checks', compute='_compute_check_metrics', store=True)
    verified_checks_count = fields.Integer(
        string='Verified', compute='_compute_check_metrics', store=True)
    pending_checks_count = fields.Integer(
        string='Pending', compute='_compute_check_metrics', store=True)
    discrepancy_count = fields.Integer(
        string='Discrepancies', compute='_compute_check_metrics', store=True)
    mandatory_unverified_count = fields.Integer(
        string='Mandatory Incomplete', compute='_compute_check_metrics', store=True)

    @api.depends('check_ids', 'check_ids.status', 'check_ids.is_mandatory')
    def _compute_check_metrics(self):
        for case in self:
            checks = case.check_ids
            case.total_checks_count = len(checks)
            case.verified_checks_count = len(checks.filtered(lambda c: c.status in ('verified', 'closed')))
            case.pending_checks_count = len(checks.filtered(lambda c: c.status in ('pending', 'submitted', 'not_submitted')))
            case.discrepancy_count = len(checks.filtered(lambda c: c.status in ('discrepancy', 'rejected')))
            case.mandatory_unverified_count = len(checks.filtered(
                lambda c: c.is_mandatory and c.status not in ('verified', 'closed', 'not_applicable')
            ))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code('hr.screening.case') or 'New'
        cases = super().create(vals_list)
        for case in cases:
            if case.template_id:
                case.action_load_template_checks()
            elif not case.check_ids:
                case.action_load_default_checks()
        return cases

    def action_load_template_checks(self):
        """Loads checks from the selected template."""
        self.ensure_one()
        if not self.template_id:
            return
        for line in self.template_id.line_ids:
            self.env['hr.screening.check'].create({
                'case_id': self.id,
                'category': line.category,
                'verification_item': line.verification_item,
                'is_mandatory': line.is_mandatory,
                'verification_method': line.default_verification_method,
                'status': 'not_submitted',
            })

    def action_load_default_checks(self):
        """Pre-populates the 15 standard checks as specified in document."""
        self.ensure_one()
        standard_items = [
            ('identity', 'National Identity Number (NIN) Verification', True),
            ('identity', 'International Passport / Government ID Verification', False),
            ('identity', 'Age / Date of Birth & Address Verification', True),
            ('guarantor_reference', 'First & Second Guarantor Verification', True),
            ('guarantor_reference', 'Character & Professional Reference Verification', True),
            ('employment_history', 'Previous Employer & Responsibilities Verification', True),
            ('education', 'Educational Certificates & Graduation Verification', True),
            ('professional_license', 'Professional Membership & Licensing Verification', False),
            ('character_security', 'Police Character Certificate & Criminal Record Check', True),
            ('financial_credit', 'Credit History & Financial Integrity Assessment', False),
            ('corporate_directorship', 'CAC Directorship Search & Conflict of Interest Verification', False),
            ('regulatory_sanctions', 'Sanctions, PEP & Global Watchlist Screening', True),
            ('digital_footprint', 'Public Social Media & Reputational Risk Assessment', False),
            ('medical_fitness', 'Fitness to Work & Medical Fitness Certificate', True),
            ('substance_drug', 'Substance / Drug Screening Test Result', False),
            ('legal_litigation', 'Civil Litigation & Relevant Court Record Search', False),
            ('psychometric_competency', 'Psychometric / Competency Assessment', False),
            ('source_register', 'Consolidated Source Document Received Checklist', True),
        ]
        for cat, item, mandatory in standard_items:
            self.env['hr.screening.check'].create({
                'case_id': self.id,
                'category': cat,
                'verification_item': item,
                'is_mandatory': mandatory,
                'status': 'not_submitted',
            })

    def action_start_screening(self):
        for rec in self:
            rec.state = 'in_progress'
            rec.start_date = fields.Date.today()
            rec.message_post(body='Screening commenced.')

    def action_submit_for_review(self):
        for rec in self:
            rec.state = 'review_pending'
            rec.message_post(body='Screening completed by officer; submitted for review.')

    def action_clear_and_approve(self):
        for rec in self:
            if rec.mandatory_unverified_count > 0:
                raise ValidationError(
                    f'Cannot approve case. {rec.mandatory_unverified_count} mandatory check(s) are not verified or resolved.')
            rec.state = 'cleared'
            rec.completion_date = fields.Date.today()
            rec.approved_by_id = self.env.user
            rec.approval_date = fields.Date.today()
            rec.message_post(body='Background screening cleared and approved by Managing Director / Authorized HR Appointee.')

    def action_reject(self):
        for rec in self:
            rec.state = 'failed'
            rec.completion_date = fields.Date.today()
            rec.approved_by_id = self.env.user
            rec.approval_date = fields.Date.today()
            rec.message_post(body='Background screening marked as FAILED.')

    def action_close(self):
        for rec in self:
            rec.state = 'closed'
            rec.message_post(body='Screening case closed and permanently archived.')
