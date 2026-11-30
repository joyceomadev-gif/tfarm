from odoo import models, fields


class TechnicalEvaluationTrainingExt(models.Model):
    """
    Extends hr.technical.evaluation to add a "Nominate Training" action
    when a skills gap is identified during the evaluation.
    """
    _inherit = 'hr.technical.evaluation'

    training_nomination_ids = fields.One2many(
        'hr.training.nomination', 'source_technical_eval_id',
        string='Training Nominations from this Evaluation')
    training_nomination_count = fields.Integer(
        string='Nominations',
        compute='_compute_nomination_count')

    def _compute_nomination_count(self):
        for rec in self:
            rec.training_nomination_count = len(rec.training_nomination_ids)

    def action_nominate_training(self):
        """
        Open a new training nomination pre-filled with the employee,
        cycle, and evaluator comments as the skills gap.
        """
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Nominate Training',
            'res_model': 'hr.training.nomination',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_employee_id': self.employee_id.id,
                'default_cycle_id': self.cycle_id.id,
                'default_initiated_by': 'supervisor',
                'default_skills_gap': self.evaluator_comments or '',
                'default_source_technical_eval_id': self.id,
            },
        }

    def action_view_training_nominations(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Training Nominations',
            'res_model': 'hr.training.nomination',
            'view_mode': 'list,form',
            'domain': [('source_technical_eval_id', '=', self.id)],
        }
