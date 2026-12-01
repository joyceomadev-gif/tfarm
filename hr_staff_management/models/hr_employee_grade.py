from odoo import models, fields


class HrEmployeeGrade(models.Model):
    """
    Employee Grade catalogue.
    Configurable grade structure used across HR, training, and compensation.
    """
    _name = 'hr.employee.grade'
    _description = 'Employee Grade'
    _order = 'sequence, name'

    name = fields.Char(string='Grade Name', required=True)
    code = fields.Char(string='Grade Code')
    sequence = fields.Integer(string='Sequence', default=10)
    salary_range_min = fields.Float(string='Minimum Salary')
    salary_range_max = fields.Float(string='Maximum Salary')
    description = fields.Text(string='Description / Level Criteria')

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.name} ({rec.code})" if rec.code else rec.name
