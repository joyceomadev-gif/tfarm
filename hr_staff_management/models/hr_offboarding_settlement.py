from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrOffboardingSettlement(models.Model):
    """
    Section I: Recoveries and Final Settlement.
    Each line is either an entitlement (+) or a recovery/deduction (-).
    """
    _name = 'hr.offboarding.settlement'
    _description = 'Offboarding Settlement Item'
    _inherit = ['mail.thread']
    _order = 'settlement_type, sequence'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    sequence = fields.Integer(string='#', default=10)
    settlement_type = fields.Selection([
        ('entitlement', 'Entitlement'),
        ('recovery', 'Recovery / Deduction'),
    ], string='Type', required=True, tracking=True)
    monetary_type = fields.Selection([
        ('monetary', 'Monetary'),
        ('non_monetary', 'Non-Monetary'),
    ], string='Monetary Classification', default='monetary', required=True, tracking=True)
    description = fields.Char(string='Description', required=True, tracking=True)
    item_category = fields.Selection([
        # Entitlements
        ('outstanding_salary', 'Outstanding Salary'),
        ('salary_last_day', 'Salary up to Last Working Day'),
        ('leave_encashment', 'Outstanding Leave Encashment'),
        ('gratuity', 'Gratuity'),
        ('pension', 'Pension / Retirement Benefits'),
        ('bonus', 'Approved Bonuses / Allowances'),
        ('payment_lieu_notice', 'Payment in Lieu of Notice'),
        ('other_entitlement', 'Other Approved Entitlement'),
        # Recoveries
        ('staff_loan', 'Outstanding Staff Loan'),
        ('salary_advance', 'Salary Advance'),
        ('unretired_imprests', 'Unretired Imprests'),
        ('unreturned_assets', 'Unreturned Assets'),
        ('damaged_property', 'Damaged / Missing Company Property'),
        ('outstanding_expenses', 'Outstanding Expenses'),
        ('other_recovery', 'Other Approved Deduction'),
    ], string='Category', tracking=True)
    amount = fields.Float(string='Amount', required=True, tracking=True)
    currency_id = fields.Many2one(
        'res.currency', string='Currency',
        default=lambda self: self.env.company.currency_id)
    date_identified = fields.Date(
        string='Date Identified', default=fields.Date.today, tracking=True)
    status = fields.Selection([
        ('pending', 'Pending'),
        ('agreed', 'Agreed'),
        ('recovered', 'Recovered'),
        ('settled', 'Settled'),
        ('waived', 'Waived'),
        ('disputed', 'Disputed'),
    ], string='Status', default='pending', tracking=True)
    settlement_date = fields.Date(string='Date Settled', tracking=True)
    responsible_department = fields.Char(string='Responsible Department')
    responsible_officer_id = fields.Many2one('res.users', string='Responsible Officer', tracking=True)
    employee_acknowledged = fields.Boolean(string='Employee Acknowledgement', tracking=True)
    remarks = fields.Text(string='Remarks')
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_settlement_attachment_rel',
        'settlement_id', 'attachment_id',
        string='Supporting Evidence')

    # Computed: net contribution to settlement
    signed_amount = fields.Float(
        string='Signed Amount', compute='_compute_signed_amount', store=True)

    @api.depends('amount', 'settlement_type', 'status')
    def _compute_signed_amount(self):
        for rec in self:
            if rec.status == 'waived':
                rec.signed_amount = 0.0
            else:
                rec.signed_amount = rec.amount if rec.settlement_type == 'entitlement' else -rec.amount

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.description} ({rec.amount})"


class HrOffboardingSettlementSummary(models.Model):
    """Final settlement summary computed from settlement lines."""
    _name = 'hr.offboarding.settlement.summary'
    _description = 'Offboarding Final Settlement Summary'
    _inherit = ['mail.thread', 'mail.activity.mixin', 'hr.state.guard.mixin']
    # Finance approval and payment fields are set by the approval action only.
    _guarded_fields = (
        'finance_officer_id', 'finance_manager_id', 'settlement_approved_by',
        'approval_date', 'payment_date', 'payment_reference',
    )
    _rec_name = 'display_name'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    employee_id = fields.Many2one(
        related='offboarding_id.employee_id', string='Employee', store=True)
    settlement_due_date = fields.Date(
        related='offboarding_id.settlement_due_date', string='30-Day Settlement Due Date', store=True)
    is_settlement_overdue = fields.Boolean(
        string='Settlement Overdue', compute='_compute_settlement_overdue')

    def _compute_settlement_overdue(self):
        for rec in self:
            rec.is_settlement_overdue = rec.offboarding_id.is_settlement_overdue
    total_gross_entitlements = fields.Float(
        string='Total Gross Entitlements', compute='_compute_totals', store=True, tracking=True)
    total_recoveries = fields.Float(
        string='Total Recoveries / Deductions', compute='_compute_totals', store=True, tracking=True)
    net_settlement_amount = fields.Float(
        string='Net Final Settlement Amount', compute='_compute_totals', store=True, tracking=True)
    settlement_approved_by = fields.Many2one(
        'res.users', string='Settlement Approved By', tracking=True)
    approval_date = fields.Date(string='Approval Date', tracking=True)
    payment_date = fields.Date(string='Payment Date', tracking=True)
    payment_reference = fields.Char(string='Payment Reference / Transaction Number', tracking=True)
    finance_officer_id = fields.Many2one('res.users', string='Finance Officer', tracking=True)
    finance_manager_id = fields.Many2one('res.users', string="Finance Manager's Approval", tracking=True)
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_settlement_summary_attachment_rel',
        'summary_id', 'attachment_id',
        string='Final Settlement Statement & Payment Evidence')

    @api.depends('offboarding_id.settlement_ids.amount',
                 'offboarding_id.settlement_ids.settlement_type',
                 'offboarding_id.settlement_ids.status')
    def _compute_totals(self):
        for rec in self:
            lines = rec.offboarding_id.settlement_ids
            entitlements = sum(lines.filtered(
                lambda l: l.settlement_type == 'entitlement' and l.status != 'waived'
            ).mapped('amount'))
            recoveries = sum(lines.filtered(
                lambda l: l.settlement_type == 'recovery' and l.status != 'waived'
            ).mapped('amount'))
            rec.total_gross_entitlements = entitlements
            rec.total_recoveries = recoveries
            rec.net_settlement_amount = entitlements - recoveries

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"Settlement Summary - {rec.offboarding_id.reference or ''} (Net: {rec.net_settlement_amount})"

    def action_finance_manager_approve(self):
        for rec in self:
            rec._approval_write({
                'finance_manager_id': self.env.user.id,
                'settlement_approved_by': self.env.user.id,
                'approval_date': fields.Date.today(),
            })
            rec.message_post(body=f"Final settlement summary approved by {self.env.user.name}.")
