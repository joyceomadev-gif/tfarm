from datetime import date, timedelta

from .common import HrStaffCase


class TestClearanceEscalation(HrStaffCase):
    """T-06 / OFF-21: overdue clearances produce a reminder and an escalation."""

    def test_backdated_clearance_creates_escalation(self):
        record = self._new_offboarding().with_user(self.hr_manager)
        record.action_initiate()
        line = record.dept_clearance_ids.filtered(
            lambda l: l.department_name == 'Finance / Accounts')
        line.write({
            'deadline_date': date.today() - timedelta(days=40),
            'dept_head_id': self.department_head.id,
        })
        self.env['hr.offboarding.dept.clearance'].cron_escalate_overdue_clearances()
        activities = self.env['mail.activity'].search([
            ('res_model', '=', 'hr.offboarding.record'),
            ('res_id', '=', record.id),
        ])
        self.assertTrue(activities)
        self.assertTrue(line.message_ids)
        self.assertTrue(any('Overdue' in (message.subject or '')
                            for message in line.message_ids))

    def test_cleared_line_is_not_escalated(self):
        record = self._new_offboarding().with_user(self.hr_manager)
        record.action_initiate()
        line = record.dept_clearance_ids.filtered(
            lambda l: l.department_name == 'Finance / Accounts')
        line.write({'deadline_date': date.today() - timedelta(days=40)})
        self.env['hr.offboarding.dept.clearance'].cron_escalate_overdue_clearances()
        before = len(self.env['mail.activity'].search([
            ('res_model', '=', 'hr.offboarding.dept.clearance'),
            ('res_id', '=', line.id),
        ]))
        line.sudo().write({'clearance_status': 'cleared', 'dept_head_approved': True})
        self.env['hr.offboarding.dept.clearance'].cron_escalate_overdue_clearances()
        after = len(self.env['mail.activity'].search([
            ('res_model', '=', 'hr.offboarding.dept.clearance'),
            ('res_id', '=', line.id),
        ]))
        self.assertEqual(before, after)

    def test_stage_entry_schedules_activity_for_responsible_officer(self):
        record = self._new_offboarding().with_user(self.hr_manager)
        record.action_initiate()
        line = record.dept_clearance_ids.filtered(
            lambda l: l.department_name == 'IT')
        line.write({'responsible_officer_id': self.finance_officer.id})
        record.write({'hr_notice_confirmed': True})
        record.action_to_hr_review()
        record.action_to_handover()
        record.action_to_asset_recovery()
        record.action_to_it_clearance()
        record.action_to_dept_clearance()
        activities = self.env['mail.activity'].search([
            ('res_model', '=', 'hr.offboarding.record'),
            ('res_id', '=', record.id),
            ('user_id', '=', self.finance_officer.id),
            ('summary', 'ilike', 'Department Clearance: IT'),
        ])
        self.assertTrue(activities)