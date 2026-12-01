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
    ('management_approval', 'Management Approval'),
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
    _inherit = ['mail.thread', 'mail.activity.mixin', 'hr.state.guard.mixin']
    # Stage and the three sub-statuses may only change through the actions that
    # check the approval chain and the budget.
    _guarded_fields = ('state', 'approval_status', 'completion_status', 'validation_status')
    _guard_on_create = True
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
    ], string='Approval Status', default='pending', tracking=True, readonly=True,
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

    validation_due_date = fields.Date(
        string='Validation Due Date',
        help='Due date for supervisor validation (default: Dec 31 of evaluation year).'
    )
    is_validation_late = fields.Boolean(
        string='Validation Overdue',
        compute='_compute_is_validation_late',
        store=True,
        help='Flagged if validation is pending past the validation due date.'
    )

    training_source = fields.Selection([
        ('appraisal_gap', 'Appraisal Skills Gap'),
        ('supervisor', 'Supervisor Nomination'),
        ('employee_request', 'Employee Self-Request'),
        ('regulatory', 'Regulatory / Mandatory Requirement'),
        ('department_plan', 'Department Training Plan'),
    ], string='Training Source', default='supervisor', tracking=True)
    is_auto_generated = fields.Boolean(
        string='Auto-Generated from Appraisal', default=False, readonly=True)

    # ── Section A: Employee Information (auto-retrieved) ─────────────────────
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True,
        tracking=True, ondelete='restrict')
    employee_id_number = fields.Char(
        related='employee_id.employee_id_number', store=True, readonly=True,
        string='Staff / Employee ID')
    department_id = fields.Many2one(
        related='employee_id.department_id', store=True, readonly=True)
    job_id = fields.Many2one(
        related='employee_id.job_id', store=True, readonly=True,
        string='Designation')
    grade_id = fields.Many2one(
        related='employee_id.grade_id', store=True, readonly=True,
        string='Employment Grade')
    supervisor_id = fields.Many2one(
        related='employee_id.parent_id', store=True, readonly=True,
        string='Reporting Supervisor')
    supervisor_delegate_id = fields.Many2one(
        'res.users', string='Configured Supervisor Delegate',
        help='User allowed to review and validate on behalf of the reporting supervisor.')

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
    sv_signature = fields.Binary(string='Supervisor Signature')

    # ── Section D: HR & Management Approval ──────────────────────────────────
    hr_budget_available = fields.Boolean(string='Training Budget Available?', readonly=True)
    hr_dept_budget_confirmed = fields.Boolean(string='Departmental Budget Confirmed?', readonly=True)
    hr_recommendation = fields.Text(string="HR Manager's Recommendation")
    hr_recommended_by = fields.Many2one('res.users', string='HR Recommended By', tracking=True)
    hr_recommendation_date = fields.Date(string='HR Recommendation Date')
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

    def _default_validation_due_date(self, cycle, recommendation_date):
        """TRN-07: validation is due at the end of the evaluation year."""
        cycle_date = cycle and (cycle.final_evaluation_date or cycle.start_date)
        if cycle_date:
            year = cycle_date.year
        elif recommendation_date:
            year = recommendation_date.year
        else:
            year = fields.Date.today().year
        return fields.Date.to_date('%s-12-31' % year)

    @api.depends('validation_status', 'validation_due_date')
    def _compute_is_validation_late(self):
        today = fields.Date.today()
        for rec in self:
            if rec.validation_status != 'validated' and rec.validation_due_date and today > rec.validation_due_date:
                rec.is_validation_late = True
            else:
                rec.is_validation_late = False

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
            if not vals.get('validation_due_date'):
                cycle = self.env['hr.performance.cycle'].browse(
                    vals['cycle_id']) if vals.get('cycle_id') else self.env['hr.performance.cycle']
                recommendation = fields.Date.to_date(vals.get('date_of_recommendation'))
                vals['validation_due_date'] = self._default_validation_due_date(
                    cycle, recommendation)
        return super().create(vals_list)

    # ── State Transitions ─────────────────────────────────────────────────────
    def _is_supervisor_reviewer(self):
        """TRN-12: the reviewer is the employee's own supervisor or a delegate."""
        self.ensure_one()
        supervisor = self.employee_id.sudo().parent_id
        if supervisor.user_id and supervisor.user_id == self.env.user:
            return True
        if self.supervisor_delegate_id and self.supervisor_delegate_id == self.env.user:
            return True
        return self.env.user.has_group('hr.group_hr_manager')

    def action_submit(self):
        """Employee or supervisor submits the nomination."""
        for rec in self:
            if rec.state != 'draft':
                raise ValidationError('Only draft nominations can be submitted.')
            rec._approval_write({'state': 'submitted'})
            rec.message_post(body='Training nomination submitted for supervisor review.')
            # Notify supervisor
            supervisor = rec.sudo().supervisor_id
            if supervisor and supervisor.user_id:
                supervisor.message_notify(
                    subject=f'Training Nomination: {rec.training_title}',
                    body=f'A training nomination for {rec.employee_id.name} requires your review.',
                    partner_ids=supervisor.user_id.partner_id.ids)

    def action_to_supervisor_review(self):
        for rec in self:
            if rec.state != 'submitted':
                raise ValidationError('Nomination must be submitted first.')
            rec._approval_write({'state': 'supervisor_review'})

    def action_supervisor_recommend(self):
        for rec in self:
            if rec.state != 'supervisor_review':
                raise ValidationError('Must be in Supervisor Review stage.')
            
            if not rec._is_supervisor_reviewer():
                supervisor_name = rec.employee_id.sudo().parent_id.name or 'not set'
                raise ValidationError(
                    f'Only the employee\'s actual supervisor ({supervisor_name}) '
                    'or the configured delegate can complete the supervisor review.'
                )
            
            rec.sv_reviewer_id = self.env.user
            rec.sv_review_date = fields.Date.today()
            rec._approval_write({'state': 'hr_review'})
            rec.message_post(body=f'Supervisor review completed by {self.env.user.name}. Sent to HR for review.')

    def action_recommend_hr(self):
        """HR Officer reviews and recommends nomination for Management Approval."""
        for rec in self:
            if rec.state != 'hr_review':
                raise ValidationError('Nomination must be in HR Review stage.')
            
            # TRN-11: Check departmental budget
            year = rec.date_of_recommendation.year if rec.date_of_recommendation else fields.Date.today().year
            budget = self.env['hr.training.budget'].search([
                ('department_id', '=', rec.department_id.id),
                ('year', '=', year),
            ], limit=1)
            if budget:
                rec.hr_budget_available = (rec.total_budget <= budget.remaining_amount)
                rec.hr_dept_budget_confirmed = True
            
            rec.hr_recommended_by = self.env.user
            rec.hr_recommendation_date = fields.Date.today()
            rec._approval_write({'state': 'management_approval'})
            rec.message_post(body=f'HR Recommendation recorded by {self.env.user.name}. Sent for Management Approval.')

    def action_approve(self):
        """Management approval for training nomination."""
        for rec in self:
            if rec.state != 'management_approval':
                raise ValidationError(
                    'Nomination must be in Management Approval stage (HR recommendation required first).')
            if not rec.hr_recommended_by:
                raise ValidationError(
                    'HR recommendation must be recorded before management approval.')
            if not rec.approved_budget:
                rec.approved_budget = rec.total_budget or rec.estimated_cost
            if not rec.approved_budget:
                raise ValidationError('Approved budget must be set before approving.')
            
            # TRN-11: Budget check
            year = rec.date_of_recommendation.year if rec.date_of_recommendation else fields.Date.today().year
            budget = self.env['hr.training.budget'].search([
                ('department_id', '=', rec.department_id.id),
                ('year', '=', year),
            ], limit=1)
            
            if budget:
                if rec.approved_budget > budget.remaining_amount:
                    # Over-budget approval blocked unless escalated to HR Manager
                    if not self.env.user.has_group('hr.group_hr_manager'):
                        raise ValidationError(
                            f'Approved budget ({rec.approved_budget:,.2f}) exceeds remaining department budget ({budget.remaining_amount:,.2f}). '
                            'Over-budget approvals are blocked unless escalated to HR Management.'
                        )
                rec.hr_budget_available = (rec.approved_budget <= budget.remaining_amount)
                rec.hr_dept_budget_confirmed = True
            else:
                # If no budget record exists, HR Manager required
                if not self.env.user.has_group('hr.group_hr_manager'):
                    raise ValidationError(
                        f'No authorised training budget found for department "{rec.department_id.name}" in {year}. '
                        'Approval must be escalated to HR Management.'
                    )
                rec.hr_dept_budget_confirmed = True

            rec._approval_write({'state': 'approved'})
            rec._approval_write({'approval_status': 'approved'})
            rec.approved_by = self.env.user
            rec.approval_date = fields.Date.today()
            rec.message_post(body=f'Training APPROVED by {self.env.user.name}. Budget: {rec.approved_budget:,.2f}. Provider: {rec.approved_provider or "TBC"}.')
            if budget:
                budget._compute_budget_usage()
            # Notify employee
            if rec.employee_id.user_id:
                rec.employee_id.message_notify(
                    subject=f'Training Approved: {rec.training_title}',
                    body=f'Your training nomination "{rec.training_title}" has been approved.',
                    partner_ids=rec.employee_id.user_id.partner_id.ids)

    def action_reject(self):
        for rec in self:
            if rec.state not in ('hr_review', 'management_approval', 'supervisor_review'):
                raise ValidationError('Can only reject from HR Review, Management Approval, or Supervisor Review.')
            rec._approval_write({'state': 'rejected'})
            rec._approval_write({'approval_status': 'rejected'})
            rec.message_post(body=f'Training nomination REJECTED by {self.env.user.name}.')

    def action_defer(self):
        for rec in self:
            if rec.state not in ('hr_review', 'management_approval', 'supervisor_review'):
                raise ValidationError('Can only defer from HR Review, Management Approval, or Supervisor Review.')
            rec._approval_write({'state': 'deferred'})
            rec._approval_write({'approval_status': 'deferred'})
            rec.message_post(body=f'Training nomination DEFERRED by {self.env.user.name}. Can be resubmitted.')

    def action_resubmit_deferred(self):
        """Reopen a deferred nomination."""
        for rec in self:
            if rec.state != 'deferred':
                raise ValidationError('Only deferred nominations can be resubmitted.')
            rec._approval_write({'state': 'submitted'})
            rec._approval_write({'approval_status': 'pending'})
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
            rec._approval_write({'state': 'training_attended'})
            rec._approval_write({'completion_status': att.attended or 'attended'})
            rec.message_post(body='Training attendance recorded. Awaiting evidence submission.')

    def action_evidence_submitted(self):
        for rec in self:
            if rec.state != 'training_attended':
                raise ValidationError('Must be in Training Attended stage.')
            att = rec.attendance_id[0] if rec.attendance_id else False
            if not att:
                raise ValidationError('No attendance record found.')
            
            # TRN-06: Full mandatory evidence set required
            if not (att.certificate_attachment and att.attendance_evidence and att.training_report):
                raise ValidationError(
                    'Full mandatory evidence set (Certificate of Attendance, Attendance Evidence, and Training Report) must be attached before submitting evidence.')
            rec._approval_write({'state': 'evidence_submitted'})
            # TRN-06: Do NOT overwrite partial or not-attended with attended!
            rec._approval_write({'completion_status': att.attended})
            rec.message_post(body=f'Training evidence submitted (Attendance: {att.attended}). Awaiting supervisor validation.')
            # Notify supervisor to validate
            supervisor = rec.sudo().supervisor_id
            if supervisor and supervisor.user_id:
                supervisor.message_notify(
                    subject=f'Training Validation Required: {rec.training_title}',
                    body=f'{rec.employee_id.name} has submitted training evidence. Please validate.',
                    partner_ids=supervisor.user_id.partner_id.ids)

    def action_supervisor_validate(self):
        for rec in self:
            if rec.state != 'evidence_submitted':
                raise ValidationError('Evidence must be submitted before validation.')
            
            if not rec._is_supervisor_reviewer():
                supervisor_name = rec.employee_id.sudo().parent_id.name or 'not set'
                raise ValidationError(
                    f'Only the employee\'s actual supervisor ({supervisor_name}) '
                    'or the configured delegate can complete the supervisor validation.'
                )
            
            if not rec.validation_id:
                raise ValidationError('Please complete the Supervisor Validation section.')
            rec._approval_write({'state': 'supervisor_validated'})
            rec._approval_write({'validation_status': 'validated'})
            rec.message_post(body=f'Supervisor validation completed by {self.env.user.name}.')

    def action_hr_close(self):
        """HR verifies and creates the final training record."""
        for rec in self:
            if rec.state != 'supervisor_validated':
                raise ValidationError('Must be supervisor-validated before HR closes.')
            rec._approval_write({'state': 'hr_closed'})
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

    @api.model
    def cron_training_reminders(self):
        """
        TRN-14: Reminders for evidence submission after training ends,
        and for year-end supervisor validation.
        """
        today = fields.Date.today()

        # 1. Evidence submission reminders: approved training ended, evidence not yet submitted
        overdue_evidence = self.search([
            ('state', 'in', ['approved', 'training_attended']),
            ('completion_status', '!=', 'attended'),
            ('proposed_end_date', '!=', False),
            ('proposed_end_date', '<', today),
        ])
        for nom in overdue_evidence:
            nom.message_post(
                body=f"EVIDENCE REMINDER: Training '{nom.training_title}' ended on {nom.proposed_end_date}. Please submit completion evidence.",
                subject="Training Evidence Submission Overdue"
            )
            user = nom.employee_id.user_id or self.env.user
            if user:
                existing = nom.activity_ids.filtered(
                    lambda a: a.user_id == user and 'Evidence Submission' in (a.summary or ''))
                if not existing:
                    nom.activity_schedule(
                        'mail.mail_activity_data_todo',
                        summary=f"Evidence Submission: {nom.training_title}",
                        note=(f"Training '{nom.training_title}' ended on "
                              f"{nom.proposed_end_date}. Please submit certificates and training report."),
                        user_id=user.id,
                        date_deadline=today,
                    )

        # 2. Year-end validation reminders: evidence submitted, validation pending past due date
        overdue_validations = self.search([
            ('state', '=', 'evidence_submitted'),
            ('validation_status', '=', 'pending'),
            '|',
            ('validation_due_date', '<', today),
            ('is_validation_late', '=', True),
        ])
        for nom in overdue_validations:
            nom.message_post(
                body=f"VALIDATION OVERDUE: Supervisor validation for '{nom.training_title}' ({nom.employee_id.name}) is overdue.",
                subject="Supervisor Validation Overdue"
            )
            sv_user = (nom.supervisor_id and nom.supervisor_id.user_id) or (nom.employee_id.parent_id and nom.employee_id.parent_id.user_id)
            if sv_user:
                existing = nom.activity_ids.filtered(
                    lambda a: a.user_id == sv_user and 'Supervisor Validation' in (a.summary or ''))
                if not existing:
                    nom.activity_schedule(
                        'mail.mail_activity_data_todo',
                        summary=f"Supervisor Validation: {nom.training_title}",
                        note=(f"Training validation for {nom.employee_id.name} "
                              f"({nom.training_title}) is overdue. Please complete Section F validation."),
                        user_id=sv_user.id,
                        date_deadline=today,
                    )
