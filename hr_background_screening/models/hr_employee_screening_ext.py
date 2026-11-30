from odoo import models, fields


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
    latest_screening_status = fields.Selection(
        related='screening_case_ids.state', string='Screening Status', readonly=True)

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
