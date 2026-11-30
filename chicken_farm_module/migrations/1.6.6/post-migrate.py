import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """
    1.6.6 post-migration:
    Safely remove the orphan legacy table `taghini_breeder_daily_log` and its
    stale `ir_model` metadata (preserving `legacy_taghini_breeder_daily_log_backup`).
    """
    if not version:
        return

    # 1. Preserve backup if needed, then drop orphan table
    cr.execute("""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables
            WHERE table_name = 'taghini_breeder_daily_log'
        );
    """)
    if cr.fetchone()[0]:
        cr.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_name = 'legacy_taghini_breeder_daily_log_backup'
            );
        """)
        if not cr.fetchone()[0]:
            cr.execute("""
                CREATE TABLE legacy_taghini_breeder_daily_log_backup AS
                SELECT * FROM taghini_breeder_daily_log;
            """)
        cr.execute("DROP TABLE IF EXISTS taghini_breeder_daily_log CASCADE;")
        _logger.info("[1.6.6] Dropped orphan table taghini_breeder_daily_log (backup preserved).")

    # 2. Clean up stale ir_model & ir_model_data for taghini.breeder.daily.log
    cr.execute("SELECT id FROM ir_model WHERE model = 'taghini.breeder.daily.log';")
    model_ids = [r[0] for r in cr.fetchall()]
    if model_ids:
        cr.execute("DELETE FROM ir_model_access WHERE model_id = ANY(%s);", (model_ids,))
        cr.execute("DELETE FROM ir_rule WHERE model_id = ANY(%s);", (model_ids,))
        cr.execute("DELETE FROM ir_model_fields WHERE model_id = ANY(%s);", (model_ids,))
        cr.execute("DELETE FROM ir_model WHERE id = ANY(%s);", (model_ids,))
        cr.execute("""
            DELETE FROM ir_model_data
            WHERE model = 'ir.model' AND res_id = ANY(%s);
        """, (model_ids,))
        _logger.info("[1.6.6] Cleaned up stale ir_model metadata for taghini.breeder.daily.log.")
