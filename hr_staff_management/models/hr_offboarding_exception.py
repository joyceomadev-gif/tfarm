from odoo import models, fields, api


class HrOffboardingException(models.Model):
    """
    Section J: Outstanding Items and Exception Management.
    An exception is any clearance item that cannot be completed on time.
    RULE: Must be resolved or formally waived before final closure.
    """
    _name = 'hr.offboarding.exception'
    _description = 'Offboarding Outstanding Exception'
    _inherit = ['mail.thread']
    _rec_name = 'reference'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    reference = fields.Char(
        string='Exception Reference', readonly=True,
        default=lambda self: 'New')
    employee_name = fields.Char(
        related='offboarding_id.employee_id.name',
        string='Employee', readonly=True)
    department_raising = fields.Char(
        string='Department Raising Exception', required=True)
    description = fields.Text(
        string='Description of Outstanding Item', required=True)
    reason_for_non_completion = fields.Text(string='Reason for Non-Completion')
    monetary_value = fields.Float(
        string='Monetary Value (if applicable)', tracking=True)
    responsible_officer_id = fields.Many2one(
        'res.users', string='Responsible Officer', tracking=True)
    proposed_resolution = fields.Text(string='Proposed Resolution')
    expected_resolution_date = fields.Date(string='Expected Resolution Date', tracking=True)
    waiver_approved = fields.Boolean(
        string='Waiver / Exception Approved', tracking=True)
    waiver_approved_by = fields.Many2one(
        'res.users', string='Waiver Approved By', tracking=True)
    waiver_approval_date = fields.Date(string='Waiver Approval Date', tracking=True)
    waiver_comments = fields.Text(string='Waiver / Approval Comments')
    supporting_attachment = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_exception_attachment_rel',
        'exception_id', 'attachment_id',
        string='Supporting Documents')
    resolution_status = fields.Selection([
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('waived', 'Waived / Approved Exception'),
    ], string='Resolution Status', default='open', tracking=True)
    date_resolved = fields.Date(string='Date Resolved', tracking=True)
    resolution_notes = fields.Text(string='Final Resolution Notes')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('reference', 'New') == 'New':
                vals['reference'] = self.env['ir.sequence'].next_by_code(
                    'hr.offboarding.exception') or 'New'
        return super().create(vals_list)

    def action_resolve(self):
        for rec in self:
            rec.resolution_status = 'resolved'
            rec.date_resolved = fields.Date.today()
            rec.message_post(body='Exception resolved by %s.' % self.env.user.name)

    def action_grant_waiver(self):
        for rec in self:
            rec.waiver_approved = True
            rec.waiver_approved_by = self.env.user
            rec.waiver_approval_date = fields.Date.today()
            rec.resolution_status = 'waived'
            rec.message_post(
                body='Waiver granted by %s. Exception formally approved.' % self.env.user.name)
