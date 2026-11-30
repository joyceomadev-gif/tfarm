from odoo import models, fields, api, _
from odoo.exceptions import UserError

class FarmHarvest(models.Model):
    _name = 'taghini.harvest'
    _description = 'Abattoir / Harvest Batch'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc'

    name = fields.Char(string='Harvest Reference', required=True, copy=False, readonly=True, default='New')
    date = fields.Date(string='Harvest Date', default=fields.Date.context_today, required=True)

    flock_type = fields.Selection([
        ('broiler', 'Commercial Broiler Flock'),
        ('breeder', 'Breeder Pen Series (Spent Hens)'),
    ], string='Flock Type', default='broiler', required=True, tracking=True)

    company_id = fields.Many2one('res.company', string='Company', compute='_compute_origin_info', store=True, readonly=True)
    farm_id = fields.Many2one('taghini.farm', string='Farm', compute='_compute_origin_info', store=True, readonly=True)
    abattoir_id = fields.Many2one(
        'taghini.abattoir', string='Destination Abattoir',
        check_company=False, tracking=True,
        help="Abattoir receiving these birds. Auto-filled from the Farm's Default Abattoir."
    )
    # Link to Farm
    flock_id = fields.Many2one('taghini.flock', string='Source Broiler Batch', required=False, domain=[('state', '=', 'active')])
    breeder_flock_id = fields.Many2one('taghini.breeder.flock', string='Source Breeder Pen Series', required=False, domain=[('state', '=', 'active')])
    pen_id = fields.Many2one('taghini.pen', string='Source Pen', compute='_compute_origin_info', store=True)

    # --- INPUT METRICS (At Dispatch) ---
    available_birds = fields.Integer(string='Available Live Birds', compute='_compute_available_birds')
    birds_received = fields.Integer(string='Birds Dispatched (Head)', help="Number of live birds dispatched from pen to abattoir")
    total_live_weight = fields.Float(string='Total Live Weight (Kg)', help="Total weight of truck/crates")
    
    avg_harvest_weight_g = fields.Float(string='Avg Body Weight (g)', compute='_compute_avg_weight', store=True)

    # --- QUALITY SCORES (The "Look and Feel") ---
    feather_condition = fields.Selection([
        ('excellent', 'Excellent (Clean/Full)'),
        ('good', 'Good'),
        ('fair', 'Fair (Some dirt/patches)'),
        ('poor', 'Poor (Dirty/Bare)')
    ], string='Feather Condition', default='good', tracking=True)
    
    visual_quality = fields.Selection([
        ('premium', 'Premium (Uniform/Healthy)'),
        ('standard', 'Standard'),
        ('irregular', 'Irregular Sizes'),
        ('rejected', 'Many Rejects')
    ], string='Visual Look & Feel', default='standard', tracking=True)
    
    notes = fields.Text(string='Abattoir Notes')

    # --- PERFORMANCE SUMMARY (Auto-Calculated from Log) ---
    total_feed_consumed_kg = fields.Float(string='Total Feed Consumed (Kg)', compute='_compute_performance', store=True)
    total_meds_count = fields.Integer(string='Medication Days', compute='_compute_performance', store=True, help="Count of days meds were applied")
    
    # THE GOLDEN METRIC: Feed Conversion Ratio (FCR)
    fcr = fields.Float(string='FCR (Conversion)', compute='_compute_performance', store=True, 
                       help="Feed Conversion Ratio: Kg of Feed needed to produce 1 Kg of Meat. Lower is better.")

    state = fields.Selection([
        ('draft', 'Draft'),
        ('dispatched', 'Dispatched (In Transit)'),
        ('received', 'Received at Abattoir'),
        ('processing', 'Processing'),
        ('done', 'Completed'),
        ('cancelled', 'Cancelled'),
    ], string='Status', default='draft', tracking=True)

    move_id = fields.Many2one('stock.move', string='Dispatch Stock Move', readonly=True)
    transit_location_id = fields.Many2one('stock.location', string='Transit Location', readonly=True)

    # === TASK C2: Unrecorded birds display on Harvest form ===
    unrecorded_birds = fields.Integer(
        string='Unrecorded / Missing Birds',
        compute='_compute_unrecorded', store=True,
        help=(
            "Birds placed in pen − total mortality − total harvested. "
            "If > 0, there are birds missing from records. "
            "An alert is sent to the MD when this is non-zero after harvest."
        )
    )

    @api.depends('flock_type', 'flock_id', 'flock_id.current_birds',
                 'breeder_flock_id', 'breeder_flock_id.current_females', 'breeder_flock_id.current_males')
    def _compute_available_birds(self):
        for rec in self:
            if rec.flock_type == 'breeder' and rec.breeder_flock_id:
                rec.available_birds = max((rec.breeder_flock_id.current_females or 0) + (rec.breeder_flock_id.current_males or 0), 0)
            elif rec.flock_id:
                rec.available_birds = max(rec.flock_id.current_birds or 0, 0)
            else:
                rec.available_birds = 0

    @api.depends('flock_type', 'flock_id', 'breeder_flock_id')
    def _compute_origin_info(self):
        for rec in self:
            if rec.flock_type == 'breeder' and rec.breeder_flock_id:
                rec.company_id = rec.breeder_flock_id.company_id
                rec.farm_id = rec.breeder_flock_id.farm_id
                rec.pen_id = rec.breeder_flock_id.pen_id
            elif rec.flock_id:
                rec.company_id = rec.flock_id.company_id
                rec.farm_id = rec.flock_id.farm_id
                rec.pen_id = rec.flock_id.pen_model_id
            else:
                rec.company_id = False
                rec.farm_id = False
                rec.pen_id = False

    @api.depends('flock_type', 'flock_id', 'flock_id.quantity_placed',
                 'flock_id.log_ids.mortality', 'flock_id.log_ids.harvested_qty',
                 'breeder_flock_id', 'breeder_flock_id.initial_females', 'breeder_flock_id.initial_males',
                 'breeder_flock_id.state',
                 'breeder_flock_id.harvest_ids.birds_received', 'breeder_flock_id.harvest_ids.state',
                 'breeder_flock_id.pen_log_ids.female_mortality', 'breeder_flock_id.pen_log_ids.male_mortality',
                 'breeder_flock_id.pen_log_ids.female_culls', 'breeder_flock_id.pen_log_ids.male_culls',
                 'birds_received', 'state')
    def _compute_unrecorded(self):
        for record in self:
            if record.flock_type == 'breeder' and record.breeder_flock_id:
                placed = (record.breeder_flock_id.initial_females or 0) + (record.breeder_flock_id.initial_males or 0)
                logs = record.breeder_flock_id.pen_log_ids
                total_dead = sum(logs.mapped('female_mortality')) + sum(logs.mapped('male_mortality')) + sum(logs.mapped('female_culls')) + sum(logs.mapped('male_culls'))
                done_harvests = self.search([
                    ('breeder_flock_id', '=', record.breeder_flock_id.id),
                    ('state', '=', 'done'),
                ])
                total_harvested = sum(done_harvests.mapped('birds_received'))
                if record.state != 'done':
                    total_harvested += (record.birds_received or 0)
                remaining = placed - total_dead - total_harvested
                record.unrecorded_birds = abs(remaining) if (remaining < 0 or record.breeder_flock_id.state == 'closed') else 0
            elif record.flock_id:
                placed = record.flock_id.quantity_placed or 0
                total_dead = sum(record.flock_id.log_ids.mapped('mortality'))
                total_harvested = sum(record.flock_id.log_ids.mapped('harvested_qty'))
                remaining = placed - total_dead - total_harvested
                record.unrecorded_birds = abs(remaining) if (remaining < 0 or record.state == 'done') else 0
            else:
                record.unrecorded_birds = 0

    # --- COMPUTATIONS ---
    @api.depends('birds_received', 'total_live_weight')
    def _compute_avg_weight(self):
        for record in self:
            if record.birds_received > 0:
                # Result in Grams
                record.avg_harvest_weight_g = (record.total_live_weight * 1000) / record.birds_received
            else:
                record.avg_harvest_weight_g = 0.0

    @api.depends('flock_type', 'flock_id', 'breeder_flock_id', 'total_live_weight')
    def _compute_performance(self):
        for record in self:
            if record.flock_type == 'breeder' and record.breeder_flock_id:
                logs = record.breeder_flock_id.pen_log_ids
                total_feed_kg = sum(logs.mapped('female_feed_kg')) + sum(logs.mapped('male_feed_kg'))
                record.total_feed_consumed_kg = total_feed_kg
                record.total_meds_count = len(logs.filtered(lambda l: l.danger_count > 0 or l.post_mortem_done))
                if record.total_live_weight > 0:
                    record.fcr = record.total_feed_consumed_kg / record.total_live_weight
                else:
                    record.fcr = 0.0
            elif record.flock_id:
                # 1. Sum Feed from Logs (Stored in Grams, convert to Kg)
                total_feed_g = sum(record.flock_id.log_ids.mapped('feed_consumed_g'))
                record.total_feed_consumed_kg = total_feed_g / 1000.0
                
                # 2. Count Meds
                med_logs = record.flock_id.log_ids.filtered(lambda l: l.medication_line_ids or l.medication_product_id or l.vaccine_name)
                record.total_meds_count = len(med_logs)

                # 3. Calculate FCR (Total Feed Kg / Total Live Weight Kg)
                if record.total_live_weight > 0:
                    record.fcr = record.total_feed_consumed_kg / record.total_live_weight
                else:
                    record.fcr = 0.0
            else:
                record.total_feed_consumed_kg = 0.0
                record.total_meds_count = 0
                record.fcr = 0.0

    @api.onchange('flock_type', 'flock_id', 'breeder_flock_id')
    def _onchange_flock_default_abattoir(self):
        for rec in self:
            if not rec.abattoir_id:
                farm = rec.breeder_flock_id.farm_id if rec.flock_type == 'breeder' else rec.flock_id.farm_id
                rec.abattoir_id = farm.default_abattoir_id if farm and farm.default_abattoir_id else False

    @api.model_create_multi
    def create(self, vals_list):
        """ Overridden to generate Sequence Number for every record in the list """
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('taghini.harvest') or 'New'
            if not vals.get('abattoir_id'):
                if vals.get('flock_type', 'broiler') == 'breeder' and vals.get('breeder_flock_id'):
                    bf = self.env['taghini.breeder.flock'].browse(vals['breeder_flock_id'])
                    if bf.farm_id.default_abattoir_id:
                        vals['abattoir_id'] = bf.farm_id.default_abattoir_id.id
                elif vals.get('flock_id'):
                    flk = self.env['taghini.flock'].browse(vals['flock_id'])
                    if flk.farm_id.default_abattoir_id:
                        vals['abattoir_id'] = flk.farm_id.default_abattoir_id.id
        return super(FarmHarvest, self).create(vals_list)

    def unlink(self):
        for record in self:
            if record.state in ('dispatched', 'received', 'done'):
                raise UserError(_("You cannot delete a Harvest record that has already been dispatched or received."))
        return super().unlink()

    def action_confirm_harvest(self):
        """
        Step 1 of 2-Step Farm-to-Abattoir Handshake (Farm Dispatch):
        1. Validates available birds in Pen Location (no negative stock).
        2. Moves dispatched birds from Pen Location -> Transit Location.
        3. Updates Daily Log (broilers) and marks Harvest as 'dispatched'.
        4. Closes Pen Series only if remaining live birds == 0.
        """
        self.ensure_one()
        if self.state != 'draft':
            raise UserError(_("Only a Draft harvest can be dispatched."))
        if self.birds_received <= 0:
            raise UserError(_("Birds Dispatched must be greater than zero."))

        if self.flock_type == 'breeder':
            if not self.breeder_flock_id:
                raise UserError(_("Please select a Source Breeder Pen Series."))
            bird_template = self.breeder_flock_id.batch_id.bird_variant_id
            product = bird_template.product_variant_id or bird_template.product_variant_ids[:1]
            if not product:
                raise UserError(_("The Breeder Batch does not have a Bird Variant Product."))
            source_loc = self.pen_id.location_id
            farm = self.breeder_flock_id.farm_id
            lot = self.breeder_flock_id.batch_id.lot_id
            batch_vals = {'breeder_batch_id': self.breeder_flock_id.batch_id.id}
            source_picking = self.breeder_flock_id.batch_id.picking_id
            abattoir = self.abattoir_id or farm.default_abattoir_id
        else:
            if not self.flock_id:
                raise UserError(_("Please select a Source Batch."))
            if not self.flock_id.product_id:
                raise UserError(_("The Flock does not have a Product defined."))
            product = self.flock_id.product_id
            source_loc = self.pen_id.location_id
            farm = self.flock_id.pen_model_id.farm_id
            lot = self.flock_id.batch_id.lot_id
            batch_vals = {'chicken_batch_id': self.flock_id.batch_id.id}
            source_picking = self.flock_id.batch_id.picking_id
            abattoir = self.abattoir_id or farm.default_abattoir_id

        if not abattoir or not abattoir.abattoir_location_id:
            raise UserError(_(
                "Destination Abattoir Location is missing. "
                "Select a Destination Abattoir on the Harvest or configure a Default Abattoir on the Farm."
            ))

        if self.birds_received > self.available_birds:
            raise UserError(_(
                "Cannot dispatch %(qty)s birds: only %(avail)s live birds are available in this pen."
            ) % {'qty': f"{self.birds_received:,}", 'avail': f"{self.available_birds:,}"})

        Quant = self.env['stock.quant']
        quant_domain = [('location_id', 'child_of', source_loc.id), ('product_id', '=', product.id)]
        if lot:
            quant_domain.append(('lot_id', '=', lot.id))
        phys_avail = sum(Quant.search(quant_domain).mapped('quantity'))
        if phys_avail < self.birds_received:
            raise UserError(_(
                "Insufficient physical stock in Pen Location '%(loc)s'!\n"
                "Available in Inventory: %(avail)s | Dispatched: %(qty)s."
            ) % {'loc': source_loc.display_name, 'avail': f"{int(phys_avail):,}", 'qty': f"{self.birds_received:,}"})

        transit_loc = farm._get_or_create_transit_location()
        src_company = source_loc.company_id or self.company_id

        move = self.env['stock.move'].sudo().create({
            'description_picking': f"Harvest Dispatch {self.name} - {product.display_name}",
            'product_id': product.id,
            'product_uom_qty': self.birds_received,
            'product_uom': product.uom_id.id,
            'location_id': source_loc.id,
            'location_dest_id': transit_loc.id,
            'date': self.date,
            'company_id': src_company.id,
            'origin': self.name,
            'farm_id': farm.id,
            'pen_id': self.pen_id.id,
            'source_picking_id': source_picking.id if source_picking else False,
            'farm_tx_type': 'harvest_dispatch',
            'state': 'draft',
            **batch_vals,
        })
        move._action_confirm()
        move._action_assign()
        if move.move_line_ids:
            for line in move.move_line_ids:
                line.quantity = line.quantity_product_uom
                if lot and not line.lot_id:
                    line.lot_id = lot.id
        else:
            self.env['stock.move.line'].sudo().create({
                'move_id': move.id,
                'product_id': move.product_id.id,
                'product_uom_id': move.product_uom.id,
                'location_id': move.location_id.id,
                'location_dest_id': move.location_dest_id.id,
                'lot_id': lot.id if lot else False,
                'quantity': self.birds_received,
            })
        move.picked = True
        move._action_done()

        self.move_id = move.id
        self.transit_location_id = transit_loc.id
        self.state = 'dispatched'

        if self.flock_type == 'breeder':
            flock = self.breeder_flock_id
            flock._compute_counts()
            remaining = (flock.current_females or 0) + (flock.current_males or 0)
            if remaining <= 0:
                flock.write({'state': 'closed'})
                self._check_and_alert_md_harvest()
                msg = _("%(qty)d spent breeders dispatched to Transit. Flock %(flock)s closed.") % {'qty': self.birds_received, 'flock': flock.name}
            else:
                msg = _("%(qty)d spent breeders dispatched to Transit. %(rem)d bird(s) remaining in %(flock)s.") % {'qty': self.birds_received, 'rem': remaining, 'flock': flock.name}
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Breeder Harvest Dispatched'),
                    'message': msg,
                    'type': 'success',
                    'sticky': False,
                }
            }

        self._check_and_alert_md_harvest()

        existing_log = self.env['taghini.daily.log'].search([
            ('flock_id', '=', self.flock_id.id),
            ('date', '=', self.date)
        ], limit=1)

        if existing_log:
            existing_log.write({
                'harvested_qty': existing_log.harvested_qty + self.birds_received,
                'harvested_weight': existing_log.harvested_weight + self.total_live_weight,
                'state': 'done',
                'remarks': f"{existing_log.remarks or ''}\nHarvest Dispatch: {self.name} ({self.birds_received} birds)"
            })
        else:
            self.env['taghini.daily.log'].create({
                'flock_id': self.flock_id.id,
                'date': self.date,
                'harvested_qty': self.birds_received,
                'harvested_weight': self.total_live_weight,
                'state': 'done',
                'remarks': f"Harvest Dispatch Reference: {self.name}"
            })

        self.flock_id._compute_current_birds()
        if self.flock_id.current_birds <= 0:
            self.flock_id.write({'state': 'closed'})

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Harvest Dispatched'),
                'message': _("%d birds dispatched to Transit awaiting Abattoir verification.") % self.birds_received,
                'type': 'success',
                'sticky': False,
            }
        }


    def _check_and_alert_md_harvest(self):
        """
        Task C3: After harvest, compute unrecorded birds and send alert to MD if non-zero.
        """
        self.ensure_one()
        if self.flock_type == 'breeder':
            flock = self.breeder_flock_id
            if not flock:
                return
            placed = (flock.initial_females or 0) + (flock.initial_males or 0)
            logs = flock.pen_log_ids
            total_dead = sum(logs.mapped('female_mortality')) + sum(logs.mapped('male_mortality')) + sum(logs.mapped('female_culls')) + sum(logs.mapped('male_culls'))
            total_harvested = sum(self.search([
                ('breeder_flock_id', '=', flock.id),
                ('state', '=', 'done'),
            ]).mapped('birds_received'))
            farm = flock.farm_id
        else:
            flock = self.flock_id
            if not flock:
                return
            placed = flock.quantity_placed or 0
            total_dead = sum(flock.log_ids.mapped('mortality'))
            total_harvested = sum(flock.log_ids.mapped('harvested_qty'))
            farm = flock.pen_model_id.farm_id

        total_accounted = total_dead + total_harvested
        unrecorded = placed - total_accounted

        if unrecorded != 0:
            md_user = farm.md_user_id if farm else self.env['res.users']
            if not md_user:
                manager_group = self.env.ref('chicken_farm_module.group_taghini_farm_manager', raise_if_not_found=False)
                md_user = manager_group.user_ids[:1] if manager_group else self.env['res.users']

            if md_user:
                body = _(
                    "<b>⚠️ Unrecorded/Unaccounted Birds — Farm Harvest Alert</b><br/>"
                    "Harvest: <b>%(harvest)s</b> | Farm: <b>%(farm)s</b><br/>"
                    "Birds Placed in Pen: <b>%(placed)d</b><br/>"
                    "Total Mortality/Culls: <b>%(dead)d</b><br/>"
                    "Total Harvested: <b>%(harvested)d</b><br/>"
                    "<b style='color:red;'>Unrecorded/Unaccounted: %(unrecorded)d birds</b><br/>"
                    "Please investigate immediately."
                ) % {
                    'harvest': self.name,
                    'farm': farm.name if farm else 'N/A',
                    'placed': placed,
                    'dead': total_dead,
                    'harvested': total_harvested,
                    'unrecorded': abs(unrecorded),
                }
                self.message_post(
                    body=body,
                    message_type='comment',
                    subtype_xmlid='mail.mt_comment',
                    partner_ids=md_user.mapped('partner_id').ids,
                )
