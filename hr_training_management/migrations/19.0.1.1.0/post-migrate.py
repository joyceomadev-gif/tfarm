# -*- coding: utf-8 -*-
"""Data migrations for the 19.0.1.1.0 release of hr_training_management.

Nominations created before the validation timing rules get a validation due
date at the end of their evaluation year (TRN-07).
"""
from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    nominations = env['hr.training.nomination'].search([
        ('validation_due_date', '=', False),
    ])
    for nomination in nominations:
        due_date = nomination._default_validation_due_date(
            nomination.cycle_id, nomination.date_of_recommendation)
        nomination.write({'validation_due_date': due_date})
