import logging
from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """
    1.6.5 post-migration:
    1. Ensure all active farms with a warehouse have a Farm Receiving location.
    2. Recompute current_birds and unrecorded_birds on taghini.flock using the
       current formula (including culling and direct sales) to repair the
       1.6.0 / 1.6.2 migration overwrite.
    """
    if not version:
        return

    env = api.Environment(cr, SUPERUSER_ID, {})

    farms = env['taghini.farm'].search([('warehouse_id', '!=', False), ('receiving_location_id', '=', False)])
    for farm in farms:
        farm._get_or_create_receiving_location()
    _logger.info("[1.6.5] Initialized receiving_location_id on %d farm(s).", len(farms))

    flocks = env['taghini.flock'].search([])
    if flocks:
        flocks._compute_direct_sales_qty()
        flocks._compute_current_birds()
        flocks._compute_unrecorded_birds()
    _logger.info("[1.6.5] Recomputed current_birds & unrecorded_birds on %d flock(s).", len(flocks))
