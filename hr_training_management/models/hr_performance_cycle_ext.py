from odoo import models, fields, api


class PerformanceCycleTrainingExt(models.Model):
    """
    Extends hr.performance.cycle with training statistics for the dashboard.
    """
    _inherit = 'hr.performance.cycle'

    # Training stats
    training_nominations_count = fields.Integer(
        string='Nominations Count',
        compute='_compute_training_stats', store=True)
    training_approved_count = fields.Integer(
        string='Trainings Approved',
        compute='_compute_training_stats', store=True)
    training_completed_count = fields.Integer(
        string='Trainings Completed',
        compute='_compute_training_stats', store=True)
    training_validated_count = fields.Integer(
        string='Trainings Validated',
        compute='_compute_training_stats', store=True)
    training_completion_rate = fields.Float(
        string='Training Completion Rate (%)',
        compute='_compute_training_stats', store=True)

    nomination_ids = fields.One2many(
        'hr.training.nomination', 'cycle_id', string='Training Nominations')

    @api.depends('nomination_ids', 'nomination_ids.approval_status',
                 'nomination_ids.completion_status', 'nomination_ids.validation_status')
    def _compute_training_stats(self):
        for cycle in self:
            noms = cycle.nomination_ids
            cycle.training_nominations_count = len(noms)
            cycle.training_approved_count = len(
                noms.filtered(lambda n: n.approval_status == 'approved'))
            cycle.training_completed_count = len(
                noms.filtered(lambda n: n.completion_status == 'attended'))
            cycle.training_validated_count = len(
                noms.filtered(lambda n: n.validation_status == 'validated'))
            approved = cycle.training_approved_count
            cycle.training_completion_rate = (
                (cycle.training_completed_count / approved * 100)
                if approved else 0.0)

    def action_view_training_nominations(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Training Nominations',
            'res_model': 'hr.training.nomination',
            'view_mode': 'list,form',
            'domain': [('cycle_id', '=', self.id)],
            'context': {'default_cycle_id': self.id},
        }
