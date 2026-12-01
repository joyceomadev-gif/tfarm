from odoo import fields

from .common import HrStaffCase


class TestExitReportRendering(HrStaffCase):
    """The three PDF exit documents must render, not just resolve."""

    def _pdf(self, xmlid, record):
        report = self.env.ref(xmlid)
        # Tests fall back to HTML unless rendering is forced (core behaviour).
        content, mimetype = report.with_context(
            force_report_rendering=True,
        )._render_qweb_pdf(report.report_name, record.ids)
        self.assertEqual(mimetype, 'pdf')
        return content

    def _completed(self):
        record = self._walk_to(self._new_offboarding(), 'documentation')
        self._clear_everything(record)
        record.action_complete()
        return record

    def test_certificate_of_service_renders(self):
        content = self._pdf(
            'hr_staff_management.action_report_certificate_of_service',
            self._completed())
        self.assertTrue(content.startswith(b'%PDF'), 'not a PDF payload')
        self.assertGreater(len(content), 1000)

    def test_asset_return_form_renders(self):
        content = self._pdf(
            'hr_staff_management.action_report_asset_return_form',
            self._completed())
        self.assertTrue(content.startswith(b'%PDF'), 'not a PDF payload')
        self.assertGreater(len(content), 1000)

    def test_final_settlement_statement_renders(self):
        record = self._completed()
        record.with_user(self.hr_manager).write({
            'leave_days_to_be_paid': 10.0,
        })
        content = self._pdf(
            'hr_staff_management.action_report_final_settlement', record)
        self.assertTrue(content.startswith(b'%PDF'), 'not a PDF payload')
        self.assertGreater(len(content), 1000)
