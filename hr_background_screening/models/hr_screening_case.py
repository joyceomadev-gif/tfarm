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
    _inherit = ['mail.thread', 'mail.activity.mixin', 'hr.state.guard.mixin']
    # The case state may only move through the screening actions, which check
    # the consent and role requirements.
    _guarded_fields = ('state',)
    _guard_on_create = True
    _order = 'create_date DESC'
    _rec_name = 'reference'

    reference = fields.Char(
        string='Case Reference', readonly=True, copy=False, default=lambda self: 'New')
    state = fields.Selection(
        CASE_STATUSES, string='Case Status', default='draft', tracking=True)

    # Employee linkage
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, tracking=True, ondelete='restrict')
    # Screening officers are deliberately kept outside the HR groups, so the
    # employee-side values are read with elevated rights.
    department_id = fields.Many2one(
        related='employee_id.department_id', store=True, readonly=True,
        compute_sudo=True)
    job_id = fields.Many2one(
        related='employee_id.job_id', store=True, readonly=True,
        compute_sudo=True)
    employment_type = fields.Selection(
        related='employee_id.employment_type', store=True, readonly=True,
        compute_sudo=True)
    date_of_appointment = fields.Date(
        related='employee_id.date_of_first_appointment', store=True, readonly=True,
        compute_sudo=True)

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
    next_review_date = fields.Date(string='Next Screening Review Date', tracking=True)
    previous_case_id = fields.Many2one(
        'hr.screening.case', string='Previous Screening Case', readonly=True)
    onboarding_context = fields.Boolean(
        string='Initiated for Onboarding', default=True)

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

    @api.model
    def _find_matching_template(self, employee):
        employee = employee.sudo()
        Template = self.env['hr.screening.template']
        if employee.job_id:
            tmpl = Template.search([('job_id', '=', employee.job_id.id)], limit=1)
            if tmpl:
                return tmpl
            job_name = employee.job_id.name.lower() if employee.job_id.name else ''
            if any(k in job_name for k in ('driver', 'fleet', 'logistics', 'transport')):
                tmpl = Template.search([('role_category', '=', 'driver')], limit=1) or \
                       Template.search([('name', 'ilike', 'driver')], limit=1)
                if tmpl:
                    return tmpl
            if any(k in job_name for k in ('food', 'cook', 'kitchen', 'handler', 'catering', 'abattoir')):
                tmpl = Template.search([('role_category', '=', 'food_handler')], limit=1) or \
                       Template.search([('name', 'ilike', 'food')], limit=1)
                if tmpl:
                    return tmpl
        if employee.department_id:
            dept_name = employee.department_id.name.lower() if employee.department_id.name else ''
            if any(k in dept_name for k in ('transport', 'logistics', 'fleet')):
                tmpl = Template.search([('role_category', '=', 'driver')], limit=1)
                if tmpl:
                    return tmpl
            if any(k in dept_name for k in ('catering', 'kitchen', 'food', 'abattoir')):
                tmpl = Template.search([('role_category', '=', 'food_handler')], limit=1)
                if tmpl:
                    return tmpl
            tmpl = Template.search([('department_id', '=', employee.department_id.id)], limit=1)
            if tmpl:
                return tmpl
        if employee.employment_type:
            tmpl = Template.search([('employment_type', '=', employee.employment_type)], limit=1)
            if tmpl:
                return tmpl
        return Template.search([('is_baseline', '=', True)], limit=1)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code('hr.screening.case') or 'New'
            if not vals.get('template_id') and vals.get('employee_id'):
                emp = self.env['hr.employee'].browse(vals['employee_id']).sudo()
                matching = self._find_matching_template(emp)
                if matching:
                    vals['template_id'] = matching.id
        cases = super().create(vals_list)
        for case in cases:
            if case.template_id:
                case.action_load_template_checks()
            elif not case.check_ids:
                job_name = case.sudo().job_id.name or ''
                job_name = job_name.lower()
                if any(k in job_name for k in ('driver', 'fleet', 'logistics', 'transport')):
                    case._load_driver_fallback_checks()
                elif any(k in job_name for k in ('food', 'cook', 'kitchen', 'handler', 'catering', 'abattoir')):
                    case._load_food_fallback_checks()
                else:
                    case.action_load_baseline_checks()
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

    def _load_driver_fallback_checks(self):
        self.ensure_one()
        items = [
            ('identity', 'National Identity Number (NIN) Verification', True),
            ('professional_license', "Valid Driver's Licence Verification (FRSC)", True),
            ('character_security', 'Traffic Violations & Police Character Check', True),
            ('medical_fitness', 'Driver Medical & Visual Acuity Fitness Test', True),
            ('substance_drug', 'Substance and Drug Screening Panel', True),
            ('guarantor_reference', 'Guarantor & Residential Verification', True),
            ('source_register', 'Driver Source Document Register', True),
        ]
        for cat, item, mandatory in items:
            self.env['hr.screening.check'].create({
                'case_id': self.id,
                'category': cat,
                'verification_item': item,
                'is_mandatory': mandatory,
                'status': 'not_submitted',
            })

    def _load_food_fallback_checks(self):
        self.ensure_one()
        items = [
            ('identity', 'National Identity Number (NIN) Verification', True),
            ('medical_fitness', 'Food Handler Medical Fitness (Typhoid & Enteric Screening)', True),
            ('guarantor_reference', 'Guarantor Verification', True),
            ('source_register', 'Food Handler Source Document Register', True),
        ]
        for cat, item, mandatory in items:
            self.env['hr.screening.check'].create({
                'case_id': self.id,
                'category': cat,
                'verification_item': item,
                'is_mandatory': mandatory,
                'status': 'not_submitted',
            })

    def action_load_baseline_checks(self):
        """Baseline checks WITHOUT medical and drug screening."""
        self.ensure_one()
        items = [
            ('identity', 'National Identity Number (NIN) Verification', True),
            ('identity', 'Age / Date of Birth & Address Verification', True),
            ('guarantor_reference', 'Guarantor & Professional Reference Verification', True),
            ('employment_history', 'Previous Employment History Verification', True),
            ('education', 'Educational Qualifications Verification', True),
            ('character_security', 'Police Character Certificate & Criminal Record Check', True),
            ('regulatory_sanctions', 'Sanctions, PEP & Global Watchlist Screening', True),
            ('source_register', 'Consolidated Source Document Received Checklist', True),
        ]
        for cat, item, mandatory in items:
            self.env['hr.screening.check'].create({
                'case_id': self.id,
                'category': cat,
                'verification_item': item,
                'is_mandatory': mandatory,
                'status': 'not_submitted',
            })

    def action_load_default_checks(self):
        return self.action_load_baseline_checks()

    def action_rescreen(self):
        """Creates a new screening case linked to the previous one (BGC-11)."""
        self.ensure_one()
        new_case = self.create({
            'employee_id': self.employee_id.id,
            'template_id': self.template_id.id if self.template_id else False,
            'previous_case_id': self.id,
            'assigned_officer_id': self.assigned_officer_id.id if self.assigned_officer_id else self.env.user.id,
            'onboarding_context': False,
        })
        self.message_post(body=f"Re-screening initiated. New case reference: {new_case.reference}.")
        return {
            'type': 'ir.actions.act_window',
            'name': 'Re-screening Case',
            'res_model': 'hr.screening.case',
            'res_id': new_case.id,
            'view_mode': 'form',
        }

    def action_start_screening(self):
        for rec in self:
            rec._approval_write({'state': 'in_progress'})
            rec.start_date = fields.Date.today()
            rec.message_post(body='Screening commenced.')

    def action_submit_for_review(self):
        for rec in self:
            rec._approval_write({'state': 'review_pending'})
            rec.message_post(body='Screening completed by officer; submitted for review.')

    def action_clear_and_approve(self):
        for rec in self:
            if rec.mandatory_unverified_count > 0:
                raise ValidationError(
                    f'Cannot approve case. {rec.mandatory_unverified_count} mandatory check(s) are not verified or resolved.')
            rec._approval_write({'state': 'cleared'})
            rec.completion_date = fields.Date.today()
            rec.approved_by_id = self.env.user
            rec.approval_date = fields.Date.today()
            rec.message_post(body='Background screening cleared and approved by Managing Director / Authorized HR Appointee.')

    def action_reject(self):
        for rec in self:
            rec._approval_write({'state': 'failed'})
            rec.completion_date = fields.Date.today()
            rec.approved_by_id = self.env.user
            rec.approval_date = fields.Date.today()
            rec.message_post(body='Background screening marked as FAILED.')

    def action_close(self):
        for rec in self:
            rec._approval_write({'state': 'closed'})
            rec.message_post(body='Screening case closed and permanently archived.')

    @api.model
    def cron_screening_rereview_reminders(self):
        """
        BGC-11: Daily cron to remind screening officer when periodic re-screening
        is due for an employee.
        """
        today = fields.Date.today()

        due_cases = self.search([
            ('next_review_date', '!=', False),
            ('next_review_date', '<=', today),
            ('state', 'in', ['cleared', 'closed']),
        ])
        for case in due_cases:
            user = case.assigned_officer_id or self.env.user
            case.message_post(
                body=f"RE-SCREENING DUE: Periodic background screening re-review is due for {case.employee_id.name}.",
                subject="Background Screening Re-Review Due"
            )
            if user:
                existing = case.activity_ids.filtered(
                    lambda a: a.user_id == user and 'Periodic Re-screening' in (a.summary or ''))
                if not existing:
                    case.activity_schedule(
                        'mail.mail_activity_data_todo',
                        summary=f"Periodic Re-screening: {case.employee_id.name}",
                        note=(f"Periodic screening re-review is due for {case.employee_id.name} "
                              f"(Next Review Date: {case.next_review_date}). Please initiate re-screening."),
                        user_id=user.id,
                        date_deadline=today,
                    )
