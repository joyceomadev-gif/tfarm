from datetime import timedelta

from odoo import fields
from odoo.exceptions import AccessError

from .common import HrStaffCase


class TestOffboardingStageGuard(HrStaffCase):
    """The stage may only move through the workflow actions (WP1/WP2)."""

    def test_officer_cannot_write_stage_directly(self):
        record = self._new_offboarding()
        with self.assertRaises(AccessError):
            record.with_user(self.hr_officer).write({'state': 'initiated'})

    def test_hr_manager_cannot_write_stage_directly(self):
        # Even an approver must go through the action, so the closure gates run.
        record = self._new_offboarding()
        with self.assertRaises(AccessError):
            record.with_user(self.hr_manager).write({'state': 'completed'})

    def test_cannot_create_record_in_a_later_stage(self):
        with self.assertRaises(AccessError):
            self.env['hr.offboarding.record'].with_user(self.hr_manager).create({
                'employee_id': self.employee.id,
                'exit_type': 'resignation',
                'exit_initiation_date': fields.Date.today(),
                'state': 'completed',
            })

    def test_action_still_moves_the_stage(self):
        record = self._new_offboarding()
        record.with_user(self.hr_manager).action_initiate()
        self.assertEqual(record.state, 'initiated')


class TestClearanceFieldGuard(HrStaffCase):
    """Clearing stays an action, so it can never double as head approval."""

    def _line(self):
        record = self._walk_to(self._new_offboarding(), 'it_clearance')
        line = record.dept_clearance_ids[:1]
        line.sudo().write({'responsible_officer_id': self.hr_officer.id})
        return line

    def test_assigned_officer_cannot_write_status_directly(self):
        line = self._line()
        with self.assertRaises(AccessError):
            line.with_user(self.hr_officer).write({'clearance_status': 'cleared'})

    def test_assigned_officer_clears_through_the_action(self):
        line = self._line()
        line.with_user(self.hr_officer).action_clear()
        self.assertEqual(line.clearance_status, 'cleared')

    def test_head_approval_cannot_be_written_directly(self):
        line = self._line()
        with self.assertRaises(AccessError):
            line.with_user(self.hr_manager).write({'dept_head_approved': True})


class TestSettlementApprovalGuard(HrStaffCase):
    def test_approval_fields_cannot_be_written_directly(self):
        record = self._walk_to(self._new_offboarding(), 'exit_interview')
        summary = record.settlement_summary_id
        with self.assertRaises(AccessError):
            summary.with_user(self.finance_manager).write({
                'finance_manager_id': self.finance_manager.id,
            })

    def test_approval_action_records_the_manager(self):
        record = self._walk_to(self._new_offboarding(), 'exit_interview')
        summary = record.settlement_summary_id
        summary.with_user(self.finance_manager).action_finance_manager_approve()
        self.assertEqual(summary.finance_manager_id, self.finance_manager)
        self.assertTrue(summary.approval_date)


class TestOffboardingSignatureFields(HrStaffCase):
    """Every signature, Section B field and the nine sign-offs must save."""

    def test_section_b_fields_save_and_notice_expiry_is_computed(self):
        record = self._new_offboarding()
        attachment = self.env['ir.attachment'].with_user(self.hr_manager).create({
            'name': 'resignation-notice.pdf',
            'datas': b'bm90aWNl',
        })
        record.with_user(self.hr_manager).write({
            'notice_period_applicable': 30,
            'leave_days_to_be_paid': 12.5,
            'notice_supporting_document_ids': [(6, 0, attachment.ids)],
        })
        self.assertEqual(record.leave_days_to_be_paid, 12.5)
        self.assertEqual(record.notice_supporting_document_ids, attachment)
        self.assertEqual(
            record.notice_expiry_date,
            fields.Date.to_date(record.exit_notice_date) + timedelta(days=30),
        )

    def test_nine_signoffs_save(self):
        record = self._new_offboarding()
        roles = [
            'handover', 'assets', 'it', 'dept_officer', 'dept_head',
            'exit_interview', 'finance_officer', 'finance_manager', 'hr_manager',
        ]
        vals = {}
        for role in roles:
            vals['signoff_%s_signature' % role] = b'c2lnbmF0dXJl'
            vals['signoff_%s_date' % role] = fields.Date.today()
        record.with_user(self.hr_manager).write(vals)
        for role in roles:
            self.assertTrue(record['signoff_%s_signature' % role], role)
            self.assertTrue(record['signoff_%s_date' % role], role)
