from odoo import models, fields


class HrOffboardingHandover(models.Model):
    """Section C: Handover and Knowledge Transfer Checklist."""
    _name = 'hr.offboarding.handover'
    _description = 'Offboarding Handover Item'
    _order = 'sequence'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    sequence = fields.Integer(string='#', default=10)
    item_description = fields.Char(string='Item / Responsibility', required=True)
    item_type = fields.Selection([
        ('duties', 'Outstanding Duties & Responsibilities'),
        ('projects', 'Ongoing Projects'),
        ('tasks', 'Pending Tasks'),
        ('relationships', 'Customer / Supplier Relationships'),
        ('files', 'Files and Official Documents'),
        ('credentials', 'Passwords / Credentials'),
        ('knowledge', 'Knowledge Transfer'),
        ('keys', 'Keys and Office Documents'),
        ('handover_report', 'Handover Report / Briefing Note'),
        ('other', 'Other'),
    ], string='Type', default='other')
    status = fields.Selection([
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('not_applicable', 'Not Applicable'),
    ], string='Status', default='pending', required=True)
    date_completed = fields.Date(string='Date Completed')
    handed_over_by = fields.Char(string='Handed Over By')
    received_by = fields.Char(string='Received By')
    successor_officer = fields.Many2one(
        'hr.employee', string='Successor / Receiving Officer')
    remarks = fields.Text(string='Remarks')
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_handover_attachment_rel',
        'handover_id', 'attachment_id',
        string='Supporting Documents')
    manager_confirmed = fields.Boolean(string='Reporting Manager Confirmed')
