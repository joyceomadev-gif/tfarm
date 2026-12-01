# -*- coding: utf-8 -*-
"""Data migrations for the 19.0.1.1.0 release of hr_background_screening.

Users that already belong to the screening groups get an explicit
role-assignment record, so access is administered through the record from now
on (BGC-10 / DECISION 2).
"""
from odoo import api, SUPERUSER_ID


def migrate(cr, version):
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    Assignment = env['hr.screening.role.assignment']

    officer_group = env.ref(
        'hr_background_screening.group_screening_officer', raise_if_not_found=False)
    md_group = env.ref(
        'hr_background_screening.group_screening_md', raise_if_not_found=False)
    if not officer_group:
        return

    officer_users = officer_group.user_ids - (md_group.user_ids if md_group else env['res.users'])
    for user in officer_users:
        if not Assignment.search([('user_id', '=', user.id), ('role', '=', 'officer')]):
            Assignment.create({'user_id': user.id, 'role': 'officer'})

    if md_group:
        for user in md_group.user_ids:
            if not Assignment.search([('user_id', '=', user.id), ('role', '=', 'md')]):
                Assignment.create({'user_id': user.id, 'role': 'md'})
