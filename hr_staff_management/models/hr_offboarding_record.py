from odoo import models, fields, api
from odoo.exceptions import ValidationError


EXIT_TYPES = [
    ('resignation', 'Resignation'),
    ('retirement', 'Retirement'),
    ('termination', 'Termination'),
    ('redundancy', 'Redundancy'),
    ('mutual_agreement', 'Mutual Agreement'),
    ('contract_expiry', 'Contract Expiry'),
    ('death_in_service', 'Death in Service'),
    ('abandonment', 'Abandonment of Duty'),
    ('dismissal', 'Dismissal'),
    ('other', 'Other (Specify)'),
]

OFFBOARDING_STATES = [
    ('draft', 'Draft'),
    ('initiated', 'Exit Initiated'),
    ('hr_review', 'HR Review'),
    ('handover', 'Handover & Knowledge Transfer'),
    ('asset_recovery', 'Asset Recovery'),
    ('it_clearance', 'IT & Access Clearance'),
    ('dept_clearance', 'Departmental Clearance'),
    ('exit_interview', 'Exit Interview & Confidentiality'),
    ('finance_settlement', 'Finance & Final Settlement'),
    ('exception_mgmt', 'Exception Management'),
    ('documentation', 'Documentation & Final Approval'),
    ('completed', 'Completed'),
    ('cancelled', 'Cancelled'),
]


class HrOffboardingRecord(models.Model):
    """
    Master offboarding record. One per exit event.
    Implements the 10-stage exit workflow from the offboarding spec.
    """
    _name = 'hr.offboarding.record'
    _description = 'Employee Offboarding Record'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'exit_initiation_date DESC'
    _rec_name = 'reference'

    reference = fields.Char(
        string='Reference', readonly=True, copy=False,
        default=lambda self: 'New')
    state = fields.Selection(
        OFFBOARDING_STATES, string='Stage', default='draft',
        tracking=True, group_expand='_expand_states')

    # ── Section A: Employee & Exit Details ───────────────────────────────────
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True,
        ondelete='restrict', tracking=True)
    department_id = fields.Many2one(
        related='employee_id.department_id', store=True,
        string='Department', readonly=True)
    job_id = fields.Many2one(
        related='employee_id.job_id', store=True,
        string='Designation', readonly=True)
    reporting_manager_id = fields.Many2one(
        related='employee_id.parent_id', store=True,
        string='Reporting Manager', readonly=True)
    employment_type = fields.Selection(
        related='employee_id.employment_type', store=True,
        string='Employment Type', readonly=True)
    date_of_first_appointment = fields.Date(
        related='employee_id.date_of_first_appointment', store=True, readonly=True)

    exit_type = fields.Selection(
        EXIT_TYPES, string='Exit Type / Reason', required=True, tracking=True)
    exit_type_other = fields.Char(string='Specify Other Exit Reason')
    exit_initiation_date = fields.Date(
        string='Exit Initiation Date', required=True,
        default=fields.Date.today, tracking=True)
    exit_notice_date = fields.Date(string='Date of Exit Notice', tracking=True)

    # KEY: These two are ALWAYS separate (doc requirement)
    last_working_day = fields.Date(
        string='Last Working Day', tracking=True,
        help='The last day the employee physically works in the office.')
    effective_exit_date = fields.Date(
        string='Effective Exit Date', tracking=True,
        help='The formal date employment ends (may differ from last working day during garden leave).')
    proposed_exit_date = fields.Date(string='Proposed Exit Date', tracking=True)

    exit_initiated_by = fields.Selection([
        ('employee', 'Employee'),
        ('management', 'Management / Company'),
    ], string='Exit Initiated By', tracking=True)
    reason_remarks = fields.Text(string='Reason / Remarks')
    exit_letter_attachment = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_exit_letter_rel',
        'offboarding_id', 'attachment_id',
        string='Exit / Resignation Letter')

    # Employee acknowledgement
    employee_acknowledged = fields.Boolean(
        string='Employee Written Acknowledgement Received', tracking=True)
    employee_ack_date = fields.Date(string='Employee Acknowledgement Date')
    hr_officer_confirmation_id = fields.Many2one(
        'res.users', string='HR Officer Confirmation')

    # ── Section B: Notice Period & Leave (HR) ────────────────────────────────
    notice_period_applicable = fields.Integer(
        string='Notice Period (Days)', tracking=True)
    notice_commencement_date = fields.Date(string='Notice Commencement Date')
    notice_expiry_date = fields.Date(string='Notice Expiry Date')
    notice_served = fields.Selection([
        ('yes', 'Yes'), ('no', 'No'), ('partially', 'Partially'),
    ], string='Notice Served', tracking=True)
    payment_in_lieu_of_notice = fields.Boolean(
        string='Payment in Lieu of Notice', tracking=True)
    outstanding_leave_days = fields.Float(string='Outstanding Annual Leave Balance (Days)')
    leave_encashment_amount = fields.Float(string='Leave Encashment Amount')
    garden_leave_applicable = fields.Boolean(
        string='Garden Leave Applicable', tracking=True)
    garden_leave_start = fields.Date(string='Garden Leave Commencement Date')
    restricted_duties_applicable = fields.Boolean(
        string='Restricted Duties Applicable', tracking=True)
    restricted_duties_start = fields.Date(string='Restricted Duties Commencement Date')
    restricted_duties_description = fields.Text(string='Restricted Duties Description')
    non_compete_reaffirmed = fields.Boolean(
        string='Non-Compete / Non-Solicitation Obligations Reaffirmed')
    hr_notice_confirmed = fields.Boolean(
        string='HR Notice Period Confirmation', tracking=True)

    # ── One2many Relations ────────────────────────────────────────────────────
    handover_ids = fields.One2many(
        'hr.offboarding.handover', 'offboarding_id', string='Handover Checklist')
    asset_ids = fields.One2many(
        'hr.offboarding.asset', 'offboarding_id', string='Asset Recovery')
    it_access_ids = fields.One2many(
        'hr.offboarding.it.access', 'offboarding_id', string='IT Access Revocation')
    dept_clearance_ids = fields.One2many(
        'hr.offboarding.dept.clearance', 'offboarding_id', string='Departmental Clearance')
    exit_interview_id = fields.One2many(
        'hr.offboarding.exit.interview', 'offboarding_id', string='Exit Interview')
    settlement_ids = fields.One2many(
        'hr.offboarding.settlement', 'offboarding_id', string='Settlement Items')
    exception_ids = fields.One2many(
        'hr.offboarding.exception', 'offboarding_id', string='Outstanding Exceptions')
    exit_document_ids = fields.One2many(
        'hr.offboarding.exit.document', 'offboarding_id', string='Exit Documents')

    # ── Computed progress fields ──────────────────────────────────────────────
    all_depts_cleared = fields.Boolean(
        string='All Dept Clearances Done',
        compute='_compute_clearance_progress', store=True)
    all_assets_returned = fields.Boolean(
        string='All Assets Returned',
        compute='_compute_asset_progress', store=True)
    it_clearance_complete = fields.Boolean(
        string='IT Clearance Complete',
        compute='_compute_it_progress', store=True)

    @api.depends('dept_clearance_ids', 'dept_clearance_ids.clearance_status')
    def _compute_clearance_progress(self):
        for rec in self:
            mandatory = rec.dept_clearance_ids.filtered(
                lambda d: d.clearance_status not in ('cleared', 'not_applicable'))
            rec.all_depts_cleared = not bool(mandatory)

    @api.depends('asset_ids', 'asset_ids.condition')
    def _compute_asset_progress(self):
        for rec in self:
            outstanding = rec.asset_ids.filtered(
                lambda a: a.return_status not in ('returned', 'not_applicable'))
            rec.all_assets_returned = not bool(outstanding)

    @api.depends('it_access_ids', 'it_access_ids.revocation_status')
    def _compute_it_progress(self):
        for rec in self:
            pending = rec.it_access_ids.filtered(
                lambda i: i.revocation_status not in ('revoked', 'not_applicable'))
            rec.it_clearance_complete = not bool(pending)

    # ── Constraints ───────────────────────────────────────────────────────────
    @api.constrains('last_working_day', 'effective_exit_date')
    def _check_exit_dates(self):
        for rec in self:
            if rec.last_working_day and rec.effective_exit_date:
                if rec.effective_exit_date < rec.last_working_day:
                    raise ValidationError(
                        'Effective Exit Date cannot be before Last Working Day.')

    # ── State Transitions ─────────────────────────────────────────────────────
    def _expand_states(self, states, domain, order):
        return [key for key, _ in OFFBOARDING_STATES]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code(
                    'hr.offboarding.record') or 'New'
        return super().create(vals_list)

    def _require_state(self, expected, action_name):
        for rec in self:
            if rec.state != expected:
                raise ValidationError(
                    f'Cannot perform "{action_name}" from state "{dict(OFFBOARDING_STATES).get(rec.state)}".')

    def action_initiate(self):
        self._require_state('draft', 'Initiate Exit')
        for rec in self:
            if not rec.exit_type:
                raise ValidationError('Exit Type is required before initiating.')
            if not rec.last_working_day:
                raise ValidationError('Last Working Day must be specified.')
            if not rec.effective_exit_date:
                raise ValidationError('Effective Exit Date must be specified.')
            rec.state = 'initiated'
            rec.message_post(body='Exit initiated. HR review stage commenced.')

    def action_to_hr_review(self):
        self._require_state('initiated', 'Move to HR Review')
        self.state = 'hr_review'
        self.message_post(body='HR review of notice period, leave and obligations started.')

    def action_to_handover(self):
        self._require_state('hr_review', 'Move to Handover')
        for rec in self:
            if not rec.hr_notice_confirmed:
                raise ValidationError('HR must confirm notice period details before proceeding.')
        self.state = 'handover'
        self.message_post(body='Handover & knowledge transfer stage commenced.')

    def action_to_asset_recovery(self):
        self._require_state('handover', 'Move to Asset Recovery')
        self.state = 'asset_recovery'
        self.message_post(body='Asset recovery stage commenced.')

    def action_to_it_clearance(self):
        """
        IT clearance does NOT wait for asset recovery completion (doc requirement).
        IT can be triggered independently from asset_recovery stage.
        """
        for rec in self:
            if rec.state not in ('asset_recovery', 'handover'):
                raise ValidationError(
                    'IT clearance can be triggered from Handover or Asset Recovery stage.')
        self.state = 'it_clearance'
        self.message_post(
            body='IT & Physical Access Revocation stage commenced. '
                 'Note: IT clearance proceeds independently of financial clearance.')

    def action_to_dept_clearance(self):
        self._require_state('it_clearance', 'Move to Departmental Clearance')
        self.state = 'dept_clearance'
        # Auto-create default department clearance records
        for rec in self:
            rec._create_default_dept_clearances()
        self.message_post(body='Multi-department clearance stage commenced.')

    def _create_default_dept_clearances(self):
        """Pre-populate standard department clearance lines."""
        default_depts = [
            'Human Resources',
            'Finance / Accounts',
            'IT',
            'Administration',
            'Asset Management / Stores',
            "Employee's Department",
            'Security',
            'Procurement',
        ]
        existing = self.dept_clearance_ids.mapped('department_name')
        for dept in default_depts:
            if dept not in existing:
                self.env['hr.offboarding.dept.clearance'].create({
                    'offboarding_id': self.id,
                    'department_name': dept,
                    'clearance_status': 'pending',
                })

    def action_to_exit_interview(self):
        self._require_state('dept_clearance', 'Move to Exit Interview')
        self.state = 'exit_interview'
        self.message_post(body='Exit interview & confidentiality reaffirmation stage.')

    def action_to_finance_settlement(self):
        self._require_state('exit_interview', 'Move to Finance Settlement')
        self.state = 'finance_settlement'
        self.message_post(body='Finance & final settlement stage commenced.')

    def action_to_exception_mgmt(self):
        self._require_state('finance_settlement', 'Move to Exception Management')
        self.state = 'exception_mgmt'
        self.message_post(body='Exception management stage — resolving outstanding items.')

    def action_to_documentation(self):
        self._require_state('exception_mgmt', 'Move to Documentation')
        for rec in self:
            unresolved = rec.exception_ids.filtered(
                lambda e: e.resolution_status not in ('resolved', 'waived'))
            if unresolved:
                raise ValidationError(
                    f'{len(unresolved)} exception(s) are unresolved. '
                    'All exceptions must be resolved or formally waived before proceeding.')
        self.state = 'documentation'
        self.message_post(body='Documentation & final approval stage.')

    def action_complete(self):
        self._require_state('documentation', 'Complete Offboarding')
        for rec in self:
            if not rec.all_depts_cleared:
                raise ValidationError(
                    'All departmental clearances must be completed or marked Not Applicable.')
            if not rec.it_clearance_complete:
                raise ValidationError(
                    'IT access revocation must be fully completed before final closure.')
        self.state = 'completed'
        # Archive / deactivate the employee record
        for rec in self:
            rec.employee_id.active = False
            rec.message_post(
                body='Offboarding completed. Employee record archived. '
                     'All exit documents should be retained per company policy.')

    def action_cancel(self):
        for rec in self:
            if rec.state == 'completed':
                raise ValidationError('A completed offboarding record cannot be cancelled.')
            rec.state = 'cancelled'
            rec.message_post(body='Offboarding cancelled.')
