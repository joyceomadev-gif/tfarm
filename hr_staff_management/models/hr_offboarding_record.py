import base64

from dateutil.relativedelta import relativedelta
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
    _inherit = ['mail.thread', 'mail.activity.mixin', 'hr.state.guard.mixin']
    # The stage may only move through the workflow actions, so closure gates
    # (clearances, exceptions, settlement approval) cannot be skipped by a
    # direct write.
    _guarded_fields = ('state',)
    _guard_on_create = True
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
    employee_id_number = fields.Char(
        related='employee_id.employee_id_number', store=True,
        string='Staff / Employee ID', readonly=True)
    employee_record_status = fields.Selection(
        related='employee_id.employee_record_status',
        string='Employee Record Status', readonly=True)
    company_id = fields.Many2one(
        related='employee_id.company_id', store=True,
        string='Company', readonly=True)
    department_id = fields.Many2one(
        related='employee_id.department_id', store=True,
        string='Department', readonly=True)
    job_id = fields.Many2one(
        related='employee_id.job_id', store=True,
        string='Designation', readonly=True)
    grade_id = fields.Many2one(
        related='employee_id.grade_id', store=True,
        string='Grade', readonly=True)
    work_location_duty_station = fields.Char(
        related='employee_id.work_location_duty_station', store=True,
        string='Duty Station', readonly=True)
    work_location_id = fields.Many2one(
        related='employee_id.work_location_id', store=True,
        string='Work Location', readonly=True)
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
    employee_ack_signature = fields.Binary(string='Employee Acknowledgement Signature')
    hr_officer_confirmation_id = fields.Many2one(
        'res.users', string='HR Officer Confirmation')

    # ── Section B: Notice Period & Leave (HR) ────────────────────────────────
    notice_period_applicable = fields.Integer(
        string='Notice Period (Days)', tracking=True)
    notice_commencement_date = fields.Date(string='Notice Commencement Date')
    notice_expiry_date = fields.Date(
        string='Notice Expiry Date',
        compute='_compute_notice_expiry_date',
        store=True,
        readonly=False
    )
    notice_served = fields.Selection([
        ('yes', 'Yes'), ('no', 'No'), ('partially', 'Partially'),
    ], string='Notice Served', tracking=True)
    payment_in_lieu_of_notice = fields.Boolean(
        string='Payment in Lieu of Notice', tracking=True)
    outstanding_leave_days = fields.Float(string='Outstanding Annual Leave Balance (Days)')
    leave_days_to_be_paid = fields.Float(string='Leave Days to be Paid', tracking=True)
    leave_encashment_amount = fields.Float(string='Leave Encashment Amount')
    notice_supporting_document_ids = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_notice_docs_rel',
        'offboarding_id', 'attachment_id',
        string='Notice Supporting Documents')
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

    @api.depends('notice_commencement_date', 'notice_period_applicable', 'exit_notice_date')
    def _compute_notice_expiry_date(self):
        for rec in self:
            start = rec.notice_commencement_date or rec.exit_notice_date
            if start and rec.notice_period_applicable:
                rec.notice_expiry_date = start + relativedelta(days=rec.notice_period_applicable)
            elif not rec.notice_expiry_date:
                rec.notice_expiry_date = False

    # ── Section I: Final Certification & Sign-Offs (OFF-18) ──────────────────
    signoff_handover_signature = fields.Binary(string='Handover Officer Signature')
    signoff_handover_date = fields.Date(string='Handover Sign-Off Date')
    signoff_handover_by = fields.Many2one('res.users', string='Handover Sign-Off By')

    signoff_assets_signature = fields.Binary(string='Asset Officer Signature')
    signoff_assets_date = fields.Date(string='Asset Sign-Off Date')
    signoff_assets_by = fields.Many2one('res.users', string='Asset Sign-Off By')

    signoff_it_signature = fields.Binary(string='IT Officer Signature')
    signoff_it_date = fields.Date(string='IT Sign-Off Date')
    signoff_it_by = fields.Many2one('res.users', string='IT Sign-Off By')

    signoff_dept_officer_signature = fields.Binary(string='Dept Clearance Officer Signature')
    signoff_dept_officer_date = fields.Date(string='Dept Clearance Sign-Off Date')
    signoff_dept_officer_by = fields.Many2one('res.users', string='Dept Clearance Sign-Off By')

    signoff_dept_head_signature = fields.Binary(string='Dept Head Approval Signature')
    signoff_dept_head_date = fields.Date(string='Dept Head Sign-Off Date')
    signoff_dept_head_by = fields.Many2one('res.users', string='Dept Head Sign-Off By')

    signoff_exit_interview_signature = fields.Binary(string='Exit Interviewer Signature')
    signoff_exit_interview_date = fields.Date(string='Exit Interview Sign-Off Date')
    signoff_exit_interview_by = fields.Many2one('res.users', string='Exit Interview Sign-Off By')

    signoff_finance_officer_signature = fields.Binary(string='Finance Officer Signature')
    signoff_finance_officer_date = fields.Date(string='Finance Officer Sign-Off Date')
    signoff_finance_officer_by = fields.Many2one('res.users', string='Finance Officer Sign-Off By')

    signoff_finance_manager_signature = fields.Binary(string='Finance Manager Signature')
    signoff_finance_manager_date = fields.Date(string='Finance Manager Sign-Off Date')
    signoff_finance_manager_by = fields.Many2one('res.users', string='Finance Manager Sign-Off By')

    signoff_hr_manager_signature = fields.Binary(string='HR Manager Approval Signature')
    signoff_hr_manager_date = fields.Date(string='HR Manager Approval Date')
    signoff_hr_manager_by = fields.Many2one('res.users', string='HR Manager Approval By')

    exit_clearance_status = fields.Selection([
        ('pending', 'Pending Clearance'),
        ('cleared', 'Cleared'),
        ('cleared_with_exceptions', 'Cleared with Exceptions'),
        ('cancelled', 'Cancelled'),
    ], string='Exit Clearance Status', default='pending', tracking=True)

    outstanding_exceptions_count = fields.Integer(
        string='Outstanding Exceptions',
        compute='_compute_outstanding_exceptions_count',
        store=True
    )
    final_approval_date = fields.Date(string='Final Approval Date', tracking=True)
    completed_by_id = fields.Many2one('res.users', string='Completed By', tracking=True)
    final_approval_by_id = fields.Many2one('res.users', string='Final Approval By', tracking=True)
    system_closure_date = fields.Date(string='System Closure Date', tracking=True)

    @api.depends('exception_ids', 'exception_ids.resolution_status')
    def _compute_outstanding_exceptions_count(self):
        for rec in self:
            rec.outstanding_exceptions_count = len(
                rec.exception_ids.filtered(lambda e: e.resolution_status in ('open', 'in_progress'))
            )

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
    settlement_summary_ids = fields.One2many(
        'hr.offboarding.settlement.summary', 'offboarding_id', string='Settlement Summaries')
    settlement_summary_id = fields.Many2one(
        'hr.offboarding.settlement.summary', string='Settlement Summary',
        compute='_compute_settlement_summary', store=True)
    settlement_target_days = fields.Integer(
        string='Settlement Target (Days)', default=30, tracking=True)
    settlement_due_date = fields.Date(
        string='Settlement Due Date', compute='_compute_settlement_target', store=True)
    is_settlement_overdue = fields.Boolean(
        string='Settlement Overdue', compute='_compute_settlement_overdue')
    exception_ids = fields.One2many(
        'hr.offboarding.exception', 'offboarding_id', string='Exceptions Raised')
    exit_document_ids = fields.One2many(
        'hr.offboarding.exit.document', 'offboarding_id', string='Exit Documents')

    @api.depends('settlement_summary_ids')
    def _compute_settlement_summary(self):
        for rec in self:
            rec.settlement_summary_id = rec.settlement_summary_ids[:1]

    @api.depends('exit_notice_date', 'exit_initiation_date', 'settlement_target_days')
    def _compute_settlement_target(self):
        # DECISION 1: the 30-day clock is anchored on the exit notice date.
        for rec in self:
            anchor = rec.exit_notice_date or rec.exit_initiation_date
            days = rec.settlement_target_days or 30
            rec.settlement_due_date = anchor + relativedelta(days=days) if anchor else False

    def _compute_settlement_overdue(self):
        today = fields.Date.today()
        for rec in self:
            rec.is_settlement_overdue = bool(
                rec.settlement_due_date
                and rec.state not in ('completed', 'cancelled')
                and today > rec.settlement_due_date
            )

    def _ensure_settlement_summary(self):
        for rec in self:
            if not rec.settlement_summary_ids:
                self.env['hr.offboarding.settlement.summary'].create({
                    'offboarding_id': rec.id,
                })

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

    @api.depends('dept_clearance_ids', 'dept_clearance_ids.clearance_status', 'dept_clearance_ids.dept_head_approved')
    def _compute_clearance_progress(self):
        for rec in self:
            if not rec.dept_clearance_ids:
                rec.all_depts_cleared = False
                continue
            mandatory = rec.dept_clearance_ids.filtered(
                lambda d: not (
                    (d.clearance_status == 'cleared' and d.dept_head_approved) or
                    (d.clearance_status == 'not_applicable')
                )
            )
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
            rec._approval_write({'state': 'initiated'})
            rec.employee_id.employee_record_status = 'exiting'
            # Seed checklists from configurable catalogues (OFF-05, 06, 07, 08, 17)
            rec._seed_handover_from_config()
            rec._seed_assets_from_config()
            rec._seed_it_access_from_config()
            rec._create_default_dept_clearances()
            rec._seed_default_exit_documents()
            rec.message_post(body='Exit initiated. HR review stage commenced and catalogue checklists seeded.')

    def _seed_handover_from_config(self):
        for rec in self:
            existing = rec.handover_ids.mapped('item_description')
            configs = self.env['hr.offboarding.handover.item.config'].search([])
            vals_list = []
            if configs:
                for cfg in configs:
                    if cfg.name not in existing:
                        vals_list.append({
                            'offboarding_id': rec.id,
                            'item_description': cfg.name,
                            'item_type': cfg.item_type,
                            'sequence': cfg.sequence,
                            'status': 'pending',
                        })
            else:
                default_items = [
                    ('Outstanding Duties & Responsibilities', 'duties'),
                    ('Ongoing Projects', 'projects'),
                    ('Pending Tasks', 'tasks'),
                    ('Customer / Supplier Relationships', 'relationships'),
                    ('Files and Official Documents', 'files'),
                    ('Passwords / Credentials', 'credentials'),
                    ('Knowledge Transfer', 'knowledge'),
                    ('Keys and Office Documents', 'keys'),
                    ('Handover Report / Briefing Note', 'handover_report'),
                    ('Other Assigned Responsibilities', 'other'),
                ]
                for seq, (desc, itype) in enumerate(default_items, start=1):
                    if desc not in existing:
                        vals_list.append({
                            'offboarding_id': rec.id,
                            'item_description': desc,
                            'item_type': itype,
                            'sequence': seq * 10,
                            'status': 'pending',
                        })
            if vals_list:
                self.env['hr.offboarding.handover'].create(vals_list)

    def _seed_assets_from_config(self):
        for rec in self:
            existing = rec.asset_ids.mapped('asset_description')
            configs = self.env['hr.offboarding.asset.type.config'].search([])
            vals_list = []
            if configs:
                for cfg in configs:
                    if cfg.name not in existing:
                        vals_list.append({
                            'offboarding_id': rec.id,
                            'asset_description': cfg.name,
                            'sequence': cfg.sequence,
                            'return_status': 'pending',
                        })
            else:
                default_assets = [
                    'Company Laptop / Desktop', 'Mobile Phone & SIM Card',
                    'Staff ID Card & Access Card', 'Office Keys',
                    'Company Vehicle & Documents', 'Company Files / Records'
                ]
                for seq, name in enumerate(default_assets, start=1):
                    if name not in existing:
                        vals_list.append({
                            'offboarding_id': rec.id,
                            'asset_description': name,
                            'sequence': seq * 10,
                            'return_status': 'pending',
                        })
            if vals_list:
                self.env['hr.offboarding.asset'].create(vals_list)

    def _seed_it_access_from_config(self):
        for rec in self:
            existing = rec.it_access_ids.mapped('system_name')
            configs = self.env['hr.offboarding.it.system.config'].search([])
            vals_list = []
            if configs:
                for cfg in configs:
                    if cfg.name not in existing:
                        vals_list.append({
                            'offboarding_id': rec.id,
                            'system_name': cfg.name,
                            'access_type': cfg.access_type,
                            'sequence': cfg.sequence,
                            'revocation_status': 'pending',
                        })
            else:
                default_it = [
                    ('Official Email Account', 'email'),
                    ('ERP / Odoo System', 'erp'),
                    ('VPN & Remote Access', 'vpn'),
                    ('Biometric & Door Access', 'biometric'),
                    ('Cloud Storage & Shared Drives', 'cloud'),
                ]
                for seq, (name, atype) in enumerate(default_it, start=1):
                    if name not in existing:
                        vals_list.append({
                            'offboarding_id': rec.id,
                            'system_name': name,
                            'access_type': atype,
                            'sequence': seq * 10,
                            'revocation_status': 'pending',
                        })
            if vals_list:
                self.env['hr.offboarding.it.access'].create(vals_list)

    def _create_default_dept_clearances(self):
        """Pre-populate standard department clearance lines from config or defaults."""
        for rec in self:
            existing = rec.dept_clearance_ids.mapped('department_name')
            configs = self.env['hr.offboarding.dept.config'].search([])
            vals_list = []
            if configs:
                for cfg in configs:
                    if cfg.name not in existing:
                        vals_list.append({
                            'offboarding_id': rec.id,
                            'department_name': cfg.name,
                            'responsible_officer_id': cfg.default_officer_id.id if cfg.default_officer_id else False,
                            'responsible_group_id': cfg.default_officer_group_id.id if cfg.default_officer_group_id else False,
                            'dept_head_id': cfg.default_dept_head_id.id if cfg.default_dept_head_id else False,
                            'dept_head_group_id': cfg.default_dept_head_group_id.id if cfg.default_dept_head_group_id else False,
                            'clearance_areas': cfg.clearance_areas,
                            'clearance_status': 'pending',
                            'sequence': cfg.sequence,
                        })
            else:
                default_depts = [
                    'Human Resources', 'Finance / Accounts', 'IT', 'Administration',
                    'Asset Management / Stores', "Employee's Department", 'Security', 'Procurement'
                ]
                for seq, dept in enumerate(default_depts, start=1):
                    if dept not in existing:
                        vals_list.append({
                            'offboarding_id': rec.id,
                            'department_name': dept,
                            'clearance_status': 'pending',
                            'sequence': seq * 10,
                        })
            if vals_list:
                self.env['hr.offboarding.dept.clearance'].create(vals_list)

    def _seed_default_exit_documents(self):
        """Seed default exit documents (DECISION 4): Certificate of Service, Asset Return Form, Final Settlement Statement."""
        for rec in self:
            existing = rec.exit_document_ids.mapped('document_type')
            docs = [
                ('service_certificate', 'Certificate of Service'),
                ('asset_return_form', 'Asset Return Form'),
                ('final_settlement', 'Final Settlement Statement'),
            ]
            vals_list = []
            for seq, (code, title) in enumerate(docs, start=1):
                if code not in existing:
                    vals_list.append({
                        'offboarding_id': rec.id,
                        'document_type': code,
                        'document_title': title,
                        'is_mandatory': True,
                        'status': 'not_generated',
                        'sequence': seq * 10,
                    })
            if vals_list:
                self.env['hr.offboarding.exit.document'].create(vals_list)

    def action_to_hr_review(self):
        self._require_state('initiated', 'Move to HR Review')
        self._approval_write({'state': 'hr_review'})
        self.message_post(body='HR review of notice period, leave and obligations started.')

    def _schedule_stage_activity(self, user, summary, note):
        if not user:
            return
        self.activity_schedule(
            'mail.mail_activity_data_todo',
            summary=summary,
            note=note,
            user_id=user.id,
            date_deadline=fields.Date.today(),
        )

    def action_to_handover(self):
        self._require_state('hr_review', 'Move to Handover')
        for rec in self:
            if not rec.hr_notice_confirmed:
                raise ValidationError('HR must confirm notice period details before proceeding.')
            manager = rec.reporting_manager_id
            if manager and manager.user_id:
                rec._schedule_stage_activity(
                    manager.user_id,
                    'Complete Offboarding Handover',
                    f'Handover and knowledge transfer required for {rec.employee_id.name}'
                )
        self._approval_write({'state': 'handover'})
        self.message_post(body='Handover & knowledge transfer stage commenced.')

    def action_to_asset_recovery(self):
        self._require_state('handover', 'Move to Asset Recovery')
        for rec in self:
            rec._schedule_stage_activity(
                self.env.user,
                'Process Asset Recovery',
                f'Asset recovery required for {rec.employee_id.name}'
            )
        self._approval_write({'state': 'asset_recovery'})
        self.message_post(body='Asset recovery stage commenced.')

    def action_to_it_clearance(self):
        """
        IT clearance does NOT wait for asset recovery completion (OFF-09).
        Deliberate shortcut: IT access revocation proceeds in parallel from
        Handover or Asset Recovery stage.
        """
        for rec in self:
            if rec.state not in ('asset_recovery', 'handover'):
                raise ValidationError(
                    'IT clearance can be triggered from Handover or Asset Recovery stage.')
            rec._schedule_stage_activity(
                self.env.user,
                'Revoke IT Access',
                f'IT clearance and system access revocation for {rec.employee_id.name}'
            )
        self._approval_write({'state': 'it_clearance'})
        self.message_post(
            body='IT & Physical Access Revocation stage commenced. '
                 'Note: IT clearance proceeds independently of financial clearance.')

    def action_to_dept_clearance(self):
        self._require_state('it_clearance', 'Move to Departmental Clearance')
        self._approval_write({'state': 'dept_clearance'})
        for rec in self:
            rec._create_default_dept_clearances()
            for line in rec.dept_clearance_ids:
                if line.responsible_officer_id:
                    rec._schedule_stage_activity(
                        line.responsible_officer_id,
                        f'Department Clearance: {line.department_name}',
                        f'Please complete {line.department_name} clearance for {rec.employee_id.name}'
                    )
        self.message_post(body='Multi-department clearance stage commenced.')

    def action_to_exit_interview(self):
        self._require_state('dept_clearance', 'Move to Exit Interview')
        self._approval_write({'state': 'exit_interview'})
        self.message_post(body='Exit interview & confidentiality reaffirmation stage.')

    def action_to_finance_settlement(self):
        self._require_state('exit_interview', 'Move to Finance Settlement')
        self._approval_write({'state': 'finance_settlement'})
        for rec in self:
            rec._ensure_settlement_summary()
            rec._schedule_stage_activity(
                self.env.user,
                'Final Settlement Calculation',
                f'Final settlement calculation and verification for {rec.employee_id.name}'
            )
        self.message_post(body='Finance & final settlement stage commenced.')

    def action_to_exception_mgmt(self):
        self._require_state('finance_settlement', 'Move to Exception Management')
        self._approval_write({'state': 'exception_mgmt'})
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
        self._approval_write({'state': 'documentation'})
        self.message_post(body='Documentation & final approval stage.')

    def action_complete(self):
        self._require_state('documentation', 'Complete Offboarding')
        for rec in self:
            if not rec.all_depts_cleared:
                raise ValidationError(
                    'All departmental clearances must be completed and approved by the department head, or marked Not Applicable.')
            if not rec.it_clearance_complete:
                raise ValidationError(
                    'IT access revocation must be fully completed before final closure.')

            # WP1: Check exceptions - any exception must be resolved or waived with waiver_approved_by
            unresolved = rec.exception_ids.filtered(
                lambda e: e.resolution_status not in ('resolved', 'waived') or (e.resolution_status == 'waived' and not e.waiver_approved_by)
            )
            if unresolved:
                raise ValidationError(
                    f'{len(unresolved)} exception(s) remain unresolved or waived without an approver recorded. '
                    'All exceptions must be resolved or formally waived before completing offboarding.')

            # WP3: settlement approval is a closure gate whenever money moves.
            summary = rec.settlement_summary_id
            has_settlement = bool(rec.settlement_ids) or bool(
                summary and (summary.total_gross_entitlements or summary.total_recoveries))
            if has_settlement:
                if not summary or not (summary.settlement_approved_by or summary.finance_manager_id):
                    raise ValidationError(
                        'The final settlement summary must be approved by the Finance Manager before completing offboarding.')

            rec._approval_write({'state': 'completed'})
            rec.completed_by_id = self.env.user
            rec.final_approval_by_id = self.env.user
            rec.final_approval_date = fields.Date.today()
            rec.system_closure_date = fields.Date.today()
            rec.exit_clearance_status = 'cleared_with_exceptions' if rec.exception_ids.filtered(
                lambda e: e.resolution_status == 'waived') else 'cleared'

            # Record final HR Manager signoff
            rec.signoff_hr_manager_signature = b'APPROVED'
            rec.signoff_hr_manager_date = fields.Date.today()
            rec.signoff_hr_manager_by = self.env.user

            # DECISION 7: Set status Exited and archive employee
            rec.employee_id.employee_record_status = 'exited'
            rec.employee_id.active = False
            rec._archive_generated_exit_documents()
            rec.message_post(
                body='Offboarding completed. Employee record archived and status set to Exited. '
                     'All exit documents generated and archived per company policy.')

    def action_cancel(self):
        for rec in self:
            if rec.state == 'completed':
                raise ValidationError('A completed offboarding record cannot be cancelled.')
            rec._approval_write({'state': 'cancelled'})
            rec.message_post(body='Offboarding cancelled.')

    def action_print_certificate_of_service(self):
        self.ensure_one()
        return self.env.ref('hr_staff_management.action_report_certificate_of_service').report_action(self)

    def action_print_asset_return_form(self):
        self.ensure_one()
        return self.env.ref('hr_staff_management.action_report_asset_return_form').report_action(self)

    def action_print_final_settlement(self):
        self.ensure_one()
        return self.env.ref('hr_staff_management.action_report_final_settlement').report_action(self)

    def _archive_generated_exit_documents(self):
        """Render the three exit PDFs and archive them onto exit_document_ids."""
        report_map = [
            ('service_certificate', 'hr_staff_management.action_report_certificate_of_service', 'Certificate_of_Service'),
            ('asset_return_form', 'hr_staff_management.action_report_asset_return_form', 'Asset_Return_Form'),
            ('final_settlement', 'hr_staff_management.action_report_final_settlement', 'Final_Settlement_Statement'),
        ]
        Attachment = self.env['ir.attachment'].sudo()
        for rec in self:
            rec._seed_default_exit_documents()
            for doc_type, xml_id, filename_prefix in report_map:
                doc_line = rec.exit_document_ids.filtered(lambda d: d.document_type == doc_type)[:1]
                if not doc_line:
                    continue
                report = self.env.ref(xml_id, raise_if_not_found=False)
                if not report:
                    continue
                content, mimetype = report._render_qweb_pdf(report.report_name, [rec.id])
                ext = 'pdf' if mimetype == 'pdf' else 'html'
                attachment = Attachment.create({
                    'name': f'{filename_prefix}_{rec.reference}.{ext}',
                    'type': 'binary',
                    'datas': base64.b64encode(content),
                    'res_model': 'hr.offboarding.exit.document',
                    'res_id': doc_line.id,
                    'mimetype': 'application/pdf' if ext == 'pdf' else 'text/html',
                })
                doc_line.sudo().write({
                    'attachment_ids': [(4, attachment.id)],
                    'generated_or_attached': True,
                    'status': 'generated' if doc_line.status == 'not_generated' else doc_line.status,
                    'date_issued': doc_line.date_issued or fields.Date.today(),
                    'issued_by_id': doc_line.issued_by_id.id or self.env.user.id,
                })

    def action_generate_exit_documents(self):
        self._archive_generated_exit_documents()
        for rec in self:
            rec.message_post(body='Exit documents generated and archived to the Exit Documents register.')
