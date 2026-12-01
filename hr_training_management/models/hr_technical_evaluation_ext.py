from odoo import models, fields, api


class TechnicalEvaluationTrainingExt(models.Model):
    """
    Extends hr.technical.evaluation to add a "Nominate Training" action
    and auto-create a draft nomination when a skills gap is identified.
    TRN-10: Auto-create draft nomination on skills gap, no duplicates.
    """
    _inherit = 'hr.technical.evaluation'

    skills_gap_identified = fields.Boolean(
        string='Skills Gap Identified?',
        default=False,
        tracking=True
    )
    skills_gap_description = fields.Text(
        string='Identified Skills Gap',
        tracking=True
    )
    training_nomination_ids = fields.One2many(
        'hr.training.nomination', 'source_technical_eval_id',
        string='Training Nominations from this Evaluation'
    )
    training_nomination_count = fields.Integer(
        string='Nominations',
        compute='_compute_nomination_count'
    )

    def _compute_nomination_count(self):
        for rec in self:
            rec.training_nomination_count = len(rec.training_nomination_ids)

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for rec in records:
            rec._check_and_create_skills_gap_nomination()
        return records

    def write(self, vals):
        res = super().write(vals)
        if 'skills_gap_identified' in vals or 'skills_gap_description' in vals:
            for rec in self:
                rec._check_and_create_skills_gap_nomination()
        return res

    def _check_and_create_skills_gap_nomination(self):
        for rec in self:
            has_gap = rec.skills_gap_identified or bool(rec.skills_gap_description)
            if not has_gap:
                continue
            # TRN-10: No duplicates - exactly one auto-generated nomination per evaluation
            if rec.training_nomination_ids:
                continue
            if not rec.employee_id:
                continue

            gap_text = (
                rec.skills_gap_description
                or rec.evaluator_comments
                or f"Skills gap identified in technical evaluation for goal {rec.goal_id.goal_code or ''}"
            )
            title = f"Training Need: {rec.goal_id.goal_code or 'Technical Skills Development'}"

            nomination = self.env['hr.training.nomination'].create({
                'employee_id': rec.employee_id.id,
                'cycle_id': rec.cycle_id.id if rec.cycle_id else False,
                'source_technical_eval_id': rec.id,
                'training_title': title,
                'training_category': 'technical',
                'skills_gap': gap_text,
                'training_source': 'appraisal_gap',
                'initiated_by': 'supervisor',
                'is_auto_generated': True,
            })
            rec.message_post(
                body=f"Draft training nomination {nomination.reference} auto-generated for identified skills gap."
            )
            supervisor = rec.employee_id.parent_id
            if supervisor and supervisor.user_id:
                supervisor.message_notify(
                    subject=f"Training Nomination Auto-Generated: {title}",
                    body=(
                        f"A training nomination has been automatically generated for {rec.employee_id.name} "
                        "following a skills gap identified in their technical evaluation."
                    ),
                    partner_ids=supervisor.user_id.partner_id.ids
                )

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
                'default_training_source': 'appraisal_gap',
                'default_skills_gap': self.skills_gap_description or self.evaluator_comments or '',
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
