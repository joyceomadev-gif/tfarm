from odoo import models, fields, api


class HrOffboardingSettlement(models.Model):
    """
    Section I: Recoveries and Final Settlement.
    Each line is either an entitlement (+) or a recovery/deduction (-).
    """
    _name = 'hr.offboarding.settlement'
    _description = 'Offboarding Settlement Item'
    _order = 'settlement_type, sequence'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    sequence = fields.Integer(string='#', default=10)
    settlement_type = fields.Selection([
        ('entitlement', 'Entitlement'),
        ('recovery', 'Recovery / Deduction'),
    ], string='Type', required=True)
    description = fields.Char(string='Description', required=True)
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
    ], string='Category')
    amount = fields.Float(string='Amount', required=True)
    currency_id = fields.Many2one(
        'res.currency', string='Currency',
        default=lambda self: self.env.company.currency_id)
    status = fields.Selection([
        ('pending', 'Pending'),
        ('agreed', 'Agreed'),
        ('settled', 'Settled'),
        ('waived', 'Waived'),
        ('disputed', 'Disputed'),
    ], string='Status', default='pending')
    settlement_date = fields.Date(string='Date Settled')
    responsible_department = fields.Char(string='Responsible Department')
    responsible_officer_id = fields.Many2one('res.users', string='Responsible Officer')
    employee_acknowledged = fields.Boolean(string='Employee Acknowledgement')
    remarks = fields.Text(string='Remarks')

    # Computed: net contribution to settlement
    signed_amount = fields.Float(
        string='Signed Amount', compute='_compute_signed_amount', store=True)

    @api.depends('amount', 'settlement_type')
    def _compute_signed_amount(self):
        for rec in self:
            rec.signed_amount = rec.amount if rec.settlement_type == 'entitlement' else -rec.amount


class HrOffboardingSettlementSummary(models.Model):
    """Final settlement summary computed from settlement lines."""
    _name = 'hr.offboarding.settlement.summary'
    _description = 'Offboarding Final Settlement Summary'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    total_gross_entitlements = fields.Float(
        string='Total Gross Entitlements', readonly=True)
    total_recoveries = fields.Float(
        string='Total Recoveries / Deductions', readonly=True)
    net_settlement_amount = fields.Float(
        string='Net Final Settlement Amount', readonly=True)
    settlement_approved_by = fields.Many2one(
        'res.users', string='Settlement Approved By')
    approval_date = fields.Date(string='Approval Date')
    payment_date = fields.Date(string='Payment Date')
    payment_reference = fields.Char(string='Payment Reference / Transaction Number')
    finance_officer_id = fields.Many2one('res.users', string='Finance Officer')
    finance_manager_id = fields.Many2one('res.users', string="Finance Manager's Approval")
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_settlement_summary_attachment_rel',
        'summary_id', 'attachment_id',
        string='Final Settlement Statement & Payment Evidence')
