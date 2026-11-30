from odoo import fields, models, tools


class BirdLifecycleReport(models.Model):
    _name = 'taghini.bird.lifecycle.report'
    _description = 'Bird & Egg Lifecycle Traceability Report'
    _auto = False
    _order = 'date desc, id desc'

    date = fields.Datetime(string='Date', readonly=True)
    origin = fields.Char(string='Reference', readonly=True)
    farm_tx_type = fields.Selection([
        ('receipt', 'Procurement Receipt'),
        ('pen_allocation', 'Pen Allocation'),
        ('mortality', 'Mortality'),
        ('culling', 'Approved Culling'),
        ('inter_pen', 'Inter-Pen Transfer'),
        ('direct_sale', 'Direct Farm Sale'),
        ('harvest_dispatch', 'Harvest Dispatch'),
        ('abattoir_receipt', 'Abattoir Receipt'),
        ('slaughter_wip', 'Slaughter / WIP'),
        ('finished_output', 'Finished Goods Output'),
        ('byproduct_output', 'By-Products / Waste'),
        ('cold_room_transfer', 'Cold Room / Freezer Transfer'),
        ('egg_collection', 'Egg Collection'),
        ('egg_dispatch', 'Egg Dispatch'),
    ], string='Lifecycle Stage', readonly=True)
    farm_id = fields.Many2one('taghini.farm', string='Farm', readonly=True)
    pen_id = fields.Many2one('taghini.pen', string='Pen', readonly=True)
    chicken_batch_id = fields.Many2one('taghini.chicken.batch', string='Broiler Batch', readonly=True)
    breeder_batch_id = fields.Many2one('taghini.breeder.batch', string='Breeder Batch', readonly=True)
    source_picking_id = fields.Many2one('stock.picking', string='Source Receipt', readonly=True)
    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    location_id = fields.Many2one('stock.location', string='Source Location', readonly=True)
    location_dest_id = fields.Many2one('stock.location', string='Destination Location', readonly=True)
    quantity = fields.Float(string='Quantity', readonly=True)
    company_id = fields.Many2one('res.company', string='Company', readonly=True)

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT
                    sm.id AS id,
                    sm.date AS date,
                    sm.origin AS origin,
                    sm.farm_tx_type AS farm_tx_type,
                    sm.farm_id AS farm_id,
                    sm.pen_id AS pen_id,
                    sm.chicken_batch_id AS chicken_batch_id,
                    sm.breeder_batch_id AS breeder_batch_id,
                    sm.source_picking_id AS source_picking_id,
                    sm.product_id AS product_id,
                    sm.location_id AS location_id,
                    sm.location_dest_id AS location_dest_id,
                    sm.product_uom_qty AS quantity,
                    sm.company_id AS company_id
                FROM stock_move sm
                WHERE sm.state = 'done'
                  AND sm.farm_tx_type IS NOT NULL
            )
        """ % self._table)
