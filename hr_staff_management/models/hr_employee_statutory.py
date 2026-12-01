import re
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HrEmployeeStatutory(models.Model):
    """
    Section C: Statutory and Identification Information.
    Sensitive fields are masked in the UI via widget='password' or compute.
    """
    _name = 'hr.employee.statutory'
    _description = 'Employee Statutory & Identification Numbers'
    _rec_name = 'employee_id'

    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, ondelete='cascade')

    # NIN — displayed masked
    nin = fields.Char(string='National Identification Number (NIN)')
    nin_masked = fields.Char(
        string='NIN (Masked)', compute='_compute_masked_fields', store=False)

    # BVN — displayed masked
    bvn = fields.Char(string='Bank Verification Number (BVN)')
    bvn_masked = fields.Char(
        string='BVN (Masked)', compute='_compute_masked_fields', store=False)

    # TIN
    tin = fields.Char(string='Tax Identification Number (TIN)')
    tin_masked = fields.Char(
        string='TIN (Masked)', compute='_compute_masked_fields', store=False)
    tax_state = fields.Char(string='Tax State')

    # Pension
    rsa_pin = fields.Char(string='Retirement Savings Account (RSA) PIN')
    pfa = fields.Char(string='Pension Fund Administrator (PFA)')

    # Passports / Licence
    passport_number = fields.Char(string='International Passport Number')
    passport_expiry = fields.Date(string='Passport Expiry Date')
    drivers_licence = fields.Char(string="Driver's Licence Number")
    drivers_licence_expiry = fields.Date(string="Driver's Licence Expiry")
    other_id_number = fields.Char(string='Other Relevant Identification Number')
    other_id_description = fields.Char(string='Description of Other ID')

    def _mask(self, value):
        """Return last 4 chars visible, rest masked with *"""
        if not value:
            return ''
        value = str(value).strip()
        if len(value) <= 4:
            return '*' * len(value)
        return '*' * (len(value) - 4) + value[-4:]

    def _compute_masked_fields(self):
        for rec in self:
            rec.nin_masked = self._mask(rec.nin)
            rec.bvn_masked = self._mask(rec.bvn)
            rec.tin_masked = self._mask(rec.tin)

    @api.constrains('nin')
    def _check_nin(self):
        for rec in self:
            if rec.nin and not re.match(r'^\d{11}$', str(rec.nin).strip()):
                raise ValidationError("National Identification Number (NIN) must be exactly 11 digits.")

    @api.constrains('bvn')
    def _check_bvn(self):
        for rec in self:
            if rec.bvn and not re.match(r'^\d{11}$', str(rec.bvn).strip()):
                raise ValidationError("Bank Verification Number (BVN) must be exactly 11 digits.")
