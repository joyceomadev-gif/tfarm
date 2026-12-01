from odoo import models, fields, api
from odoo.exceptions import ValidationError, AccessError


class HrScreeningRoleAssignment(models.Model):
    """
    Role Assignment model in HR Admin area.
    Controls assignment of Authorized Screening Officer and Managing Director roles.
    BGC-10 & DECISION 2.
    """
    _name = 'hr.screening.role.assignment'
    _description = 'HR Screening Role Assignment'
    _inherit = ['mail.thread']
    _rec_name = 'display_name'

    user_id = fields.Many2one(
        'res.users', string='Authorized User', required=True, tracking=True)
    role = fields.Selection([
        ('officer', 'Authorized Screening Officer'),
        ('md', 'Managing Director'),
    ], string='Screening Role', required=True, default='officer', tracking=True)
    assigned_by_id = fields.Many2one(
        'res.users', string='Assigned By', default=lambda self: self.env.user,
        readonly=True, tracking=True)
    assignment_date = fields.Date(
        string='Assignment Date', default=fields.Date.today, required=True, tracking=True)
    expiry_date = fields.Date(string='Expiry Date', tracking=True)
    active = fields.Boolean(string='Active', default=True, tracking=True)
    notes = fields.Text(string='Authorization Notes / Delegation Reference')

    def _compute_display_name(self):
        for rec in self:
            role_label = dict(self._fields['role'].selection).get(rec.role, '')
            rec.display_name = f"{rec.user_id.name or ''} - {role_label}"

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._sync_security_groups()
        return records

    def write(self, vals):
        res = super().write(vals)
        self._sync_security_groups()
        return res

    def unlink(self):
        users_roles = [(rec.user_id, rec.role) for rec in self]
        res = super().unlink()
        officer_group = self.env.ref('hr_background_screening.group_screening_officer', raise_if_not_found=False)
        md_group = self.env.ref('hr_background_screening.group_screening_md', raise_if_not_found=False)
        for user, role in users_roles:
            active_assignments = self.search([('user_id', '=', user.id), ('active', '=', True)])
            if not active_assignments.filtered(lambda a: a.role == 'md') and md_group:
                user.sudo().write({'group_ids': [(3, md_group.id)]})
            if not active_assignments and officer_group:
                user.sudo().write({'group_ids': [(3, officer_group.id)]})
        return res

    def _sync_security_groups(self):
        officer_group = self.env.ref('hr_background_screening.group_screening_officer', raise_if_not_found=False)
        md_group = self.env.ref('hr_background_screening.group_screening_md', raise_if_not_found=False)
        if not officer_group or not md_group:
            return
        today = fields.Date.today()
        for rec in self:
            is_valid = rec.active and (not rec.expiry_date or rec.expiry_date >= today)
            if is_valid:
                if rec.role == 'officer':
                    rec.user_id.sudo().write({'group_ids': [(4, officer_group.id)]})
                elif rec.role == 'md':
                    rec.user_id.sudo().write({'group_ids': [(4, officer_group.id), (4, md_group.id)]})
            else:
                other = self.search([('user_id', '=', rec.user_id.id), ('active', '=', True), ('id', '!=', rec.id)])
                if not other.filtered(lambda a: a.role == 'md'):
                    rec.user_id.sudo().write({'group_ids': [(3, md_group.id)]})
                if not other:
                    rec.user_id.sudo().write({'group_ids': [(3, officer_group.id)]})
