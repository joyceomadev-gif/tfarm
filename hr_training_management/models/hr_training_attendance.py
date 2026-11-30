from odoo import models, fields
from odoo.exceptions import ValidationError


class HrTrainingAttendance(models.Model):
    """
    Section E: Training Attendance and Completion.
    Completed by the employee after attending the approved training.
    """
    _name = 'hr.training.attendance'
    _description = 'Training Attendance and Evidence'

    nomination_id = fields.Many2one(
        'hr.training.nomination', string='Training Nomination',
        required=True, ondelete='cascade')
    employee_id = fields.Many2one(
        related='nomination_id.employee_id', store=True, readonly=True)

    # Attendance details
    actual_start_date = fields.Date(string='Actual Training Start Date')
    actual_end_date = fields.Date(string='Actual Training Completion Date')
    attended = fields.Selection([
        ('attended', 'Yes — Fully Attended'),
        ('partially_attended', 'Partially Attended'),
        ('not_attended', 'No — Did Not Attend'),
    ], string='Training Attended', required=True, default='attended')
    actual_duration = fields.Char(string='Actual Training Duration')
    actual_provider = fields.Char(string='Training Provider / Institution Attended')
    actual_cost = fields.Float(string='Actual Training Cost Incurred')

    # Certification
    certificate_obtained = fields.Boolean(string='Certificate Obtained')
    certification_name = fields.Char(string='Certification / Qualification Obtained')

    # Employee reflection
    knowledge_acquired = fields.Text(string='Skills and Knowledge Acquired')
    training_experience = fields.Text(string="Employee's Training Experience")
    lessons_learned = fields.Text(string='Key Lessons Learned')
    job_improvement_plan = fields.Text(string='How the Training Will Improve Job Performance')
    knowledge_application = fields.Text(
        string='Recommendations for Applying the Knowledge at Work')

    # Mandatory supporting documents
    certificate_attachment = fields.Many2many(
        'ir.attachment',
        'hr_training_cert_attachment_rel',
        'attendance_id', 'attachment_id',
        string='Certificate of Attendance / Completion')
    attendance_evidence = fields.Many2many(
        'ir.attachment',
        'hr_training_att_evidence_rel',
        'attendance_id', 'attachment_id',
        string='Attendance Evidence')
    training_report = fields.Many2many(
        'ir.attachment',
        'hr_training_report_rel',
        'attendance_id', 'attachment_id',
        string='Training Report')
    training_materials = fields.Many2many(
        'ir.attachment',
        'hr_training_materials_rel',
        'attendance_id', 'attachment_id',
        string='Training Materials (where required)')
