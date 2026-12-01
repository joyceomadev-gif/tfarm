from odoo import models, fields


class HrOffboardingExitInterview(models.Model):
    """Section H: Exit Interview."""
    _name = 'hr.offboarding.exit.interview'
    _description = 'Offboarding Exit Interview'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    interview_conducted = fields.Boolean(
        string='Exit Interview Conducted', default=False)
    interview_date = fields.Date(string='Interview Date')
    interviewer_id = fields.Many2one(
        'res.users', string='Interviewing HR Officer')
    interviewer_signature = fields.Binary(string='Interviewer Signature')
    reason_for_leaving = fields.Text(string='Reason for Leaving')
    org_feedback = fields.Text(string="Employee's Feedback on the Organisation")
    management_feedback = fields.Text(string='Management and Supervisory Feedback')
    environment_feedback = fields.Text(string='Working Environment Feedback')
    remuneration_feedback = fields.Text(string='Remuneration and Benefits Feedback')
    suggestions = fields.Text(string="Employee's Suggestions / Recommendations")
    reason_for_other_employer = fields.Text(
        string='Reason for Choosing Another Employer (if applicable)')
    re_employment_eligible = fields.Selection([
        ('yes', 'Yes'),
        ('no', 'No'),
        ('conditional', 'Conditional'),
    ], string='Re-employment Eligibility')
    hr_observations = fields.Text(string='HR Observations and Recommendations')
    interview_attachment = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_interview_attachment_rel',
        'interview_id', 'attachment_id',
        string='Completed Exit Interview Form')

    # Section G: Confidentiality
    confidentiality_obligations_reaffirmed = fields.Boolean(
        string='Confidentiality Obligations Reaffirmed')
    nda_reviewed = fields.Boolean(string='NDA Reviewed')
    non_solicitation_reaffirmed = fields.Boolean(
        string='Non-Solicitation Obligations Reaffirmed')
    non_compete_reviewed = fields.Boolean(
        string='Non-Compete Obligations Reviewed')
    ip_obligations_reaffirmed = fields.Boolean(
        string='Company IP / Proprietary Information Obligations Reaffirmed')
    return_delete_company_info = fields.Boolean(
        string='Confirmation of Return / Deletion of Company Information')
    exit_declaration_signed = fields.Boolean(
        string='Exit Confidentiality Declaration Signed')
    employee_confidentiality_signature = fields.Binary(
        string='Employee Confidentiality Declaration Signature')
    confidentiality_attachment = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_conf_attachment_rel',
        'interview_id', 'attachment_id',
        string='Signed Confidentiality Declaration')
