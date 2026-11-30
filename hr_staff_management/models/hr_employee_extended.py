from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrVersionMaritalStatus(models.Model):
    """Adds the Nigerian-context marital-status options to the native list.

    Odoo 19 keeps ``marital_status`` on ``hr.version`` with a callable
    selection, so ``selection_add`` cannot extend it; the callable itself is
    extended instead and ``hr.employee`` picks it up through ``_inherits``.
    """
    _inherit = 'hr.version'

    def _get_marital_status_selection(self):
        return super()._get_marital_status_selection() + [
            ('widowed', 'Widowed'),
            ('separated', 'Separated'),
        ]


class HrEmployeeExtended(models.Model):
    """
    Extends hr.employee with Nigerian-context personal data fields.
    Sections A, B of the Employee Personal Data spec.
    """
    _inherit = 'hr.employee'

    # ── Section A: Personal Information ──────────────────────────────────────
    surname = fields.Char(string='Surname', tracking=True)
    first_name = fields.Char(string='First Name', tracking=True)
    other_names = fields.Char(string='Other Names', tracking=True)
    maiden_name = fields.Char(string='Maiden Name (if applicable)', tracking=True)

    # Odoo 19 stores the native value on hr.version as `marital`, so the value is
    # exposed here as a writable related field instead of a competing column:
    # the employee form and the contract version stay in sync.
    marital_status = fields.Selection(
        related='version_id.marital',
        string='Detailed Marital Status',
        readonly=False,
        tracking=True,
    )

    place_of_birth = fields.Char(string='Place of Birth', tracking=True)
    state_of_origin = fields.Char(string='State of Origin', tracking=True)
    lga = fields.Char(string='Local Government Area (LGA)', tracking=True)
    ethnic_group = fields.Char(string='Ethnic Group / Tribe', tracking=True)
    religion = fields.Char(string='Religion', tracking=True)

    number_of_children = fields.Integer(string='Number of Children', default=0, tracking=True)
    number_of_dependants = fields.Integer(string='Number of Dependants', default=0, tracking=True)
    height_cm = fields.Float(string='Height (cm)', tracking=True)

    residential_address = fields.Text(string='Current Residential Address', tracking=True)
    nearest_bus_stop = fields.Char(string='Nearest Bus Stop', tracking=True)
    permanent_home_address = fields.Text(string='Permanent Home Address', tracking=True)

    alt_phone = fields.Char(string='Alternative Phone Number', tracking=True)
    personal_email = fields.Char(string='Personal Email Address', tracking=True)
    alt_email = fields.Char(string='Alternative Email Address', tracking=True)

    # ── Section B: Employment Information ────────────────────────────────────
    date_of_first_appointment = fields.Date(string='Date of First Appointment', tracking=True)
    work_location_duty_station = fields.Char(string='Work Location / Duty Station', tracking=True)
    employment_type = fields.Selection([
        ('permanent', 'Permanent'),
        ('contract', 'Contract'),
        ('probation', 'Probation'),
        ('intern', 'Intern'),
        ('part_time', 'Part Time'),
        ('casual', 'Casual'),
        ('temporary', 'Temporary'),
    ], string='Employment Type', tracking=True)
    date_of_confirmation = fields.Date(string='Date of Confirmation', tracking=True)

    # ── Section O: Onboarding Status & Data Consent ──────────────────────────
    data_consent = fields.Boolean(
        string='Personal Data Protection Consent Given',
        default=False,
        tracking=True,
        help='Employee has been informed and has consented to the collection and processing of their personal data in accordance with the NDPR and applicable data protection law.'
    )
    onboarding_status = fields.Selection([
        ('draft', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('verified', 'Documents Verified'),
        ('approved', 'Approved'),
    ], string='Onboarding Status', default='draft', tracking=True)
    onboarding_date = fields.Date(string='Date of Onboarding', tracking=True)
    onboarding_officer_id = fields.Many2one(
        'res.users', string='Onboarding Officer', tracking=True)
    final_onboarding_approval_id = fields.Many2one(
        'res.users', string='Final Onboarding Approved By', tracking=True)
    final_onboarding_approval_date = fields.Date(
        string='Final Onboarding Approval Date', tracking=True)
    employee_declaration_date = fields.Date(string='Employee Declaration Date', tracking=True)

    # ── One2many Relations ────────────────────────────────────────────────────
    statutory_ids = fields.One2many(
        'hr.employee.statutory', 'employee_id', string='Statutory & ID Numbers')
    bank_detail_ids = fields.One2many(
        'hr.employee.bank', 'employee_id', string='Bank Account Details')
    education_ids = fields.One2many(
        'hr.employee.education', 'employee_id', string='Educational Background')
    professional_qual_ids = fields.One2many(
        'hr.employee.professional.qual', 'employee_id',
        string='Professional Qualifications & Memberships')
    work_experience_ids = fields.One2many(
        'hr.employee.work.experience', 'employee_id', string='Previous Work Experience')
    kin_ids = fields.One2many(
        'hr.employee.kin', 'employee_id', string='Next of Kin')
    dependant_ids = fields.One2many(
        'hr.employee.dependant', 'employee_id', string='Spouse & Dependants')
    emergency_contact_ids = fields.One2many(
        'hr.employee.emergency', 'employee_id', string='Emergency Contacts')
    reference_ids = fields.One2many(
        'hr.employee.reference', 'employee_id', string='Personal & Professional References')
    medical_id = fields.One2many(
        'hr.employee.medical', 'employee_id', string='Medical Information')
    guarantor_ids = fields.One2many(
        'hr.employee.guarantor', 'employee_id', string='Guarantors')
    onboarding_document_ids = fields.One2many(
        'hr.onboarding.document', 'employee_id', string='Onboarding Document Checklist')
    offboarding_ids = fields.One2many(
        'hr.offboarding.record', 'employee_id', string='Offboarding Records')

    # ── Computed: active offboarding record ──────────────────────────────────
    offboarding_count = fields.Integer(
        string='Offboarding Count', compute='_compute_offboarding_count')
    active_offboarding_id = fields.Many2one(
        'hr.offboarding.record', string='Active Offboarding',
        compute='_compute_offboarding_count')

    @api.depends('offboarding_ids', 'offboarding_ids.state')
    def _compute_offboarding_count(self):
        for emp in self:
            emp.offboarding_count = len(emp.offboarding_ids)
            active = emp.offboarding_ids.filtered(
                lambda r: r.state not in ('completed', 'cancelled'))
            emp.active_offboarding_id = active[:1]

    # ── Validation ────────────────────────────────────────────────────────────
    @api.constrains('reference_ids')
    def _check_references(self):
        for emp in self:
            if emp.reference_ids and len(emp.reference_ids) < 2:
                # Soft warning via chatter, not hard block at model level
                # Hard constraint applied only on onboarding approval action
                pass

    @api.constrains('guarantor_ids')
    def _check_guarantors(self):
        for emp in self:
            if emp.guarantor_ids and len(emp.guarantor_ids) < 2:
                pass

    def action_approve_onboarding(self):
        """HR action: approve the onboarding record after document verification."""
        for emp in self:
            if not emp.data_consent:
                raise ValidationError(
                    'Employee data protection consent must be recorded before approving onboarding.')
            if len(emp.reference_ids) < 2:
                raise ValidationError(
                    'At least two professional references are required before approving onboarding.')
            if len(emp.guarantor_ids) < 2:
                raise ValidationError(
                    'At least two guarantors are required before approving onboarding.')
            emp.onboarding_status = 'approved'
            emp.final_onboarding_approval_id = self.env.user
            emp.final_onboarding_approval_date = fields.Date.today()
            emp.message_post(body='Onboarding approved by %s.' % self.env.user.name)

    def action_view_offboarding(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Offboarding Records',
            'res_model': 'hr.offboarding.record',
            'view_mode': 'list,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {'default_employee_id': self.id},
        }

    def action_initiate_offboarding(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Initiate Offboarding',
            'res_model': 'hr.offboarding.record',
            'view_mode': 'form',
            'context': {'default_employee_id': self.id},
        }
