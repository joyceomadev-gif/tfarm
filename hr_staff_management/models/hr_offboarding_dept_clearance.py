from odoo import models, fields, api
from odoo.exceptions import ValidationError, AccessError


CLEARANCE_STATUS = [
    ('pending', 'Pending'),
    ('in_progress', 'In Progress'),
    ('cleared', 'Cleared'),
    ('exception', 'Exception / Outstanding'),
    ('not_applicable', 'Not Applicable'),
]


class HrOffboardingDeptClearance(models.Model):
    """
    Section F: Departmental Exit Clearance.
    Each department has its own independent mini-workflow.
    Not Applicable is always a valid status.
    """
    _name = 'hr.offboarding.dept.clearance'
    _description = 'Offboarding Departmental Clearance'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'hr.state.guard.mixin']
    # Officer clearance and head approval are recorded by their own actions, so
    # one person cannot both clear the line and approve it as head.
    _guarded_fields = (
        'clearance_status', 'date_cleared', 'dept_head_approved',
        'dept_head_approval_date',
    )
    _order = 'sequence'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    employee_id = fields.Many2one(
        related='offboarding_id.employee_id', string='Employee', store=True)
    sequence = fields.Integer(string='#', default=10)
    department_name = fields.Char(string='Department', required=True)
    responsible_officer_id = fields.Many2one(
        'res.users', string='Responsible Officer', tracking=True)
    responsible_group_id = fields.Many2one(
        'res.groups', string='Responsible Group',
        help='Members of this group may clear the line when no officer is assigned.')
    clearance_areas = fields.Text(string='Areas to Confirm / Clearance Checklist')
    outstanding_items = fields.Text(string='Outstanding Items')
    clearance_status = fields.Selection(
        CLEARANCE_STATUS, string='Clearance Status',
        default='pending', required=True, tracking=True)
    date_assigned = fields.Date(string='Date Assigned', default=fields.Date.today)
    deadline_date = fields.Date(string='Clearance Deadline')
    date_cleared = fields.Date(string='Date Cleared', tracking=True)
    officer_comments = fields.Text(string="Officer's Comments")
    officer_signature = fields.Binary(string='Officer Signature')
    
    dept_head_approved = fields.Boolean(string="Department Head Approval", tracking=True)
    dept_head_id = fields.Many2one('res.users', string="Department Head", tracking=True)
    dept_head_group_id = fields.Many2one(
        'res.groups', string='Department Head Group',
        help='Members of this group may approve as department head.')
    dept_head_approval_date = fields.Date(string="Department Head Approval Date", tracking=True)
    dept_head_signature = fields.Binary(string='Department Head Signature')
    
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_dept_attachment_rel',
        'dept_id', 'attachment_id',
        string='Clearance Form / Supporting Documents')

    is_overdue = fields.Boolean(
        string='Overdue', compute='_compute_overdue', store=True)

    @api.depends('deadline_date', 'clearance_status', 'dept_head_approved')
    def _compute_overdue(self):
        today = fields.Date.today()
        for rec in self:
            if rec.clearance_status in ('cleared', 'not_applicable') and rec.dept_head_approved:
                rec.is_overdue = False
            elif rec.deadline_date and today > rec.deadline_date:
                rec.is_overdue = True
            else:
                rec.is_overdue = False

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.department_name} ({rec.offboarding_id.reference or ''})"

    def _is_responsible_officer(self):
        self.ensure_one()
        user = self.env.user
        if self.responsible_officer_id and self.responsible_officer_id == user:
            return True
        if self.responsible_group_id and user in self.responsible_group_id.user_ids:
            return True
        if not self.responsible_officer_id and not self.responsible_group_id:
            # Nothing configured: fail closed, HR management only.
            return user.has_group('hr.group_hr_manager')
        return False

    def _is_department_head(self):
        self.ensure_one()
        user = self.env.user
        if self.dept_head_id and self.dept_head_id == user:
            return True
        if self.dept_head_group_id and user in self.dept_head_group_id.user_ids:
            return True
        if not self.dept_head_id and not self.dept_head_group_id:
            return user.has_group('hr.group_hr_manager')
        return False

    def write(self, vals):
        # Segregation of duties is enforced at model level, not only in the view.
        if vals.get('dept_head_approved'):
            for rec in self:
                if not rec._is_department_head():
                    raise AccessError(
                        'Only the designated Department Head may approve this clearance.')
        officer_fields = {'clearance_status', 'date_cleared', 'responsible_officer_id'}
        if officer_fields & set(vals):
            for rec in self:
                if not rec._is_responsible_officer() and not self.env.user.has_group('hr.group_hr_manager'):
                    raise AccessError(
                        'Only the assigned clearance officer or its configured group may clear this line.')
        return super().write(vals)

    def action_clear(self):
        """Officer clearance action. Never auto-approves as department head."""
        for rec in self:
            if not rec._is_responsible_officer():
                raise AccessError(
                    f'Only the assigned officer or the configured group may clear the '
                    f'{rec.department_name} line.')
            rec._approval_write({
                'clearance_status': 'cleared',
                'date_cleared': fields.Date.today(),
            })
            rec.message_post(body=f"Departmental clearance completed by {self.env.user.name}.")

    def action_approve_head(self):
        """Department head approval. Distinct action by the head."""
        for rec in self:
            if rec.clearance_status not in ('cleared', 'not_applicable'):
                raise ValidationError("Department line must be cleared or marked Not Applicable before department head approval.")
            if not rec._is_department_head():
                raise AccessError(
                    'Only the designated Department Head may approve this clearance.')
            vals = {
                'dept_head_approved': True,
                'dept_head_approval_date': fields.Date.today(),
            }
            if not rec.dept_head_id:
                vals['dept_head_id'] = self.env.user.id
            rec._approval_write(vals)
            rec.message_post(body=f"Departmental clearance approved by department head {self.env.user.name}.")

    def action_mark_exception(self):
        for rec in self:
            rec._approval_write({
                'clearance_status': 'exception',
                'dept_head_approved': False,
            })

    def action_not_applicable(self):
        for rec in self:
            if not rec._is_responsible_officer():
                raise AccessError(
                    'Only the assigned clearance officer or its configured group may mark this line.')
            rec._approval_write({
                'clearance_status': 'not_applicable',
                'date_cleared': fields.Date.today(),
            })

    @api.model
    def cron_escalate_overdue_clearances(self):
        """
        Escalates overdue department clearances.
        If overdue: reminder message and escalation mail.activity for department head / HR Manager.
        """
        today = fields.Date.today()
        overdue_lines = self.search([
            ('clearance_status', 'in', ['pending', 'in_progress', 'exception']),
            ('deadline_date', '!=', False),
            ('deadline_date', '<', today),
        ])

        for line in overdue_lines:
            days_overdue = (today - line.deadline_date).days
            line.message_post(
                body=f"CLEARANCE OVERDUE: Department {line.department_name} clearance for {line.employee_id.name or 'Employee'} is {days_overdue} days overdue.",
                subject=f"Overdue Clearance Escalation: {line.department_name}"
            )
            if line.offboarding_id:
                line.offboarding_id.message_post(
                    body=f"Department Clearance Escalation: {line.department_name} is {days_overdue} days overdue.",
                    subject="Department Clearance Overdue Escalation"
                )

            # Determine who to escalate to: Head first, or HR Manager if severely overdue (>= 7 days)
            escalation_user = line.dept_head_id
            if days_overdue >= 7 or not escalation_user:
                hr_mgr = self.env.ref('hr.group_hr_manager').user_ids[:1]
                if hr_mgr:
                    escalation_user = hr_mgr[0]
            if not escalation_user:
                escalation_user = line.responsible_officer_id or self.env.user

            # Create activity on offboarding record
            if line.offboarding_id and escalation_user:
                existing = line.offboarding_id.activity_ids.filtered(
                    lambda a: a.user_id == escalation_user
                    and line.department_name in (a.summary or ''))
                if not existing:
                    line.offboarding_id.activity_schedule(
                        'mail.mail_activity_data_todo',
                        summary=f"Overdue Clearance: {line.department_name}",
                        note=(f"Department Clearance for {line.department_name} is "
                              f"{days_overdue} days overdue. Please expedite."),
                        user_id=escalation_user.id,
                        date_deadline=today,
                    )
