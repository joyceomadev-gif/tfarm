from odoo import models, fields, api
from odoo.exceptions import ValidationError, AccessError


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

    has_children = fields.Selection([
        ('yes', 'Yes'),
        ('no', 'No'),
    ], string='Has Children?', default='no', tracking=True)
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
    employee_record_status = fields.Selection([
        ('active', 'Active'),
        ('exiting', 'Exiting'),
        ('exited', 'Exited'),
    ], string='Employee Record Status', default='active', tracking=True)
    employee_id_number = fields.Char(string='Staff / Employee ID', tracking=True)
    grade_id = fields.Many2one('hr.employee.grade', string='Grade', tracking=True)
    date_of_first_appointment = fields.Date(string='Date of First Appointment', tracking=True)
    work_location_duty_station = fields.Char(string='Work Location / Duty Station', tracking=True)
    work_location_id = fields.Many2one('hr.work.location', string='Work Location', tracking=True)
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

    # Appointment History
    appointment_ids = fields.One2many(
        'hr.employee.appointment', 'employee_id', string='Appointment History')
    appointment_id = fields.Many2one(
        'hr.employee.appointment', string='Current Appointment',
        compute='_compute_current_appointment', store=True)

    @api.depends('appointment_ids.is_current')
    def _compute_current_appointment(self):
        for emp in self:
            emp.appointment_id = emp.appointment_ids.filtered('is_current')[:1]

    # ── Section O: Onboarding Status & Sign-Offs ──────────────────────────────
    data_consent = fields.Boolean(
        string='Personal Data Protection Consent Given',
        default=False,
        tracking=True,
        help='Employee has consented to data collection and processing per NDPR.'
    )
    consent_notice_text = fields.Text(
        string='Data Protection Notice Text',
        default='In accordance with the Nigeria Data Protection Regulation (NDPR), your personal data is collected solely for employment, statutory, and operational purposes.')
    consent_date = fields.Date(string='Consent Date', default=fields.Date.today, tracking=True)
    consent_recorded_by_id = fields.Many2one(
        'res.users', string='Consent Recorded By', tracking=True)
    consent_notice_version = fields.Char(
        string='Consent Notice Version', default='NDPR-2026-v1', tracking=True)
    consent_purpose = fields.Char(
        string='Processing Purpose',
        default='Employment administration, payroll, statutory remittances, and workplace safety.',
        tracking=True)
    data_retention_period = fields.Char(
        string='Data Retention Period',
        default='Duration of employment plus 6 years after exit per statutory requirements.',
        tracking=True)

    declaration_text = fields.Text(
        string='Employee Declaration Statement',
        default='I hereby declare that the particulars furnished by me are true, correct, and complete to the best of my knowledge.')
    declarant_name = fields.Char(string='Declarant Name')
    employee_declaration_signature = fields.Binary(string='Employee Declaration Signature')
    employee_declaration_date = fields.Date(string='Employee Declaration Date', tracking=True)

    onboarding_status = fields.Selection([
        ('draft', 'Not Started'),
        ('submitted', 'Submitted for Review'),
        ('under_review', 'Under HR Review'),
        ('verified', 'Documents Verified'),
        ('approved', 'Approved'),
    ], string='Onboarding Status', default='draft', tracking=True)
    onboarding_date = fields.Date(string='Date of Onboarding', tracking=True)
    onboarding_officer_id = fields.Many2one(
        'res.users', string='Onboarding Officer', tracking=True)
    hr_officer_designation = fields.Char(string='HR Officer Designation')
    hr_officer_signoff = fields.Binary(string='HR Officer Sign-Off')
    hr_officer_signoff_date = fields.Date(string='HR Officer Sign-Off Date')

    reporting_manager_signoff = fields.Binary(string='Reporting Manager Sign-Off')
    reporting_manager_signoff_date = fields.Date(string='Reporting Manager Sign-Off Date')

    final_onboarding_approval_id = fields.Many2one(
        'res.users', string='Final Onboarding Approved By', tracking=True)
    final_onboarding_approval_date = fields.Date(
        string='Final Onboarding Approval Date', tracking=True)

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

    # ── Name composition & constraints ───────────────────────────────────────
    @api.onchange('surname', 'first_name', 'other_names')
    def _onchange_name_parts(self):
        parts = [p for p in [self.surname, self.first_name, self.other_names] if p]
        if parts:
            self.name = ' '.join(parts)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('name'):
                parts = [p for p in [vals.get('surname'), vals.get('first_name'), vals.get('other_names')] if p]
                if parts:
                    vals['name'] = ' '.join(parts)
        employees = super().create(vals_list)
        for emp in employees:
            # DECISION 9: Migrate initial employment data as first appointment if not created
            if not emp.appointment_ids and (emp.job_id or emp.department_id):
                self.env['hr.employee.appointment'].sudo().create({
                    'employee_id': emp.id,
                    'job_id': emp.job_id.id if emp.job_id else False,
                    'department_id': emp.department_id.id if emp.department_id else False,
                    'manager_id': emp.parent_id.id if emp.parent_id else False,
                    'grade_id': emp.grade_id.id if emp.grade_id else False,
                    'duty_station': emp.work_location_duty_station,
                    'work_location_id': emp.work_location_id.id if emp.work_location_id else False,
                    'employment_type': emp.employment_type or 'permanent',
                    'start_date': emp.date_of_first_appointment or fields.Date.today(),
                    'confirmation_date': emp.date_of_confirmation,
                    'appointment_type': 'initial',
                    'is_current': True,
                })
        return employees

    def write(self, vals):
        if ('onboarding_status' in vals and not self.env.su
                and not self.env.user.has_group('hr.group_hr_manager')):
            raise AccessError("Only HR Managers can change the Onboarding Status.")
        res = super().write(vals)
        if any(f in vals for f in ('surname', 'first_name', 'other_names')) and 'name' not in vals:
            for emp in self:
                parts = [p for p in [emp.surname, emp.first_name, emp.other_names] if p]
                if parts:
                    composed = ' '.join(parts)
                    if emp.name != composed:
                        super(HrEmployeeExtended, emp).write({'name': composed})
        return res

    def action_split_name(self):
        """Server action / button to split full name into surname, first_name, other_names."""
        for emp in self:
            if emp.name and not (emp.surname or emp.first_name):
                parts = emp.name.strip().split()
                if len(parts) == 1:
                    emp.surname = parts[0]
                elif len(parts) == 2:
                    emp.first_name = parts[0]
                    emp.surname = parts[1]
                else:
                    emp.first_name = parts[0]
                    emp.other_names = ' '.join(parts[1:-1])
                    emp.surname = parts[-1]

    @api.constrains('number_of_children', 'dependant_ids', 'has_children')
    def _check_number_of_children(self):
        for emp in self:
            child_rows = len(emp.dependant_ids.filtered(lambda d: d.relationship == 'child'))
            if not emp.has_children and emp.number_of_children > 0:
                raise ValidationError("Number of Children cannot be greater than 0 when 'Has Children' is set to No.")
            if emp.number_of_children > 0 and child_rows != emp.number_of_children:
                raise ValidationError(
                    f"Number of Children ({emp.number_of_children}) does not match the count of child dependant records ({child_rows}). "
                    "Please list all children in the Spouse & Dependants table.")
            if emp.number_of_children == 0 and child_rows > 0:
                raise ValidationError(
                    f"Number of Children is 0, but {child_rows} child record(s) exist in the Spouse & Dependants table.")

    # ── Onboarding Workflow Actions ──────────────────────────────────────────
    def action_start_onboarding(self):
        """Seed 10 default onboarding checklist documents."""
        for emp in self:
            emp._seed_default_onboarding_documents()
            if emp.onboarding_status == 'draft':
                emp.sudo().write({'onboarding_status': 'submitted'})
            emp.write({'onboarding_date': fields.Date.today()})

    def _seed_default_onboarding_documents(self):
        default_docs = [
            'passport_photo', 'cv', 'educational_cert', 'professional_cert',
            'birth_certificate', 'means_of_id', 'previous_employment',
            'guarantor_form', 'medical_report', 'other'
        ]
        existing = self.sudo().onboarding_document_ids.mapped('document_type')
        vals_list = []
        for seq, doc in enumerate(default_docs, start=1):
            if doc not in existing:
                vals_list.append({
                    'employee_id': self.id,
                    'document_type': doc,
                    'sequence': seq * 10,
                    'status': 'not_submitted',
                })
        if vals_list:
            self.env['hr.onboarding.document'].sudo().create(vals_list)

    def action_hr_officer_signoff(self):
        """Sign-off step 1: HR Officer reviews documents."""
        for emp in self:
            emp.write({
                'hr_officer_signoff_date': fields.Date.today(),
                'onboarding_officer_id': self.env.user.id,
            })
            emp.sudo().write({'onboarding_status': 'under_review'})
            emp.message_post(body=f"HR Officer sign-off recorded by {self.env.user.name}.")

    def action_manager_signoff(self):
        """Sign-off step 2: Reporting Manager reviews."""
        for emp in self:
            if not emp.hr_officer_signoff_date:
                raise ValidationError("HR Officer must sign off before Reporting Manager can sign off.")
            emp.sudo().write({
                'reporting_manager_signoff_date': fields.Date.today(),
                'onboarding_status': 'verified',
            })
            emp.sudo().message_post(
                body=f"Reporting Manager sign-off recorded by {self.env.user.name}.")

    def action_approve_onboarding(self):
        """Sign-off step 3: Final HR Manager approval after document verification."""
        for emp in self:
            if not self.env.user.has_group('hr.group_hr_manager'):
                raise AccessError("Only HR Managers can grant final onboarding approval.")
            if not emp.hr_officer_signoff_date or not emp.reporting_manager_signoff_date:
                raise ValidationError("HR Officer and Reporting Manager sign-offs are required before final approval.")
            if not emp.data_consent:
                raise ValidationError(
                    'Employee data protection consent must be recorded before approving onboarding.')
            if len(emp.reference_ids) < 2:
                raise ValidationError(
                    'At least two professional references are required before approving onboarding.')
            if len(emp.guarantor_ids) < 2:
                raise ValidationError(
                    'At least two guarantors are required before approving onboarding.')

            # Check mandatory checklist documents: cannot approve if all are not_submitted or unverified
            if not emp.onboarding_document_ids:
                raise ValidationError('Onboarding document checklist is empty. Documents must be verified before approval.')
            unverified = emp.onboarding_document_ids.filtered(
                lambda d: d.status not in ('verified', 'not_applicable')
            )
            if unverified:
                raise ValidationError(
                    f'Cannot approve onboarding: {len(unverified)} document(s) are not verified. '
                    'All required documents must be verified or marked Not Applicable.')

            emp.sudo().write({'onboarding_status': 'approved'})
            emp.final_onboarding_approval_id = self.env.user
            emp.final_onboarding_approval_date = fields.Date.today()
            emp.message_post(body=f'Final onboarding approval granted by {self.env.user.name}.')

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
