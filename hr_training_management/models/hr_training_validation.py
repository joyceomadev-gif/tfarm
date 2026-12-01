from odoo import models, fields


class HrTrainingValidation(models.Model):
    """
    Section F: Supervisor Post-Training Validation.
    Completed by the reporting supervisor — assesses whether training
    actually achieved its objectives and benefited the organisation.
    """
    _name = 'hr.training.validation'
    _description = 'Supervisor Post-Training Validation'

    nomination_id = fields.Many2one(
        'hr.training.nomination', string='Training Nomination',
        required=True, ondelete='cascade')
    employee_id = fields.Many2one(
        related='nomination_id.employee_id', store=True, readonly=True)
    supervisor_id = fields.Many2one(
        'res.users', string="Supervisor's Name", required=True)
    validation_date = fields.Date(
        string='Date of Validation', default=fields.Date.today)
    supervisor_signature = fields.Binary(string='Supervisor Signature')

    # Validation questions (from spec)
    attended = fields.Boolean(string='Was the Approved Training Attended?')
    successfully_completed = fields.Boolean(string='Was the Training Successfully Completed?')
    certificate_submitted = fields.Boolean(string='Was the Training Certificate Submitted?')
    knowledge_demonstrated = fields.Boolean(
        string='Has the Employee Demonstrated the Knowledge Acquired?')
    performance_improved = fields.Boolean(
        string='Has the Training Improved Job Performance?')
    knowledge_applied = fields.Boolean(
        string='Has the Employee Applied the Knowledge at Work?')
    knowledge_shared = fields.Boolean(
        string='Has the Employee Shared Knowledge with Colleagues?')

    # Assessment
    effectiveness_assessment = fields.Text(
        string="Supervisor's Assessment of Training Effectiveness", required=True)
    outstanding_requirements = fields.Text(
        string='Outstanding Training Requirements')
    supervisor_comments = fields.Text(string="Supervisor's Comments")

    # Computed effectiveness score for reporting
    effectiveness_score = fields.Integer(
        string='Effectiveness Score (out of 7)',
        compute='_compute_effectiveness_score', store=True)

    def _compute_effectiveness_score(self):
        booleans = [
            'attended', 'successfully_completed', 'certificate_submitted',
            'knowledge_demonstrated', 'performance_improved',
            'knowledge_applied', 'knowledge_shared',
        ]
        for rec in self:
            rec.effectiveness_score = sum(1 for f in booleans if getattr(rec, f))
