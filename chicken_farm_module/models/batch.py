from odoo import models, fields, api, _
from odoo.exceptions import UserError

class StockMove(models.Model):
    _inherit = 'stock.move'

    farm_id = fields.Many2one('taghini.farm', string='Farm', index=True, copy=False)
    pen_id = fields.Many2one('taghini.pen', string='Pen', index=True, copy=False)
    chicken_batch_id = fields.Many2one('taghini.chicken.batch', string='Broiler Batch', index=True, copy=False)
    breeder_batch_id = fields.Many2one('taghini.breeder.batch', string='Breeder Batch', index=True, copy=False)
    source_picking_id = fields.Many2one('stock.picking', string='Source Receipt', index=True, copy=False)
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
    ], string='Farm Transaction Type', index=True, copy=False)


class ChickenBatch(models.Model):
    _name = 'taghini.chicken.batch'
    _description = 'Purchased Chicken Batch (Source)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc'

    name = fields.Char(string='Batch Reference', required=True, copy=False, default='New')
    date = fields.Date(string='Received Date', default=fields.Date.context_today, required=True)
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    supplier_id = fields.Many2one('res.partner', string='Supplier', required=True)
    product_id = fields.Many2one(
        'product.product', string='Bird Product',
        domain="[('product_tmpl_id.bird_variant', '=', True)]",
        tracking=True
    )
    lot_id = fields.Many2one('stock.lot', string='Batch Lot / Serial', readonly=True, copy=False)

    # The total birds bought / transferred
    total_quantity = fields.Integer(string='Total Purchased Qty', required=True, tracking=True)

    # Link back to stock picking if generated from a receipt or internal transfer
    picking_id = fields.Many2one('stock.picking', string='Source Receipt / Transfer', readonly=True)

    farm_id = fields.Many2one('taghini.farm', string='Farm', tracking=True)
    receiving_location_id = fields.Many2one(
        'stock.location', string='Receiving Location',
        domain="[('usage', '=', 'internal')]",
        help="Farm Receiving location holding unallocated birds for this batch."
    )
    available_receiving_qty = fields.Float(
        string='Available in Receiving',
        compute='_compute_available_receiving_qty',
        help="Current physical on-hand quantity in the Farm Receiving location."
    )

    breed = fields.Char(string='Breed / Strain', default='Ross 308')
    expected_maturity_date = fields.Date(string='Expected Maturity Date')
    supervisor_id = fields.Many2one('res.users', string='Farm Supervisor', tracking=True)
    vet_id = fields.Many2one('res.users', string='Veterinary Doctor', tracking=True)
    qa_officer_id = fields.Many2one('res.users', string='Quality Assurance Officer', tracking=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('received', 'Received'),
        ('allocated', 'Allocated'),
        ('in_progress', 'In Progress'),
        ('closed', 'Closed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='received', required=True, tracking=True)

    # Smart fields to track usage across pens
    series_ids = fields.One2many('taghini.flock', 'batch_id', string='Pen Series')
    sale_order_ids = fields.One2many('sale.order', 'chicken_batch_id', string='Direct Live Sales')
    sale_order_count = fields.Integer(compute='_compute_sale_order_count', string='Direct Sales')
    allocated_quantity = fields.Integer(string='Allocated Qty', compute='_compute_allocation', store=True)
    remaining_quantity = fields.Integer(string='Remaining Qty', compute='_compute_allocation', store=True)
    allocation_status = fields.Selection([
        ('unallocated', 'Unallocated'),
        ('partial', 'Partially Allocated'),
        ('full', 'Fully Allocated'),
        ('over', 'Over Allocated'),
    ], string='Allocation Status', compute='_compute_allocation', store=True, default='unallocated')

    flock_count = fields.Integer(string='Flocks / Pens', compute='_compute_batch_stats', store=True)
    current_live_birds = fields.Integer(string='Current Live', compute='_compute_batch_stats', store=True)
    mortality_birds = fields.Integer(string='Dead Birds', compute='_compute_batch_stats', store=True)
    mortality_rate = fields.Float(string='Mortality %', compute='_compute_batch_stats', store=True)

    @api.onchange('farm_id')
    def _onchange_farm_id(self):
        for rec in self:
            if rec.farm_id:
                rec.receiving_location_id = rec.farm_id.receiving_location_id or rec.farm_id.stock_location_id
                if not rec.vet_id:
                    rec.vet_id = rec.farm_id.vet_id
                if not rec.supervisor_id:
                    rec.supervisor_id = rec.farm_id.manager_id

    @api.depends('receiving_location_id', 'product_id', 'lot_id')
    def _compute_available_receiving_qty(self):
        Quant = self.env['stock.quant']
        for rec in self:
            if not rec.receiving_location_id or not rec.product_id:
                rec.available_receiving_qty = 0.0
                continue
            domain = [
                ('location_id', 'child_of', rec.receiving_location_id.id),
                ('product_id', '=', rec.product_id.id),
            ]
            if rec.lot_id:
                domain.append(('lot_id', '=', rec.lot_id.id))
            quants = Quant.search(domain)
            rec.available_receiving_qty = sum(quants.mapped('quantity'))

    @api.depends('total_quantity', 'series_ids.quantity_placed', 'series_ids.state')
    def _compute_allocation(self):
        for record in self:
            active_series = record.series_ids.filtered(lambda s: s.state in ('active', 'closed'))
            allocated = sum(active_series.mapped('quantity_placed'))
            record.allocated_quantity = allocated
            record.remaining_quantity = record.total_quantity - allocated
            if record.total_quantity <= 0 or allocated <= 0:
                record.allocation_status = 'unallocated'
            elif allocated < record.total_quantity:
                record.allocation_status = 'partial'
            elif allocated == record.total_quantity:
                record.allocation_status = 'full'
            else:
                record.allocation_status = 'over'

    @api.depends('series_ids', 'series_ids.farm_id', 'series_ids.current_birds', 'series_ids.total_mortality', 'allocated_quantity', 'picking_id')
    def _compute_batch_stats(self):
        for record in self:
            if not record.farm_id:
                farm = False
                if record.series_ids:
                    farm = record.series_ids[0].farm_id
                elif record.picking_id:
                    wh = record.picking_id.picking_type_id.warehouse_id or record.picking_id.location_dest_id.warehouse_id
                    if wh:
                        farm = self.env['taghini.farm'].search([('warehouse_id', '=', wh.id)], limit=1)
                if farm:
                    record.farm_id = farm
            record.flock_count = len(record.series_ids.filtered(lambda s: s.state != 'cancelled'))
            active_series = record.series_ids.filtered(lambda s: s.state in ('active', 'closed'))
            live = sum(active_series.mapped('current_birds'))
            dead = sum(active_series.mapped('total_mortality'))
            record.current_live_birds = live
            record.mortality_birds = dead
            placed = record.allocated_quantity
            record.mortality_rate = (dead / placed) if placed > 0 else 0.0

    @api.depends('sale_order_ids')
    def _compute_sale_order_count(self):
        for record in self:
            record.sale_order_count = len(record.sale_order_ids)

    def action_view_direct_sales(self):
        self.ensure_one()
        return {
            'name': _('Direct Live Sales - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'view_mode': 'list,form',
            'domain': [('chicken_batch_id', '=', self.id)],
        }

    def action_open_allocate_wizard(self):
        """Open the Batch-to-Pen Allocation wizard to create draft pen series."""
        self.ensure_one()
        if self.state in ('closed', 'cancelled'):
            raise UserError(_("Cannot allocate pens for a closed or cancelled batch."))
        if self.remaining_quantity <= 0:
            raise UserError(_("This batch has no unallocated birds remaining."))
        return {
            'name': _('Allocate Birds to Pens - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'taghini.batch.allocate.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_batch_type': 'broiler',
                'default_chicken_batch_id': self.id,
                'default_farm_id': self.farm_id.id if self.farm_id else False,
            },
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('taghini.chicken.batch') or 'New'
        return super().create(vals_list)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    chicken_batch_ids = fields.One2many(
        'taghini.chicken.batch', 'picking_id',
        string='Purchased Batches',
        readonly=True
    )
    chicken_batch_count = fields.Integer(
        string='Chicken Batches Count',
        compute='_compute_chicken_batch_count'
    )
    breeder_batch_ids = fields.One2many(
        'taghini.breeder.batch', 'picking_id',
        string='Breeder Batches',
        readonly=True
    )
    breeder_batch_count = fields.Integer(
        string='Breeder Batches Count',
        compute='_compute_breeder_batch_count'
    )

    @api.depends('chicken_batch_ids')
    def _compute_chicken_batch_count(self):
        for picking in self:
            picking.chicken_batch_count = len(picking.chicken_batch_ids)

    @api.depends('breeder_batch_ids')
    def _compute_breeder_batch_count(self):
        for picking in self:
            picking.breeder_batch_count = len(picking.breeder_batch_ids)

    def _action_done(self):
        """
        When an incoming receipt or internal transfer is validated:
        - Route bird moves destined for a farm's main stock location into its
          Farm Receiving location so unallocated birds are held cleanly.
        - If products are breeder birds or destination is a breeding farm:
          create taghini.breeder.batch in DRAFT state so bonus/gift quantities can be adjusted.
        - If products are commercial broilers:
          create taghini.chicken.batch (standard broiler purchase batch).
        """
        for picking in self:
            is_intake = (
                picking.picking_type_code in ('internal', 'incoming') or
                (picking.location_dest_id.usage == 'internal')
            )
            if not is_intake:
                continue
            dest_wh = picking.picking_type_id.warehouse_id or picking.location_dest_id.warehouse_id
            dest_farm = self.env['taghini.farm'].search([('warehouse_id', '=', dest_wh.id)], limit=1) if dest_wh else False
            if not dest_farm:
                continue
            bird_moves = picking.move_ids.filtered(
                lambda m: m.state not in ('done', 'cancel') and (
                    m.product_id.product_tmpl_id.bird_variant or
                    m.product_id.bird_variant
                )
            )
            if not bird_moves:
                continue
            recv_loc = dest_farm._get_or_create_receiving_location()
            if recv_loc and picking.location_dest_id == dest_wh.lot_stock_id:
                bird_moves.write({'location_dest_id': recv_loc.id})
                bird_moves.mapped('move_line_ids').filtered(
                    lambda ml: ml.location_dest_id == dest_wh.lot_stock_id
                ).write({'location_dest_id': recv_loc.id})
                picking.location_dest_id = recv_loc.id

        res = super()._action_done()

        for picking in self:
            # Check if this is an internal transfer or direct intake (vendor receipt / inventory)
            is_intake = (
                picking.picking_type_code in ('internal', 'incoming') or
                (picking.location_dest_id.usage == 'internal')
            )
            if not is_intake:
                continue

            # Identify destination warehouse & farm
            dest_wh = picking.picking_type_id.warehouse_id or picking.location_dest_id.warehouse_id
            dest_farm = self.env['taghini.farm'].search([('warehouse_id', '=', dest_wh.id)], limit=1) if dest_wh else False

            # Check for bird variant moves
            bird_moves = picking.move_ids.filtered(
                lambda m: m.state == 'done' and (
                    m.product_id.product_tmpl_id.bird_variant or
                    m.product_id.bird_variant
                )
            )
            if not bird_moves:
                continue

            # Determine supplier or fallback partner
            supplier = picking.partner_id
            if not supplier:
                supplier = picking.company_id.partner_id or self.env.user.company_id.partner_id

            # Discriminate Breeder moves vs Broiler moves
            breeder_moves = bird_moves.filtered(
                lambda m: (
                    getattr(m.product_id.product_tmpl_id, 'bird_flow', False) == 'breeder' or
                    (dest_farm and dest_farm.farm_type == 'breeder')
                )
            )
            broiler_moves = bird_moves - breeder_moves

            # 1. Handle Breeder Stock Transfer -> Create Breeder Batch in DRAFT
            if breeder_moves and not picking.breeder_batch_ids:
                female_moves = breeder_moves.filtered(
                    lambda m: getattr(m.product_id.product_tmpl_id, 'bird_sex', False) == 'female'
                )
                male_moves = breeder_moves.filtered(
                    lambda m: getattr(m.product_id.product_tmpl_id, 'bird_sex', False) == 'male'
                )

                if female_moves or male_moves:
                    female_qty = sum(
                        (m.quantity if hasattr(m, 'quantity') else m.quantity_done) or m.product_uom_qty
                        for m in female_moves
                    )
                    male_qty = sum(
                        (m.quantity if hasattr(m, 'quantity') else m.quantity_done) or m.product_uom_qty
                        for m in male_moves
                    )
                    primary_prod = female_moves[0].product_id if female_moves else male_moves[0].product_id
                else:
                    total_breeder_qty = sum(
                        (m.quantity if hasattr(m, 'quantity') else m.quantity_done) or m.product_uom_qty
                        for m in breeder_moves
                    )
                    female_qty = total_breeder_qty
                    male_qty = 0
                    primary_prod = breeder_moves[0].product_id

                if (female_qty + male_qty) > 0:
                    breeder_std = self.env['taghini.farm.standard'].search([('standard_type', '=', 'breeder')], limit=1)

                    recv_loc = dest_farm.receiving_location_id if dest_farm else picking.location_dest_id
                    lot = breeder_moves.mapped('move_line_ids.lot_id')[:1]
                    batch_vals = {
                        'date': picking.date_done.date() if picking.date_done else fields.Date.context_today(picking),
                        'farm_id': dest_farm.id if dest_farm else False,
                        'receiving_location_id': recv_loc.id if recv_loc else False,
                        'lot_id': lot.id if lot else False,
                        'source_type': 'farm' if picking.location_id.usage == 'internal' else 'hatchery',
                        'source_partner_id': supplier.id,
                        'source_reference': picking.name,
                        'bird_variant_id': primary_prod.product_tmpl_id.id,
                        'standard_id': breeder_std.id if breeder_std else False,
                        'female_order_qty': int(female_qty),
                        'gift_male_qty': 0,
                        'gift_female_qty': 0,
                        'picking_id': picking.id,
                        'state': 'draft',
                    }
                    if male_qty > 0:
                        batch_vals['male_order_qty'] = int(male_qty)

                    self.env['taghini.breeder.batch'].create(batch_vals)

            # 2. Handle Broiler Stock Transfer -> Create Broiler Batch
            if broiler_moves and not picking.chicken_batch_ids:
                total_broiler_qty = sum(
                    (m.quantity if hasattr(m, 'quantity') else m.quantity_done) or m.product_uom_qty
                    for m in broiler_moves
                )
                if total_broiler_qty > 0:
                    recv_loc = dest_farm.receiving_location_id if dest_farm else picking.location_dest_id
                    primary_broiler = broiler_moves[0].product_id
                    lot = broiler_moves.mapped('move_line_ids.lot_id')[:1]
                    self.env['taghini.chicken.batch'].create({
                        'date': picking.date_done.date() if picking.date_done else fields.Date.context_today(picking),
                        'company_id': picking.company_id.id,
                        'supplier_id': supplier.id,
                        'product_id': primary_broiler.id,
                        'lot_id': lot.id if lot else False,
                        'farm_id': dest_farm.id if dest_farm else False,
                        'receiving_location_id': recv_loc.id if recv_loc else False,
                        'total_quantity': int(total_broiler_qty),
                        'picking_id': picking.id,
                        'state': 'received',
                    })

        return res
