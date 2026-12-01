from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FinalScorecardTrainingExt(models.Model):
    """
    Extends hr.final.scorecard to show training history
    for the employee across all cycles.
    TRN-15: Lock scorecard finalisation if unvalidated training exists
    unless a deferral reason is recorded.
    """
    _inherit = 'hr.final.scorecard'

    # Training records for this employee (all cycles — full history)
    training_record_ids = fields.One2many(
        'hr.training.record', 'employee_id',
        string='Training History',
        domain="[('employee_id', '=', employee_id)]")

    training_history_count = fields.Integer(
        string='Training Records',
        compute='_compute_training_history')
    training_pending_validation_count = fields.Integer(
        string='Pending Validation',
        compute='_compute_training_history')
    # Approved trainings in THIS cycle that are still unvalidated
    cycle_unvalidated_training = fields.Integer(
        string='Unvalidated Trainings (This Cycle)',
        compute='_compute_training_history')

    training_deferral_reason = fields.Text(
        string='Training Deferral Reason',
        help='Reason for deferring unvalidated training when closing this appraisal cycle.'
    )

    @api.depends('employee_id', 'cycle_id')
    def _compute_training_history(self):
        TrainingRecord = self.env['hr.training.record']
        for sc in self:
            all_records = TrainingRecord.search(
                [('employee_id', '=', sc.employee_id.id)])
            sc.training_history_count = len(all_records)
            sc.training_pending_validation_count = len(
                all_records.filtered(lambda r: r.validation_status == 'pending'))
            cycle_records = all_records.filtered(
                lambda r: r.cycle_id.id == sc.cycle_id.id)
            sc.cycle_unvalidated_training = len(
                cycle_records.filtered(lambda r: r.validation_status != 'validated'))

    def action_hr_approve(self):
        """
        TRN-15: Block finalisation if approved training in this cycle
        remains unvalidated, unless a deferral reason is provided.
        """
        for sc in self:
            unvalidated_nominations = self.env['hr.training.nomination'].search([
                ('employee_id', '=', sc.employee_id.id),
                ('cycle_id', '=', sc.cycle_id.id),
                ('approval_status', '=', 'approved'),
                ('validation_status', '!=', 'validated'),
            ])
            if unvalidated_nominations and not sc.training_deferral_reason:
                titles = ", ".join(unvalidated_nominations.mapped('training_title'))
                raise ValidationError(
                    f"Scorecard cannot be finalised because approved training ({titles}) "
                    "in this performance cycle is still unvalidated. "
                    "Please complete validation or provide a Training Deferral Reason."
                )
        return super().action_hr_approve()

    def action_view_training_history(self):
        return {
            'type': 'ir.actions.act_window',
            'name': f'Training History — {self.employee_id.name}',
            'res_model': 'hr.training.record',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.employee_id.id)],
            'context': {'default_employee_id': self.employee_id.id},
        }

    def action_nominate_training(self):
        """Shortcut: create a training nomination from the scorecard."""
        return {
            'type': 'ir.actions.act_window',
            'name': 'New Training Nomination',
            'res_model': 'hr.training.nomination',
            'view_mode': 'form',
            'context': {
                'default_employee_id': self.employee_id.id,
                'default_cycle_id': self.cycle_id.id,
                'default_initiated_by': 'supervisor',
            },
        }
