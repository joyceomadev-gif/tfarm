from odoo import models, fields


class HrOffboardingAsset(models.Model):
    """Section D: Company Asset Recovery Register."""
    _name = 'hr.offboarding.asset'
    _description = 'Offboarding Asset Recovery'
    _order = 'sequence'

    offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Offboarding Record',
        required=True, ondelete='cascade')
    sequence = fields.Integer(string='#', default=10)
    asset_description = fields.Char(string='Asset Description', required=True)
    asset_id_serial = fields.Char(string='Asset ID / Serial Number')
    asset_type = fields.Selection([
        ('laptop', 'Laptop / Desktop Computer'),
        ('phone', 'Mobile Phone'),
        ('sim', 'SIM Card'),
        ('id_card', 'Company Identification Card'),
        ('keys_access', 'Office Keys / Access Cards'),
        ('uniform', 'Uniform'),
        ('ppe', 'Personal Protective Equipment (PPE)'),
        ('tools', 'Tools and Equipment'),
        ('vehicle', 'Company Vehicle'),
        ('vehicle_docs', 'Vehicle Documents / Fuel Cards'),
        ('files', 'Company Files and Documents'),
        ('storage', 'Storage Devices'),
        ('other', 'Other Assigned Assets'),
    ], string='Asset Type')
    date_issued = fields.Date(string='Date Issued')
    date_returned = fields.Date(string='Date Returned')
    return_status = fields.Selection([
        ('pending', 'Pending Return'),
        ('returned', 'Returned'),
        ('missing', 'Missing'),
        ('damaged', 'Damaged'),
        ('not_applicable', 'Not Applicable'),
    ], string='Return Status', default='pending', required=True)
    condition = fields.Selection([
        ('good', 'Good'),
        ('damaged', 'Damaged'),
        ('missing', 'Missing'),
    ], string='Condition on Return')
    responsible_officer_id = fields.Many2one(
        'res.users', string='Responsible Officer')
    employee_confirmed = fields.Boolean(string='Employee Confirmation')
    remarks = fields.Text(string='Remarks / Outstanding Issues')
    monetary_value = fields.Float(
        string='Estimated Value (for recoveries)',
        help='Only relevant if asset is damaged or missing and cost recovery is applicable.')
    attachment_ids = fields.Many2many(
        'ir.attachment',
        'hr_offboarding_asset_attachment_rel',
        'asset_id', 'attachment_id',
        string='Asset Return Form / Supporting Documents')
