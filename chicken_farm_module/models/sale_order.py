from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    is_farm_live_sale = fields.Boolean(string='Direct Farm Live-Bird Sale', default=False, copy=False)
    farm_id = fields.Many2one('taghini.farm', string='Source Farm', copy=False)
    pen_id = fields.Many2one('taghini.pen', string='Source Pen', copy=False)
    flock_id = fields.Many2one('taghini.flock', string='Broiler Pen Series', copy=False)
    breeder_flock_id = fields.Many2one('taghini.breeder.flock', string='Breeder Pen Series', copy=False)
    chicken_batch_id = fields.Many2one('taghini.chicken.batch', string='Broiler Batch', copy=False)
    breeder_batch_id = fields.Many2one('taghini.breeder.batch', string='Breeder Batch', copy=False)
    lot_id = fields.Many2one('stock.lot', string='Batch Lot', copy=False)

    def _get_live_bird_qty(self):
        self.ensure_one()
        return sum(
            self.order_line.filtered(
                lambda l: l.product_id and (l.product_id.product_tmpl_id.bird_variant or l.product_id.bird_variant)
            ).mapped('product_uom_qty')
        )

    def action_confirm(self):
        Quant = self.env['stock.quant']
        for order in self:
            if order.is_farm_live_sale and order.pen_id:
                if not order.pen_id.location_id:
                    raise UserError(_("Source Pen '%s' has no Stock Location.") % order.pen_id.display_name)
                qty = order._get_live_bird_qty()
                if qty <= 0:
                    raise UserError(_("Please add at least one bird product line with a positive quantity."))

                bird_products = order.order_line.filtered(
                    lambda l: l.product_id and (l.product_id.product_tmpl_id.bird_variant or l.product_id.bird_variant)
                ).mapped('product_id')
                domain = [
                    ('location_id', 'child_of', order.pen_id.location_id.id),
                    ('product_id', 'in', bird_products.ids),
                ]
                if order.lot_id:
                    domain.append(('lot_id', '=', order.lot_id.id))
                avail = sum(Quant.search(domain).mapped('quantity'))
                if avail < qty:
                    raise UserError(_(
                        "Insufficient live birds in Pen '%(pen)s'!\n"
                        "Available: %(avail)s | Ordered: %(qty)s."
                    ) % {
                        'pen': order.pen_id.display_name,
                        'avail': f"{int(avail):,}",
                        'qty': f"{int(qty):,}",
                    })

        res = super().action_confirm()

        for order in self:
            if order.is_farm_live_sale and order.pen_id and order.pen_id.location_id:
                pen_loc = order.pen_id.location_id
                src_picking = (
                    order.chicken_batch_id.picking_id if order.chicken_batch_id
                    else (order.breeder_batch_id.picking_id if order.breeder_batch_id else False)
                )
                pickings = order.picking_ids.filtered(lambda p: p.state not in ('done', 'cancel'))
                for picking in pickings:
                    picking.location_id = pen_loc.id
                    moves = picking.move_ids.filtered(lambda m: m.state not in ('done', 'cancel'))
                    moves.write({
                        'location_id': pen_loc.id,
                        'farm_id': order.farm_id.id if order.farm_id else False,
                        'pen_id': order.pen_id.id,
                        'chicken_batch_id': order.chicken_batch_id.id if order.chicken_batch_id else False,
                        'breeder_batch_id': order.breeder_batch_id.id if order.breeder_batch_id else False,
                        'source_picking_id': src_picking.id if src_picking else False,
                        'farm_tx_type': 'direct_sale',
                    })
                    moves._action_assign()
                    if order.lot_id:
                        for ml in moves.mapped('move_line_ids'):
                            if not ml.lot_id:
                                ml.lot_id = order.lot_id.id
        return res

    def action_view_farm_source(self):
        """Smart button on Sale Order to open the linked Pen Series."""
        self.ensure_one()
        if self.flock_id:
            return {
                'name': _('Broiler Pen Series'),
                'type': 'ir.actions.act_window',
                'res_model': 'taghini.flock',
                'view_mode': 'form',
                'res_id': self.flock_id.id,
            }
        if self.breeder_flock_id:
            return {
                'name': _('Breeder Pen Series'),
                'type': 'ir.actions.act_window',
                'res_model': 'taghini.breeder.flock',
                'view_mode': 'form',
                'res_id': self.breeder_flock_id.id,
            }
        return {}
