from odoo import models, fields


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
    _inherit = ['mail.thread']
    _order = 'sequence'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    sequence = fields.Integer(string='#', default=10)
    department_name = fields.Char(string='Department', required=True)
    responsible_officer_id = fields.Many2one(
        'res.users', string='Responsible Officer')
    clearance_areas = fields.Text(string='Areas to Confirm / Clearance Checklist')
    outstanding_items = fields.Text(string='Outstanding Items')
    clearance_status = fields.Selection(
        CLEARANCE_STATUS, string='Clearance Status',
        default='pending', required=True, tracking=True)
    date_assigned = fields.Date(string='Date Assigned', default=fields.Date.today)
    date_cleared = fields.Date(string='Date Cleared')
    officer_comments = fields.Text(string="Officer's Comments")
    dept_head_approved = fields.Boolean(string="Department Head Approval")
    dept_head_id = fields.Many2one('res.users', string="Department Head")
    dept_head_approval_date = fields.Date(string="Department Head Approval Date")
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_dept_attachment_rel',
        'dept_id', 'attachment_id',
        string='Clearance Form / Supporting Documents')

    def action_clear(self):
        for rec in self:
            rec.clearance_status = 'cleared'
            rec.date_cleared = fields.Date.today()
            rec.dept_head_approved = True
            rec.dept_head_id = self.env.user
            rec.dept_head_approval_date = fields.Date.today()

    def action_mark_exception(self):
        for rec in self:
            rec.clearance_status = 'exception'

    def action_not_applicable(self):
        for rec in self:
            rec.clearance_status = 'not_applicable'
            rec.date_cleared = fields.Date.today()
