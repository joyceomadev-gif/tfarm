from odoo import models, fields, api

from .hr_screening_case import CASE_STATUSES


class HrEmployeeScreeningExt(models.Model):
    """
    Extends hr.employee to link to background screening case.
    Smart button is visible ONLY to the Screening Officer and Managing Director groups.
    """
    _inherit = 'hr.employee'

    screening_case_ids = fields.One2many(
        'hr.screening.case', 'employee_id', string='Screening Cases')
    screening_case_count = fields.Integer(
        string='Screening Count', compute='_compute_screening_count')
    screening_completed = fields.Boolean(
        string='Background Screening Completed',
        compute='_compute_screening_completed',
        store=True,
        help='Indicates whether employee background screening has been completed and cleared.')
    latest_screening_status = fields.Selection(
        CASE_STATUSES, string='Screening Status',
        compute='_compute_latest_screening_status')

    @api.depends('screening_case_ids.state')
    def _compute_screening_completed(self):
        for emp in self:
            emp.screening_completed = any(
                c.state in ('cleared', 'closed') for c in emp.screening_case_ids
            )

    @api.depends('screening_case_ids.state')
    def _compute_latest_screening_status(self):
        for emp in self:
            latest = emp.screening_case_ids.sorted('create_date', reverse=True)[:1]
            emp.latest_screening_status = latest.state if latest else False

    def _compute_screening_count(self):
        for emp in self:
            emp.screening_case_count = len(emp.screening_case_ids)

    def action_view_screening_case(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Background Screening — {self.name}',
            'res_model': 'hr.screening.case',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {'default_employee_id': self.id},
        }
