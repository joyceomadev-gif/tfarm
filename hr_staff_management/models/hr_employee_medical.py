from odoo import models, fields


class HrEmployeeMedical(models.Model):
    """
    Section L: Medical Information.
    Access restricted to HR Manager group via ir.rule (see security xml).
    """
    _name = 'hr.employee.medical'
    _description = 'Employee Medical Information'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')
    blood_group = fields.Selection([
        ('A+', 'A+'), ('A-', 'A-'),
        ('B+', 'B+'), ('B-', 'B-'),
        ('AB+', 'AB+'), ('AB-', 'AB-'),
        ('O+', 'O+'), ('O-', 'O-'),
    ], string='Blood Group')
    genotype = fields.Selection([
        ('AA', 'AA'), ('AS', 'AS'), ('SS', 'SS'),
        ('AC', 'AC'), ('SC', 'SC'), ('CC', 'CC'),
    ], string='Genotype')
    known_allergies = fields.Text(
        string='Known Allergies (Food, Drugs and Others)')
    chronic_conditions = fields.Text(
        string='Existing Chronic Medical Conditions')
    family_physician = fields.Char(
        string="Family Physician's Name (if applicable)")
    physician_phone = fields.Char(string="Family Physician's Phone Number")
    preferred_hospital = fields.Char(
        string='Preferred Hospital / Medical Facility')
    fitness_to_work = fields.Selection([
        ('fit', 'Fit to Work'),
        ('restricted', 'Fit with Restrictions'),
        ('unfit', 'Unfit to Work'),
        ('pending', 'Pending Assessment'),
    ], string='Fitness to Work Status', default='pending')
    medical_certificate_attachment = fields.Many2many(
        'ir.attachment',
        'hr_employee_medical_attachment_rel',
        'medical_id', 'attachment_id',
        string='Medical Certificates / Reports')
