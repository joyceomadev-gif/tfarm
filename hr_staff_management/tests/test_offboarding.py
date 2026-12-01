from datetime import date, timedelta

from odoo.exceptions import ValidationError

from .common import HrStaffCase


class TestOffboardingFlow(HrStaffCase):
    """WP1 / WP9: closure gates, catalogue seeding and final certification."""

    def test_catalogue_seeds_checklists_on_initiation(self):
        record = self._new_offboarding().with_user(self.hr_manager)
        record.action_initiate()
        self.assertEqual(len(record.handover_ids), 10)
        self.assertIn('Comprehensive Handover Report / Briefing Note',
                      record.handover_ids.mapped('item_description'))
        self.assertTrue(record.asset_ids)
        self.assertTrue(record.it_access_ids)
        self.assertEqual(len(record.dept_clearance_ids), 8)
        self.assertEqual(len(record.exit_document_ids), 3)
        self.assertEqual(
            set(record.exit_document_ids.mapped('document_title')),
            {'Certificate of Service', 'Asset Return Form', 'Final Settlement Statement'})

    def test_all_not_applicable_close_is_allowed(self):
        record = self._walk_to(self._new_offboarding(), 'documentation')
        self._clear_everything(record)
        record.action_complete()
        self.assertEqual(record.state, 'completed')
        self.assertEqual(record.exit_clearance_status, 'cleared')

    def test_open_exception_created_after_documentation_blocks(self):
        record = self._walk_to(self._new_offboarding(), 'documentation')
        self._clear_everything(record)
        self.env['hr.offboarding.exception'].create({
            'offboarding_id': record.id,
            'department_raising': 'Finance / Accounts',
            'description': 'Unretired imprest',
        })
        with self.assertRaises(ValidationError):
            record.action_complete()
        self.assertEqual(record.state, 'documentation')
        self.assertEqual(record.outstanding_exceptions_count, 1)

    def test_waived_exception_allows_completion(self):
        record = self._walk_to(self._new_offboarding(), 'documentation')
        self._clear_everything(record)
        exception = self.env['hr.offboarding.exception'].create({
            'offboarding_id': record.id,
            'department_raising': 'Finance / Accounts',
            'description': 'Unretired imprest',
        })
        exception.with_user(self.hr_manager).action_grant_waiver()
        self.assertTrue(exception.waiver_approved_by)
        record.action_complete()
        self.assertEqual(record.state, 'completed')
        self.assertEqual(record.exit_clearance_status, 'cleared_with_exceptions')

    def test_completion_sets_exited_and_archives(self):
        record = self._walk_to(self._new_offboarding(), 'documentation')
        self._clear_everything(record)
        record.action_complete()
        self.assertEqual(record.employee_id.employee_record_status, 'exited')
        self.assertFalse(record.employee_id.active)
        self.assertEqual(record.completed_by_id, self.hr_manager)
        self.assertEqual(record.final_approval_date, date.today())
        self.assertTrue(record.system_closure_date)
        self.assertEqual(record.signoff_hr_manager_by, self.hr_manager)

    def test_initiation_marks_employee_exiting(self):
        record = self._new_offboarding().with_user(self.hr_manager)
        record.action_initiate()
        self.assertEqual(record.employee_id.employee_record_status, 'exiting')

    def test_it_clearance_can_start_from_handover(self):
        record = self._new_offboarding().with_user(self.hr_manager)
        record.action_initiate()
        record.write({'hr_notice_confirmed': True})
        record.action_to_hr_review()
        record.action_to_handover()
        record.action_to_it_clearance()
        self.assertEqual(record.state, 'it_clearance')

    def test_completion_blocked_when_it_access_still_active(self):
        record = self._walk_to(self._new_offboarding(), 'documentation')
        for line in record.dept_clearance_ids:
            line.action_not_applicable()
        with self.assertRaises(ValidationError):
            record.action_complete()

    def test_late_it_revocation_requires_exception(self):
        record = self._walk_to(self._new_offboarding(), 'it_clearance')
        line = record.it_access_ids[0]
        line.revocation_datetime = '2027-01-10 09:00:00'
        with self.assertRaises(ValidationError):
            line.write({'revocation_status': 'revoked'})


class TestSettlement(HrStaffCase):
    """T-07 / WP3: totals, 30-day target, overdue flag and tracking."""

    def _record_with_summary(self):
        record = self._new_offboarding().with_user(self.hr_manager)
        record.action_initiate()
        record._ensure_settlement_summary()
        return record, record.settlement_summary_id

    def test_totals_and_net(self):
        record, summary = self._record_with_summary()
        self.env['hr.offboarding.settlement'].create({
            'offboarding_id': record.id,
            'settlement_type': 'entitlement',
            'description': 'Leave encashment',
            'amount': 1000.0,
        })
        self.env['hr.offboarding.settlement'].create({
            'offboarding_id': record.id,
            'settlement_type': 'recovery',
            'description': 'Staff loan',
            'amount': 250.0,
        })
        self.assertEqual(summary.total_gross_entitlements, 1000.0)
        self.assertEqual(summary.total_recoveries, 250.0)
        self.assertEqual(summary.net_settlement_amount, 750.0)

    def test_due_date_is_thirty_days_from_notice(self):
        record = self._new_offboarding(exit_notice_date=date(2026, 3, 1))
        self.assertEqual(record.settlement_due_date, date(2026, 3, 31))

    def test_overdue_flag_turns_on(self):
        record = self._new_offboarding(exit_notice_date=date.today() - timedelta(days=45))
        self.assertTrue(record.is_settlement_overdue)
        fresh = self._new_offboarding(exit_notice_date=date.today())
        self.assertFalse(fresh.is_settlement_overdue)

    def test_amount_change_is_tracked(self):
        record, summary = self._record_with_summary()
        line = self.env['hr.offboarding.settlement'].create({
            'offboarding_id': record.id,
            'settlement_type': 'entitlement',
            'description': 'Gratuity',
            'amount': 100.0,
        })
        # A record created and written inside one transaction keeps the
        # "discard" marker that create() sets; drop it so this write tracks
        # exactly as it would in a separate request.
        self.env.cr.precommit.data.pop('mail.tracking.hr.offboarding.settlement', None)
        line.write({'amount': 200.0})
        # Odoo 19 flushes tracking through the precommit hooks.
        self.env.flush_all()
        self.env.cr.precommit.run()
        line.invalidate_recordset(['message_ids'])
        tracked_fields = line.message_ids.mapped('tracking_value_ids.field_id.name')
        self.assertIn('amount', tracked_fields)
        status_messages = line.message_ids.filtered(
            lambda m: 'status' in m.tracking_value_ids.field_id.mapped('name'))
        self.env.cr.precommit.data.pop('mail.tracking.hr.offboarding.settlement', None)
        line.write({'status': 'recovered'})
        self.env.flush_all()
        self.env.cr.precommit.run()
        line.invalidate_recordset(['message_ids'])
        self.assertTrue(
            line.message_ids.filtered(
                lambda m: 'status' in m.tracking_value_ids.field_id.mapped('name'))
            - status_messages)
        self.assertEqual(summary.net_settlement_amount, 200.0)

    def test_completion_blocked_without_finance_approval(self):
        record = self._walk_to(self._new_offboarding(), 'documentation')
        self._clear_everything(record)
        self.env['hr.offboarding.settlement'].create({
            'offboarding_id': record.id,
            'settlement_type': 'entitlement',
            'description': 'Leave encashment',
            'amount': 500.0,
        })
        with self.assertRaises(ValidationError):
            record.action_complete()
        record.settlement_summary_id.with_user(self.finance_manager).action_finance_manager_approve()
        record.action_complete()
        self.assertEqual(record.state, 'completed')

    def test_line_requires_monetary_classification_and_status(self):
        record, _summary = self._record_with_summary()
        line = self.env['hr.offboarding.settlement'].create({
            'offboarding_id': record.id,
            'settlement_type': 'entitlement',
            'description': 'Gratuity',
            'amount': 10.0,
        })
        self.assertEqual(line.monetary_type, 'monetary')
        self.assertEqual(line.status, 'pending')
        self.assertTrue(line.date_identified)