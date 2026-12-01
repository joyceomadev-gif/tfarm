from odoo import models, fields


class HrOffboardingDeptConfig(models.Model):
    """Configurable catalogue of clearance departments (OFF-08)."""
    _name = 'hr.offboarding.dept.config'
    _description = 'Offboarding Department Clearance Catalogue'
    _order = 'sequence, name'

    sequence = fields.Integer(string='Sequence', default=10)
    name = fields.Char(string='Department Name', required=True)
    default_officer_id = fields.Many2one('res.users', string='Default Responsible Officer')
    default_officer_group_id = fields.Many2one(
        'res.groups', string='Default Responsible Group')
    default_dept_head_id = fields.Many2one('res.users', string='Default Department Head')
    default_dept_head_group_id = fields.Many2one(
        'res.groups', string='Default Department Head Group')
    clearance_areas = fields.Text(string='Default Clearance Areas / Checklist')
    is_mandatory = fields.Boolean(string='Mandatory', default=True)
    active = fields.Boolean(string='Active', default=True)


class HrOffboardingHandoverItemConfig(models.Model):
    """Configurable catalogue of handover items (OFF-05, OFF-08)."""
    _name = 'hr.offboarding.handover.item.config'
    _description = 'Offboarding Handover Item Catalogue'
    _order = 'sequence, name'

    sequence = fields.Integer(string='Sequence', default=10)
    name = fields.Char(string='Item Description', required=True)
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
    ], string='Item Type', default='duties', required=True)
    is_mandatory = fields.Boolean(string='Mandatory', default=True)
    active = fields.Boolean(string='Active', default=True)


class HrOffboardingAssetTypeConfig(models.Model):
    """Configurable catalogue of asset types (OFF-06, OFF-08)."""
    _name = 'hr.offboarding.asset.type.config'
    _description = 'Offboarding Asset Type Catalogue'
    _order = 'sequence, name'

    sequence = fields.Integer(string='Sequence', default=10)
    name = fields.Char(string='Asset Type Name', required=True)
    code = fields.Char(string='Code')
    active = fields.Boolean(string='Active', default=True)


class HrOffboardingItSystemConfig(models.Model):
    """Configurable catalogue of IT access types & systems (OFF-07, OFF-08)."""
    _name = 'hr.offboarding.it.system.config'
    _description = 'Offboarding IT System Catalogue'
    _order = 'sequence, name'

    sequence = fields.Integer(string='Sequence', default=10)
    name = fields.Char(string='System / Access Description', required=True)
    access_type = fields.Selection([
        ('email', 'Official Email Account'),
        ('erp', 'ERP / Business Application'),
        ('network', 'Company Network Access'),
        ('vpn', 'VPN / Remote Access'),
        ('cloud', 'Cloud Storage'),
        ('banking', 'Financial / Banking System'),
        ('website', 'Company Website / Admin'),
        ('biometric', 'Biometric Access'),
        ('building', 'Building / Office Access Card'),
        ('cctv', 'CCTV / Security System'),
        ('shared_accounts', 'Shared Account Credentials'),
        ('third_party', 'Third-Party Application'),
        ('other', 'Other'),
    ], string='Access Type', default='other', required=True)
    active = fields.Boolean(string='Active', default=True)
