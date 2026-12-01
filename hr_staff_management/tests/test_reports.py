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

    def test_completion_archives_exit_document_pdfs(self):
        record = self._completed()
        archived_types = ('service_certificate', 'asset_return_form', 'final_settlement')
        for doc_type in archived_types:
            doc = record.exit_document_ids.filtered(lambda d: d.document_type == doc_type)
            self.assertTrue(doc, f'{doc_type} missing from exit documents')
            self.assertTrue(doc.generated_or_attached)
            self.assertEqual(doc.status, 'generated')
            self.assertTrue(doc.attachment_ids)

    def test_hr_module_descriptions_render_without_rst_errors(self):
        modules = self.env['ir.module.module'].search([
            ('name', 'in', [
                'hr_staff_management',
                'hr_training_management',
                'hr_background_screening',
                'hr_performance_management',
            ]),
        ])
        self.assertEqual(len(modules), 4)
        for mod in modules:
            html = mod.description_html
            self.assertTrue(html, f'{mod.name} missing rendered description_html')
            self.assertNotIn('system-message', html, f'{mod.name} emitted docutils RST error')
