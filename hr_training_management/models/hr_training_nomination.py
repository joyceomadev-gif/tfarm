from odoo import models, fields, api
from odoo.exceptions import ValidationError


TRAINING_CATEGORIES = [
    ('technical', 'Technical Training'),
    ('professional_cert', 'Professional Certification'),
    ('management', 'Management Training'),
    ('leadership', 'Leadership Development'),
    ('soft_skills', 'Soft Skills Development'),
    ('health_safety', 'Health and Safety Training'),
    ('regulatory', 'Regulatory / Compliance Training'),
    ('other', 'Other (Specify)'),
]

DELIVERY_METHODS = [
    ('physical', 'Physical / In-Person'),
    ('online', 'Online'),
    ('hybrid', 'Hybrid'),
]

NOMINATION_STATES = [
    ('draft', 'Draft'),
    ('submitted', 'Submitted'),
    ('supervisor_review', 'Supervisor Review'),
    ('hr_review', 'HR Review'),
    ('approved', 'Approved'),
    ('rejected', 'Rejected'),
    ('deferred', 'Deferred'),
    ('training_attended', 'Training Attended'),
    ('evidence_submitted', 'Evidence Submitted'),
    ('supervisor_validated', 'Supervisor Validated'),
    ('hr_closed', 'HR Closed'),
]


class HrTrainingNomination(models.Model):
    """
    Core training nomination record. Covers Sections A through D of the spec.
    Three independent sub-statuses track approval, completion, and validation.
    """
    _name = 'hr.training.nomination'
    _description = 'Employee Training Nomination'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_of_recommendation DESC'
    _rec_name = 'reference'

    reference = fields.Char(
        string='Reference', readonly=True, copy=False,
        default=lambda self: 'New')
    state = fields.Selection(
        NOMINATION_STATES, string='Stage',
        default='draft', tracking=True)

    # ── Three independent sub-statuses (spec requirement) ────────────────────
    approval_status = fields.Selection([
        ('pending', 'Pending Approval'),
        ('approved', 'Training Approved'),
        ('rejected', 'Rejected'),
        ('deferred', 'Deferred'),
    ], string='Approval Status', default='pending', tracking=True,
        help='Has management authorised this training?')

    completion_status = fields.Selection([
        ('not_attended', 'Not Attended'),
        ('partially_attended', 'Partially Attended'),
        ('attended', 'Training Completed'),
    ], string='Completion Status', default='not_attended', tracking=True,
        help='Has the employee submitted evidence of attendance and completion?')

    validation_status = fields.Selection([
        ('pending', 'Pending Validation'),
        ('validated', 'Training Validated'),
        ('not_validated', 'Not Validated'),
    ], string='Validation Status', default='pending', tracking=True,
        help='Has the supervisor confirmed the training achieved its objectives?')

    # ── Section A: Employee Information (auto-retrieved) ─────────────────────
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True,
        tracking=True, ondelete='restrict')
    department_id = fields.Many2one(
        related='employee_id.department_id', store=True, readonly=True)
    job_id = fields.Many2one(
        related='employee_id.job_id', store=True, readonly=True,
        string='Designation')
    employment_grade = fields.Char(
        related='employee_id.job_title', store=True, readonly=True,
        string='Employment Grade')
    supervisor_id = fields.Many2one(
        related='employee_id.parent_id', store=True, readonly=True,
        string='Reporting Supervisor')

    # Link to performance cycle
    cycle_id = fields.Many2one(
        'hr.performance.cycle', string='Performance Evaluation Period',
        tracking=True, ondelete='set null',
        help='The appraisal cycle in which this training need was identified.')
    date_of_recommendation = fields.Date(
        string='Date of Training Recommendation',
        default=fields.Date.today, tracking=True)

    # Optional: link to the evaluation that identified the gap
    source_technical_eval_id = fields.Many2one(
        'hr.technical.evaluation',
        string='Source: Technical Evaluation',
        ondelete='set null',
        help='The technical evaluation that identified this skills gap.')

    # ── Section B: Training Nomination / Request ──────────────────────────────
    initiated_by = fields.Selection([
        ('supervisor', 'Supervisor / Department Head'),
        ('employee', 'Employee (Self-Request)'),
    ], string='Initiated By', required=True, default='supervisor', tracking=True)

    training_title = fields.Char(
        string='Training Title / Programme', required=True, tracking=True)
    training_category = fields.Selection(
        TRAINING_CATEGORIES, string='Training Category',
        required=True, tracking=True)
    training_category_other = fields.Char(string='Specify Other Category')

    skills_gap = fields.Text(
        string='Reason for Training / Identified Skills Gap', required=True)
    training_objectives = fields.Text(string='Training Objectives')
    benefits_to_employee = fields.Text(string='Expected Benefits to Employee')
    benefits_to_org = fields.Text(string='Expected Benefits to Organisation')

    proposed_provider = fields.Char(string='Proposed Training Institution / Provider')
    training_location = fields.Char(string='Training Location')
    delivery_method = fields.Selection(
        DELIVERY_METHODS, string='Training Delivery Method', tracking=True)
    proposed_start_date = fields.Date(string='Proposed Training Start Date')
    proposed_end_date = fields.Date(string='Proposed Training End Date')
    training_duration = fields.Char(string='Training Duration')
    proposed_schedule = fields.Text(string='Proposed Training Schedule')

    estimated_cost = fields.Float(string='Estimated Training Cost', tracking=True)
    other_costs = fields.Float(
        string='Other Associated Costs (Accommodation, Transport, Materials)')
    total_budget = fields.Float(
        string='Total Estimated Budget', compute='_compute_total_budget', store=True)
    justification = fields.Text(string='Training Recommendation / Justification')
    brochure_attachment = fields.Many2many(
        'ir.attachment',
        'hr_training_nom_brochure_rel',
        'nomination_id', 'attachment_id',
        string='Supporting Documents / Training Brochure')

    # ── Section C: Supervisor Review ─────────────────────────────────────────
    sv_training_required = fields.Boolean(string='Training Required?')
    sv_gap_assessment = fields.Text(string="Supervisor's Assessment of Skills Gap")
    sv_role_relevance = fields.Text(string='Relevance to Current Role')
    sv_future_relevance = fields.Text(string='Relevance to Future Responsibilities')
    sv_recommendation = fields.Text(string="Supervisor's Training Recommendation")
    sv_recommended_provider = fields.Char(string='Recommended Training Provider')
    sv_recommended_period = fields.Char(string='Recommended Training Period')
    sv_recommended_budget = fields.Float(string='Recommended Budget')
    sv_comments = fields.Text(string="Supervisor's Comments")
    sv_reviewer_id = fields.Many2one(
        'res.users', string="Supervisor's Name", tracking=True)
    sv_review_date = fields.Date(string='Date of Recommendation')

    # ── Section D: HR & Management Approval ──────────────────────────────────
    hr_budget_available = fields.Boolean(string='Training Budget Available?')
    hr_dept_budget_confirmed = fields.Boolean(string='Departmental Budget Confirmed?')
    hr_recommendation = fields.Text(string="HR Manager's Recommendation")
    approved_provider = fields.Char(string='Approved Training Provider')
    approved_period = fields.Char(string='Approved Training Period')
    approved_budget = fields.Float(string='Approved Training Budget', tracking=True)
    approval_comments = fields.Text(string='Approval Comments')
    approval_date = fields.Date(string='Approval Date')
    approved_by = fields.Many2one('res.users', string='Approved By', tracking=True)

    # ── One2many links ────────────────────────────────────────────────────────
    attendance_id = fields.One2many(
        'hr.training.attendance', 'nomination_id', string='Attendance & Evidence')
    validation_id = fields.One2many(
        'hr.training.validation', 'nomination_id', string='Supervisor Validation')
    training_record_id = fields.Many2one(
        'hr.training.record', string='HR Training Record', readonly=True)

    # ── Computed ──────────────────────────────────────────────────────────────
    @api.depends('estimated_cost', 'other_costs')
    def _compute_total_budget(self):
        for rec in self:
            rec.total_budget = rec.estimated_cost + rec.other_costs

    @api.constrains('proposed_start_date', 'proposed_end_date')
    def _check_dates(self):
        for rec in self:
            if rec.proposed_start_date and rec.proposed_end_date:
                if rec.proposed_end_date < rec.proposed_start_date:
                    raise ValidationError(
                        'Proposed End Date cannot be before Proposed Start Date.')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code(
                    'hr.training.nomination') or 'New'
        return super().create(vals_list)

    # ── State Transitions ─────────────────────────────────────────────────────
    def action_submit(self):
        """Employee or supervisor submits the nomination."""
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError('Only draft nominations can be submitted.')
            rec.state = 'submitted'
            rec.message_post(body='Training nomination submitted for supervisor review.')
            # Notify supervisor
            if rec.supervisor_id and rec.supervisor_id.user_id:
                rec.supervisor_id.message_notify(
                    subject=f'Training Nomination: {rec.training_title}',
                    body=f'A training nomination for {rec.employee_id.name} requires your review.',
                    partner_ids=rec.supervisor_id.user_id.partner_id.ids)

    def action_to_supervisor_review(self):
        for rec in self:
            if rec.state != 'submitted':
                raise ValidationError('Nomination must be submitted first.')
            rec.state = 'supervisor_review'

    def action_supervisor_recommend(self):
        for rec in self:
            if rec.state != 'supervisor_review':
                raise ValidationError('Must be in Supervisor Review stage.')
            if not rec.sv_reviewer_id:
                raise ValidationError('Supervisor must be identified before recommending.')
            rec.state = 'hr_review'
            rec.sv_review_date = fields.Date.today()
            rec.message_post(body='Supervisor recommended training. Sent to HR for approval.')

    def action_approve(self):
        for rec in self:
            if rec.state != 'hr_review':
                raise ValidationError('Nomination must be in HR Review stage.')
            if not rec.approved_budget:
                raise ValidationError('Approved budget must be set before approving.')
            rec.state = 'approved'
            rec.approval_status = 'approved'
            rec.approved_by = self.env.user
            rec.approval_date = fields.Date.today()
            rec.message_post(body=f'Training APPROVED. Budget: {rec.approved_budget:,.2f}. Provider: {rec.approved_provider or "TBC"}.')
            # Notify employee
            if rec.employee_id.user_id:
                rec.employee_id.message_notify(
                    subject=f'Training Approved: {rec.training_title}',
                    body=f'Your training nomination "{rec.training_title}" has been approved.',
                    partner_ids=rec.employee_id.user_id.partner_id.ids)

    def action_reject(self):
        for rec in self:
            if rec.state not in ('hr_review', 'supervisor_review'):
                raise ValidationError('Can only reject from HR Review or Supervisor Review.')
            rec.state = 'rejected'
            rec.approval_status = 'rejected'
            rec.message_post(body='Training nomination REJECTED.')

    def action_defer(self):
        for rec in self:
            if rec.state not in ('hr_review', 'supervisor_review'):
                raise ValidationError('Can only defer from HR Review or Supervisor Review.')
            rec.state = 'deferred'
            rec.approval_status = 'deferred'
            rec.message_post(body='Training nomination DEFERRED. Can be resubmitted.')

    def action_resubmit_deferred(self):
        """Reopen a deferred nomination."""
        for rec in self:
            if rec.state != 'deferred':
                raise ValidationError('Only deferred nominations can be resubmitted.')
            rec.state = 'submitted'
            rec.approval_status = 'pending'
            rec.message_post(body='Deferred nomination resubmitted.')

    def action_mark_attended(self):
        """Move to training_attended — triggered after employee submits evidence."""
        for rec in self:
            if rec.state != 'approved':
                raise ValidationError('Training must be approved before marking attendance.')
            if not rec.attendance_id:
                raise ValidationError(
                    'Please complete the Attendance & Evidence section first.')
            att = rec.attendance_id[0]
            rec.state = 'training_attended'
            rec.completion_status = att.attended or 'attended'
            rec.message_post(body='Training attendance recorded. Awaiting evidence submission.')

    def action_evidence_submitted(self):
        for rec in self:
            if rec.state != 'training_attended':
                raise ValidationError('Must be in Training Attended stage.')
            att = rec.attendance_id[0] if rec.attendance_id else False
            if not att:
                raise ValidationError('No attendance record found.')
            if not (att.certificate_attachment or att.attendance_evidence or att.training_report):
                raise ValidationError(
                    'At least one supporting document (certificate, attendance evidence, or training report) must be attached.')
            rec.state = 'evidence_submitted'
            rec.completion_status = 'attended'
            rec.message_post(body='Training evidence submitted. Awaiting supervisor validation.')
            # Notify supervisor to validate
            if rec.supervisor_id and rec.supervisor_id.user_id:
                rec.supervisor_id.message_notify(
                    subject=f'Training Validation Required: {rec.training_title}',
                    body=f'{rec.employee_id.name} has submitted training evidence. Please validate.',
                    partner_ids=rec.supervisor_id.user_id.partner_id.ids)

    def action_supervisor_validate(self):
        for rec in self:
            if rec.state != 'evidence_submitted':
                raise ValidationError('Evidence must be submitted before validation.')
            if not rec.validation_id:
                raise ValidationError('Please complete the Supervisor Validation section.')
            rec.state = 'supervisor_validated'
            rec.validation_status = 'validated'
            rec.message_post(body='Supervisor validation complete.')

    def action_hr_close(self):
        """HR verifies and creates the final training record."""
        for rec in self:
            if rec.state != 'supervisor_validated':
                raise ValidationError('Must be supervisor-validated before HR closes.')
            rec.state = 'hr_closed'
            # Create or update the training record
            rec._create_training_record()
            rec.message_post(body='HR closed. Final training record created.')

    def _create_training_record(self):
        """Generate the final hr.training.record for this nomination."""
        att = self.attendance_id[0] if self.attendance_id else False
        val = self.validation_id[0] if self.validation_id else False
        record = self.env['hr.training.record'].create({
            'nomination_id': self.id,
            'employee_id': self.employee_id.id,
            'cycle_id': self.cycle_id.id if self.cycle_id else False,
            'training_programme': self.training_title,
            'training_provider': self.approved_provider or self.proposed_provider,
            'approved_budget': self.approved_budget,
            'actual_cost': att.actual_cost if att else 0.0,
            'completion_status': self.completion_status,
            'certificate_received': att.certificate_obtained if att else False,
            'validation_status': self.validation_status,
            'hr_verified_by': self.env.user.id,
            'hr_verification_date': fields.Date.today(),
            'final_status': 'closed',
        })
        self.training_record_id = record

    def action_view_training_record(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Training Record',
            'res_model': 'hr.training.record',
            'res_id': self.training_record_id.id,
            'view_mode': 'form',
        }
