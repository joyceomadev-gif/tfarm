from odoo import models, fields

CHECK_CATEGORIES = [
    ('identity', '1. Identity and Personal Information Verification'),
    ('guarantor_reference', '2. Guarantor and Reference Verification'),
    ('employment_history', '3. Employment History Verification'),
    ('education', '4. Educational Qualification Verification'),
    ('professional_license', '5. Professional Qualification and Licensing Verification'),
    ('character_security', '6. Character and Security Verification'),
    ('financial_credit', '7. Financial Integrity and Credit Verification'),
    ('corporate_directorship', '8. Corporate Directorship and Conflict-of-Interest Verification'),
    ('regulatory_sanctions', '9. Regulatory, Sanctions and Watchlist Screening'),
    ('digital_footprint', '10. Digital Footprint and Social Media Verification'),
    ('medical_fitness', '11. Medical, Health and Fitness Verification'),
    ('substance_drug', '12. Substance and Drug Screening'),
    ('legal_litigation', '13. Legal and Litigation Verification'),
    ('psychometric_competency', '14. Psychometric and Competency Assessment'),
    ('source_register', '15. Source Document Verification Register'),
]


class HrScreeningTemplate(models.Model):
    """
    Role-dependent screening profile template.
    Allows HR to configure mandatory vs optional checks by job position,
    department, or employment category.
    """
    _name = 'hr.screening.template'
    _description = 'Screening Configuration Template'

    name = fields.Char(string='Template Name', required=True)
    department_id = fields.Many2one('hr.department', string='Department')
    job_id = fields.Many2one('hr.job', string='Job Position')
    employment_type = fields.Selection([
        ('permanent', 'Permanent'),
        ('contract', 'Contract'),
        ('probation', 'Probation'),
        ('intern', 'Intern'),
        ('part_time', 'Part Time'),
        ('casual', 'Casual'),
        ('temporary', 'Temporary'),
    ], string='Employment Type')
    role_category = fields.Selection([
        ('driver', 'Driver / Logistics'),
        ('food_handler', 'Food Handler / Catering / Processing'),
        ('finance', 'Finance / Cash Handling'),
        ('general', 'General / Standard Role'),
    ], string='Role Category')
    is_baseline = fields.Boolean(string='Is Baseline Template', default=False)
    description = fields.Text(string='Description / Applicability Criteria')
    active = fields.Boolean(default=True)

    line_ids = fields.One2many(
        'hr.screening.template.line', 'template_id', string='Configured Checks')


class HrScreeningTemplateLine(models.Model):
    _name = 'hr.screening.template.line'
    _description = 'Screening Template Check Item'
    _order = 'sequence, category'

    template_id = fields.Many2one(
        'hr.screening.template', string='Template', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Sequence', default=10)
    category = fields.Selection(
        CHECK_CATEGORIES, string='Check Category', required=True)
    verification_item = fields.Char(
        string='Verification Item', required=True,
        help='E.g., NIN Verification, CAC Search, Food Handling Fitness, etc.')
    is_mandatory = fields.Boolean(
        string='Mandatory for Role', default=True)
    default_verification_method = fields.Selection([
        ('online', 'Online / Portal'),
        ('physical', 'Physical Inspection / Field Visit'),
        ('written', 'Written Inquiry / Official Letter'),
        ('third_party', 'Third-Party Verification Agency'),
    ], string='Default Method', default='online')
