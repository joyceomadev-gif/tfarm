from odoo import models, fields, api, _
from datetime import date
from odoo.exceptions import UserError, ValidationError

class FarmFlock(models.Model):
    _name = 'taghini.flock'
    _description = 'Broiler Flock (Batch)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'flock_code desc, start_date desc, id desc'

    flock_code = fields.Char(
        string='Flock ID',
        readonly=True,
        copy=False,
        default='New',
        index=True,
        help="Unique system sequence generated flock identifier (e.g. FLK/2026/0001)."
    )
    name = fields.Char(string='Pen Series', required=True, default='New')
    start_date = fields.Date(string='Stocking Date', required=True, default=fields.Date.context_today)
    
    # --- NEW FIELDS ---
    # Link to the Mother Batch
    batch_id = fields.Many2one('taghini.chicken.batch', string='Source Batch', required=True, 
                               domain="[('remaining_quantity', '>', 0)]")
    
    # This replaces the manual input of 'initial_birds'
    quantity_placed = fields.Integer(string='Quantity Placed', required=True)

    # Configuration
    pen_model_id = fields.Many2one('taghini.pen', string='Pen (Unit)', required=True)
    pen_capacity = fields.Integer(
        related='pen_model_id.capacity',
        string='Pen Capacity',
        readonly=True,
        help="Accommodation limit of the assigned pen."
    )
    # Derived from pen → farm chain
    farm_id = fields.Many2one('taghini.farm', string='Farm',
                              related='pen_model_id.farm_id', store=True, readonly=True)
    company_id = fields.Many2one('res.company', string='Company',
                                 related='pen_model_id.company_id', store=True, readonly=True)
    warehouse_id = fields.Many2one('stock.warehouse', string='Warehouse',
                                   related='pen_model_id.warehouse_id', store=True, readonly=True)
    # Physical pen stock location (auto-filled from pen)
    pen_id = fields.Many2one('stock.location', string='Pen Location',
                             related='pen_model_id.location_id', store=True, readonly=True)
    breed = fields.Char(string='Breed', default='Ross 308')
    
    # NEW FIELD: Which product is this?
    product_id = fields.Many2one('product.product', string='Bird Variant', required=True, domain="[('product_tmpl_id.bird_variant', '=', True)]")
    # Inventory Data
    initial_birds = fields.Integer(related='quantity_placed', store=True, string='Initial Stock')
    current_birds = fields.Integer(string='Current Birds', compute='_compute_current_birds', store=True)
    
    # Performance Metrics (Computed from Logs)
    total_mortality = fields.Integer(string='Total Mortality', compute='_compute_metrics')
    mortality_rate = fields.Float(string='Mortality %', compute='_compute_metrics')
    current_age = fields.Integer(string='Current Age (Days)', compute='_compute_age')
    total_feed_bags = fields.Integer(string='Feed Consumed (Bags)', compute='_compute_log_aggregates', store=True)
    latest_avg_weight = fields.Float(string='Latest Avg Wgt (g)', compute='_compute_log_aggregates', store=True)
    # Task C1: Unrecorded birds
    unrecorded_birds = fields.Integer(
        string='Unrecorded Birds',
        compute='_compute_unrecorded_birds', store=True,
        help="Birds not accounted for: Placed − Mortality − Harvested that exceed the placed quantity."
    )
    
    # Relation to Logs
    log_ids = fields.One2many('taghini.daily.log', 'flock_id', string='Daily Logs')
    standard_id = fields.Many2one('taghini.farm.standard', string='Growth Profile', required=True, help="Defines feed types and expected consumption")

    harvest_ids = fields.One2many('taghini.harvest', 'flock_id', string='Harvest Records')
    harvest_count = fields.Integer(compute='_compute_harvest_count', string='Harvest Count')
    sale_order_ids = fields.One2many('sale.order', 'flock_id', string='Direct Live Sales')
    sale_order_count = fields.Integer(compute='_compute_sale_order_count', string='Direct Sales Count')
    direct_sales_qty = fields.Integer(string='Direct Sales Qty', compute='_compute_direct_sales_qty', store=True)
    stock_quant_qty = fields.Float(string='Physical Pen Stock (Inventory)', compute='_compute_stock_quant_qty')
    placement_move_id = fields.Many2one('stock.move', string='Placement Stock Move', readonly=True, copy=False)
    is_mature = fields.Boolean(
        string='Mature for Harvest',
        compute='_compute_is_mature',
        help="True when the flock meets the Growth Profile's maturity age and target weight (if target weight > 0)."
    )

    state = fields.Selection([
        ('draft', 'Draft'),         # Planned, no birds yet
        ('active', 'In Progress'),  # Birds are in the pen
        ('closed', 'Closed'),       # Harvested / Cycle finished
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', required=True, tracking=True)

    @api.depends('start_date')
    def _compute_age(self):
        for record in self:
            if record.start_date:
                delta = date.today() - record.start_date
                record.current_age = delta.days
            else:
                record.current_age = 0

    @api.depends('current_age', 'latest_avg_weight', 'standard_id',
                 'standard_id.maturity_age_days', 'standard_id.maturity_weight_g')
    def _compute_is_mature(self):
        for record in self:
            std = record.standard_id
            if not std:
                record.is_mature = False
                continue
            target_age = std.maturity_age_days if std.maturity_age_days > 0 else 42
            age_ok = record.current_age >= target_age
            weight_ok = (std.maturity_weight_g <= 0) or (record.latest_avg_weight >= std.maturity_weight_g)
            record.is_mature = bool(age_ok and weight_ok)

    @api.depends('log_ids.mortality')
    def _compute_metrics(self):
        for record in self:
            dead = sum(record.log_ids.mapped('mortality'))
            record.total_mortality = dead
            record.mortality_rate = (record.total_mortality / record.initial_birds) if record.initial_birds else 0.0

    @api.depends('log_ids.feed_consumed_bags', 'log_ids.actual_avg_weight', 'log_ids.date')
    def _compute_log_aggregates(self):
        for record in self:
            record.total_feed_bags = sum(record.log_ids.mapped('feed_consumed_bags'))
            logs_with_weight = record.log_ids.filtered(lambda l: l.actual_avg_weight > 0).sorted('date', reverse=True)
            record.latest_avg_weight = logs_with_weight[0].actual_avg_weight if logs_with_weight else 0.0

    @api.depends('sale_order_ids')
    def _compute_sale_order_count(self):
        for record in self:
            record.sale_order_count = len(record.sale_order_ids)

    @api.depends('sale_order_ids.state', 'sale_order_ids.order_line.qty_delivered')
    def _compute_direct_sales_qty(self):
        for record in self:
            orders = record.sale_order_ids.filtered(lambda o: o.state in ('sale', 'done'))
            lines = orders.mapped('order_line').filtered(
                lambda l: l.product_id and (l.product_id.product_tmpl_id.bird_variant or l.product_id.bird_variant)
            )
            record.direct_sales_qty = int(sum(lines.mapped('qty_delivered')))

    def _compute_stock_quant_qty(self):
        Quant = self.env['stock.quant']
        for record in self:
            if not record.pen_id or not record.product_id:
                record.stock_quant_qty = 0.0
                continue
            domain = [('location_id', 'child_of', record.pen_id.id), ('product_id', '=', record.product_id.id)]
            if record.batch_id.lot_id:
                domain.append(('lot_id', '=', record.batch_id.lot_id.id))
            record.stock_quant_qty = sum(Quant.search(domain).mapped('quantity'))

    @api.depends('initial_birds', 'log_ids.mortality', 'log_ids.culling_qty', 'log_ids.harvested_qty', 'direct_sales_qty')
    def _compute_current_birds(self):
        for record in self:
            total_dead = sum(record.log_ids.mapped('mortality'))
            total_culled = sum(record.log_ids.mapped('culling_qty'))
            total_harvested = sum(record.log_ids.mapped('harvested_qty'))
            record.current_birds = record.initial_birds - total_dead - total_culled - total_harvested - (record.direct_sales_qty or 0)

    @api.depends('initial_birds', 'state', 'log_ids.mortality', 'log_ids.culling_qty', 'log_ids.harvested_qty', 'direct_sales_qty')
    def _compute_unrecorded_birds(self):
        """
        Unrecorded Birds:
        When a flock is closed, any remaining birds not accounted for by mortality, culling, direct sales or harvest are missing.
        Additionally, if removed exceeds placed, it indicates over-removed birds (data discrepancy).
        """
        for record in self:
            total_dead = sum(record.log_ids.mapped('mortality'))
            total_culled = sum(record.log_ids.mapped('culling_qty'))
            total_harvested = sum(record.log_ids.mapped('harvested_qty'))
            total_sold = record.direct_sales_qty or 0
            diff = (record.initial_birds or 0) - (total_dead + total_culled + total_harvested + total_sold)
            if record.state == 'closed':
                record.unrecorded_birds = abs(diff)
            else:
                record.unrecorded_birds = abs(diff) if diff < 0 else 0
            
    def action_escalate_issue(self):
        """ Notify Vet and Manager about issues """
        self.ensure_one()
        if not self.pen_model_id.vet_id or not self.pen_model_id.manager_id:
            raise UserError(_("Please assign a Vet and Manager to the Pen before escalating."))

        # 1. Post the Message (Removed 'priority' to fix crash)
        partners = [self.pen_model_id.vet_id.partner_id.id, self.pen_model_id.manager_id.partner_id.id]
        self.message_post(
            body=_("<b>URGENT:</b> High mortality or health issue reported in %s. Please inspect immediately.") % self.name,
            message_type='comment',
            subtype_xmlid='mail.mt_comment',
            partner_ids=partners
        )

        # 2. Schedule an Activity (To-Do) for them
        self.activity_schedule(
            'mail.mail_activity_data_todo',
            user_id=self.pen_model_id.vet_id.id,
            note=f"Health Inspection Required for {self.name}",
            summary="Urgent Inspection"
        )
        
        return {
            'effect': {
                'fadeout': 'slow',
                'message': 'Escalation Sent to Dr. %s' % self.pen_model_id.vet_id.name,
                'type': 'rainbow_man',
                
            }
        }

    def action_add_daily_log(self):
        """ Opens the Daily Log Form in a Modal (Pop-up) """
        self.ensure_one()
        return {
            'name': _('Add Daily Log'),
            'type': 'ir.actions.act_window',
            'res_model': 'taghini.daily.log',
            'view_mode': 'form',
            # Force the Master Form View we just created
            'view_id': self.env.ref('chicken_farm_module.view_taghini_log_form').id,
            'target': 'new', # This opens it as a Pop-up/Modal
            'context': {
                'default_flock_id': self.id,
                'default_pen_id': self.pen_id.id,
                'default_date': fields.Date.context_today(self),
                # Optional: Pre-fill Feed Product if Standard is set
                'default_feed_product_id': self.product_id.id if self.product_id else False, 
            }
        }

    @api.onchange('pen_model_id', 'quantity_placed')
    def _onchange_check_pen_capacity(self):
        if self.pen_model_id and self.pen_model_id.capacity > 0 and self.quantity_placed:
            if self.quantity_placed > self.pen_model_id.capacity:
                return {
                    'warning': {
                        'title': _("Over-Capacity Warning"),
                        'message': _(
                            "Pen '%(pen)s' has a maximum accommodation capacity of %(cap)s chicks.\n"
                            "Current allocation is %(qty)s (%(excess)s over capacity)."
                        ) % {
                            'pen': self.pen_model_id.name,
                            'cap': f"{self.pen_model_id.capacity:,}",
                            'qty': f"{self.quantity_placed:,}",
                            'excess': f"{(self.quantity_placed - self.pen_model_id.capacity):,}",
                        }
                    }
                }

    @api.constrains('quantity_placed', 'pen_model_id')
    def _check_pen_capacity(self):
        for rec in self:
            if rec.pen_model_id and rec.pen_model_id.capacity > 0 and rec.quantity_placed:
                if rec.quantity_placed > rec.pen_model_id.capacity:
                    raise ValidationError(_(
                        "Allocation Exceeds Pen Accommodation Capacity!\n\n"
                        "Pen '%(pen)s' can accommodate at most %(cap)s chicks.\n"
                        "You are attempting to allocate %(qty)s chicks, exceeding capacity by %(excess)s."
                    ) % {
                        'pen': rec.pen_model_id.display_name or rec.pen_model_id.name,
                        'cap': f"{rec.pen_model_id.capacity:,}",
                        'qty': f"{rec.quantity_placed:,}",
                        'excess': f"{(rec.quantity_placed - rec.pen_model_id.capacity):,}",
                    })

    def action_open_import_export_wizard(self):
        """ Opens the Import & Export Daily Logs Wizard pre-filtered for this flock """
        self.ensure_one()
        return {
            'name': _('Import & Export Daily Logs - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'taghini.daily.log.import.export.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_flock_id': self.id,
                'default_target_flock_id': self.id,
                'default_template_flock_id': self.id,
                'default_farm_id': self.farm_id.id if self.farm_id else False,
            }
        }

    @api.depends('harvest_ids')
    def _compute_harvest_count(self):
        for record in self:
            record.harvest_count = len(record.harvest_ids)

    def action_view_harvests(self):
        """ Smart Button Action """
        self.ensure_one()
        return {
            'name': _('Harvest Records'),
            'type': 'ir.actions.act_window',
            'res_model': 'taghini.harvest',
            'view_mode': 'list,form',
            'domain': [('flock_id', '=', self.id)],
            'context': {
                'default_flock_id': self.id,
                'default_pen_id': self.pen_model_id.id if self.pen_model_id else False,
            }
        }

    def action_view_direct_sales(self):
        self.ensure_one()
        return {
            'name': _('Direct Live Sales - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'view_mode': 'list,form',
            'domain': [('flock_id', '=', self.id)],
            'context': {
                'default_is_farm_live_sale': True,
                'default_farm_id': self.farm_id.id if self.farm_id else False,
                'default_pen_id': self.pen_model_id.id if self.pen_model_id else False,
                'default_flock_id': self.id,
                'default_chicken_batch_id': self.batch_id.id if self.batch_id else False,
                'default_lot_id': self.batch_id.lot_id.id if self.batch_id.lot_id else False,
                'default_warehouse_id': self.warehouse_id.id if self.warehouse_id else False,
            },
        }

    def action_create_direct_sale(self):
        """Open a pre-filled Sale Order directly from the Pen Series for live-bird sales."""
        self.ensure_one()
        if self.state != 'active':
            raise UserError(_("You can only create a direct sale from an active flock."))
        if self.current_birds <= 0:
            raise UserError(_("There are no live birds remaining in this pen to sell."))
        return {
            'name': _('Direct Live Sale - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_is_farm_live_sale': True,
                'default_farm_id': self.farm_id.id if self.farm_id else False,
                'default_pen_id': self.pen_model_id.id if self.pen_model_id else False,
                'default_flock_id': self.id,
                'default_chicken_batch_id': self.batch_id.id if self.batch_id else False,
                'default_lot_id': self.batch_id.lot_id.id if self.batch_id.lot_id else False,
                'default_warehouse_id': self.warehouse_id.id if self.warehouse_id else False,
                'default_order_line': [(0, 0, {
                    'product_id': self.product_id.id,
                    'product_uom_qty': 1,
                })] if self.product_id else [],
            },
        }

    def action_create_harvest(self):
        """Open a pre-filled Harvest form once the broiler flock is mature."""
        self.ensure_one()
        if self.state != 'active':
            raise UserError(_("You can only create a harvest from an active flock."))
        if self.current_birds <= 0:
            raise UserError(_("There are no live birds remaining in this flock to harvest."))
        if not self.is_mature:
            raise UserError(_(
                "This flock has not reached maturity yet (Age: %s days, Avg Weight: %.0f g)."
            ) % (self.current_age, self.latest_avg_weight))

        return {
            'name': _('Create Harvest - %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'taghini.harvest',
            'view_mode': 'form',
            'target': 'current',
            'context': {
                'default_flock_type': 'broiler',
                'default_flock_id': self.id,
                'default_abattoir_id': self.farm_id.default_abattoir_id.id if self.farm_id.default_abattoir_id else False,
                'default_birds_received': self.current_birds,
            }
        }

        
    # 2. ACTION BUTTONS
    def action_activate(self):
        """Activate Flock: validate capacity & receiving stock, then move birds into Pen."""
        Quant = self.env['stock.quant']
        for record in self:
            if record.state != 'draft':
                continue
            if not record.pen_model_id or not record.pen_model_id.location_id:
                raise UserError(_("You must assign a Pen with a Stock Location before activating the flock."))
            if record.quantity_placed <= 0:
                raise UserError(_("Quantity Placed must be greater than zero."))

            record._check_pen_capacity()

            batch = record.batch_id
            if record.quantity_placed > batch.remaining_quantity:
                raise UserError(_(
                    "Cannot activate '%(flock)s': placing %(qty)s birds exceeds unallocated batch balance (%(rem)s)."
                ) % {
                    'flock': record.name,
                    'qty': f"{record.quantity_placed:,}",
                    'rem': f"{batch.remaining_quantity:,}",
                })

            farm = record.pen_model_id.farm_id
            receiving_loc = batch.receiving_location_id or farm._get_or_create_receiving_location()
            pen_loc = record.pen_model_id.location_id

            if not record.placement_move_id:
                quant_domain = [
                    ('location_id', 'child_of', receiving_loc.id),
                    ('product_id', '=', record.product_id.id),
                ]
                if batch.lot_id:
                    quant_domain.append(('lot_id', '=', batch.lot_id.id))
                available = sum(Quant.search(quant_domain).mapped('quantity'))
                if available < record.quantity_placed:
                    raise UserError(_(
                        "Insufficient birds in Farm Receiving Location '%(loc)s'!\n"
                        "Available: %(avail)s | Required: %(req)s (Product: %(prod)s)."
                    ) % {
                        'loc': receiving_loc.display_name,
                        'avail': f"{int(available):,}",
                        'req': f"{record.quantity_placed:,}",
                        'prod': record.product_id.display_name,
                    })

                move = self.env['stock.move'].sudo().create({
                    'product_id': record.product_id.id,
                    'product_uom_qty': record.quantity_placed,
                    'product_uom': record.product_id.uom_id.id,
                    'location_id': receiving_loc.id,
                    'location_dest_id': pen_loc.id,
                    'date': record.start_date or fields.Date.context_today(record),
                    'company_id': record.company_id.id,
                    'origin': f"{batch.name} -> {record.flock_code}",
                    'farm_id': farm.id,
                    'pen_id': record.pen_model_id.id,
                    'chicken_batch_id': batch.id,
                    'source_picking_id': batch.picking_id.id if batch.picking_id else False,
                    'farm_tx_type': 'pen_allocation',
                    'state': 'draft',
                })
                move._action_confirm()
                move._action_assign()
                if move.move_line_ids:
                    for ml in move.move_line_ids:
                        ml.quantity = ml.quantity_product_uom
                        if batch.lot_id and not ml.lot_id:
                            ml.lot_id = batch.lot_id.id
                else:
                    self.env['stock.move.line'].sudo().create({
                        'move_id': move.id,
                        'product_id': record.product_id.id,
                        'product_uom_id': record.product_id.uom_id.id,
                        'location_id': receiving_loc.id,
                        'location_dest_id': pen_loc.id,
                        'lot_id': batch.lot_id.id if batch.lot_id else False,
                        'quantity': record.quantity_placed,
                    })
                move.picked = True
                move._action_done()
                record.placement_move_id = move.id

            record.state = 'active'
            if batch.state in ('draft', 'received', 'allocated'):
                batch.state = 'allocated' if batch.remaining_quantity == 0 else 'in_progress'

    def action_start_batch(self):
        """Backward-compatible alias for action_activate."""
        return self.action_activate()

    def action_close_batch(self):
        """ Mark as finished. Usually called automatically by Harvest, but manual is allowed. """
        self.write({'state': 'closed'})

    def action_cancel_batch(self):
        """ Cancel the plan. """
        self.write({'state': 'cancelled'})

    def action_set_draft(self):
        """ Reset for corrections. """
        self.write({'state': 'draft'})

    # --- CONSTRAINT 1: ONE ACTIVE SERIES PER PEN ---
    @api.constrains('pen_model_id', 'state')
    def _check_pen_availability(self):
        for record in self:
            if record.state == 'active':
                domain = [
                    ('id', '!=', record.id),
                    ('pen_model_id', '=', record.pen_model_id.id),
                    ('state', '=', 'active')
                ]
                if self.search_count(domain) > 0:
                    raise models.ValidationError(_(
                        "This Pen is already occupied by an Active Series! "
                        "You must close the current series before starting a new one."
                    ))

    # --- CONSTRAINT 2: DO NOT EXCEED BATCH QUANTITY ---
    @api.constrains('batch_id', 'quantity_placed')
    def _check_batch_quantity(self):
        for record in self:
            # We allow a small buffer or check strictly. Here is strict:
            if record.batch_id.remaining_quantity < 0:
                 raise models.ValidationError(_(
                    f"You cannot place {record.quantity_placed} birds. "
                    f"The Source Batch only has {record.batch_id.remaining_quantity + record.quantity_placed} remaining."
                ))

    # --- UNIQUE SEQUENCE ID & DISPLAY NAME ---
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('flock_code', 'New') == 'New' or not vals.get('flock_code'):
                vals['flock_code'] = self.env['ir.sequence'].next_by_code('taghini.flock') or 'New'
            if not vals.get('name') or vals.get('name') == 'New':
                vals['name'] = vals['flock_code']
        return super().create(vals_list)

    def _compute_display_name(self):
        for record in self:
            code = record.flock_code
            name = record.name
            if code and code != 'New' and name and name != code:
                record.display_name = f"[{code}] {name}"
            else:
                record.display_name = name or code or _('New')

    def init(self):
        super().init()
        # Backfill flock_code for existing flocks that lack one
        flocks_without_code = self.search([
            '|', ('flock_code', '=', False), ('flock_code', '=', 'New')
        ], order='id asc')
        for flock in flocks_without_code:
            seq_val = self.env['ir.sequence'].next_by_code('taghini.flock')
            flock.flock_code = seq_val or f"FLK/{flock.id:04d}"
