from odoo import models, fields


class HrEmployeeBank(models.Model):
    """Section D: Bank Account Details."""
    _name = 'hr.employee.bank'
    _description = 'Employee Bank Account Details'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    bank_name = fields.Char(string='Bank Name', required=True)
    account_type = fields.Selection([
        ('savings', 'Savings'),
        ('current', 'Current'),
    ], string='Account Type', required=True)
    bank_branch = fields.Char(string='Bank Branch')
    account_name = fields.Char(
        string='Account Name (as on bank records)', required=True)
    nuban = fields.Char(string='NUBAN / Account Number', required=True)
    nuban_masked = fields.Char(
        string='Account No. (Masked)', compute='_compute_masked_nuban', store=False)
    is_primary = fields.Boolean(string='Primary Account', default=False)

    def _compute_masked_nuban(self):
        for rec in self:
            if rec.nuban and len(rec.nuban) > 4:
                rec.nuban_masked = '*' * (len(rec.nuban) - 4) + rec.nuban[-4:]
            else:
                rec.nuban_masked = rec.nuban or ''
