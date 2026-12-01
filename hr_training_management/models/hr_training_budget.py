from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrTrainingBudget(models.Model):
    """
    TRN-11: Authorised training budget per department and year.
    Tracks budget allocations, expenditures, and remaining funds.
    """
    _name = 'hr.training.budget'
    _description = 'Department Training Budget'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'year desc, department_id'

    name = fields.Char(
        string='Budget Name',
        compute='_compute_name',
        store=True
    )
    department_id = fields.Many2one(
        'hr.department',
        string='Department',
        required=True,
        tracking=True,
        ondelete='restrict'
    )
    year = fields.Integer(
        string='Budget Year',
        required=True,
        default=lambda self: fields.Date.today().year,
        tracking=True
    )
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id
    )
    allocated_amount = fields.Monetary(
        string='Allocated Budget',
        currency_field='currency_id',
        required=True,
        tracking=True
    )
    spent_amount = fields.Monetary(
        string='Spent / Committed Budget',
        currency_field='currency_id',
        compute='_compute_budget_usage',
        store=True
    )
    remaining_amount = fields.Monetary(
        string='Remaining Budget',
        currency_field='currency_id',
        compute='_compute_budget_usage',
        store=True
    )
    notes = fields.Text(string='Notes')

    @api.depends('department_id.name', 'year')
    def _compute_name(self):
        for rec in self:
            dept_name = rec.department_id.name if rec.department_id else 'All Departments'
            rec.name = f"{dept_name} - {rec.year} Training Budget"

    @api.depends('department_id', 'year', 'allocated_amount')
    def _compute_budget_usage(self):
        Nomination = self.env['hr.training.nomination']
        for rec in self:
            if not rec.department_id or not rec.year:
                rec.spent_amount = 0.0
                rec.remaining_amount = rec.allocated_amount
                continue
            nominations = Nomination.search([
                ('department_id', '=', rec.department_id.id),
                ('approval_status', '=', 'approved'),
            ])
            spent = 0.0
            for nom in nominations:
                nom_year = (
                    nom.approval_date.year if nom.approval_date
                    else (nom.date_of_recommendation.year if nom.date_of_recommendation
                          else rec.year)
                )
                if nom_year == rec.year:
                    spent += nom.approved_budget
            rec.spent_amount = spent
            rec.remaining_amount = rec.allocated_amount - spent

    @api.constrains('department_id', 'year')
    def _check_unique_dept_year(self):
        for rec in self:
            existing = self.search([
                ('department_id', '=', rec.department_id.id),
                ('year', '=', rec.year),
                ('id', '!=', rec.id)
            ], limit=1)
            if existing:
                raise ValidationError(
                    f'A training budget for department "{rec.department_id.name}" and year {rec.year} already exists.'
                )
