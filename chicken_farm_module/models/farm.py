from odoo import models, fields, api, _
from odoo.exceptions import UserError


class TaghiniFarm(models.Model):
    _name = 'taghini.farm'
    _description = 'Farm Site'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    name = fields.Char(string='Farm Name', required=True, tracking=True)
    code = fields.Char(string='Farm Code / ID', copy=False, default='New', help="Unique identifier or short code for reports, e.g. FRM/2026/001.")
    farm_type = fields.Selection([
        ('broiler', 'Broiler'),
        ('breeder', 'Breeder'),
        ('mixed', 'Mixed'),
    ], string='Farm Type', default='broiler', required=True, tracking=True)
    active = fields.Boolean(default=True)

    company_id = fields.Many2one(
        'res.company', string='Company', required=True,
        default=lambda self: self.env.company, tracking=True
    )

    # === THE CORE LINK: Farm → Warehouse ===
    warehouse_id = fields.Many2one(
        'stock.warehouse', string='Warehouse',
        domain="[('company_id', '=', company_id)]",
        required=True, tracking=True,
        help="The warehouse that represents this farm. All feed and medication "
             "stock moves will draw from this warehouse's main stock location."
    )

    # Auto-derived locations from warehouse (no manual entry needed)
    stock_location_id = fields.Many2one(
        'stock.location', string='Main Stock Location',
        related='warehouse_id.lot_stock_id', store=True, readonly=True,
        help="Automatically set from the warehouse. Feed and meds are drawn from here."
    )
    receiving_location_id = fields.Many2one(
        'stock.location', string='Farm Receiving / Holding Location',
        domain="[('usage', '=', 'internal'), ('company_id', 'in', [company_id, False])]",
        tracking=True,
        help="Holding location where newly procured/received birds arrive before pen allocation."
    )
    mortality_location_id = fields.Many2one(
        'stock.location', string='Mortality Scrap Location',
        domain="[('usage', '=', 'inventory'), ('company_id', 'in', [company_id, False])]",
        help="Virtual scrap location for recording pen bird mortality."
    )
    culling_location_id = fields.Many2one(
        'stock.location', string='Culling Scrap Location',
        domain="[('usage', '=', 'inventory'), ('company_id', 'in', [company_id, False])]",
        help="Virtual scrap location for approved culling / sex-error removals."
    )
    transit_location_id = fields.Many2one(
        'stock.location', string='Harvest Transit Location',
        domain="[('usage', '=', 'transit'), ('company_id', 'in', [company_id, False])]",
        help="Transit location holding birds dispatched from farm pens until abattoir receipt is confirmed."
    )
    egg_room_location_id = fields.Many2one(
        'stock.location', string='Egg Room Location',
        domain="[('usage', '=', 'internal'), ('company_id', 'in', [company_id, False])]",
        help="Storage location for breeder hatching and commercial eggs collected from pens."
    )
    hatchery_location_id = fields.Many2one(
        'stock.location', string='Hatchery Location',
        domain="[('usage', '=', 'internal'), ('company_id', 'in', [company_id, False])]",
        help="Destination location when hatching eggs are dispatched from Egg Room to Hatchery."
    )
    mortality_approval_threshold_pct = fields.Float(
        string='Daily Mortality Approval Threshold (%)',
        default=2.0,
        help="If daily mortality % exceeds this threshold, daily logs require Farm Manager approval before posting."
    )

    default_abattoir_id = fields.Many2one(
        'taghini.abattoir', string='Default Abattoir',
        check_company=False, tracking=True,
        help="Default abattoir this farm dispatches harvested birds to."
    )

    # Staff
    manager_id = fields.Many2one(
        'res.users', string='Farm Manager', tracking=True,
        domain="[('company_ids', 'in', company_id)]"
    )
    vet_id = fields.Many2one(
        'res.users', string='Veterinary Doctor', tracking=True,
        domain="[('company_ids', 'in', company_id)]"
    )
    # === TASK C5: MD (Managing Director) for alerts ===
    md_user_id = fields.Many2one(
        'res.users', string='Managing Director (MD)',
        tracking=True,
        domain="[('company_ids', 'in', company_id)]",
        help="Receives automatic alerts for unrecorded birds and abattoir discrepancies."
    )

    # === REQUIREMENT 5 & 6: Assign users to farms for access restriction ===
    user_ids = fields.Many2many(
        'res.users', 'taghini_farm_user_rel', 'farm_id', 'user_id',
        string='Assigned Employees / Users',
        help="Users listed here are allowed to perform operations on this farm. "
             "Farm managers and system admins bypass this restriction."
    )

    # Related pens
    pen_ids = fields.One2many('taghini.pen', 'farm_id', string='Pens / Houses')
    pen_count = fields.Integer(compute='_compute_counts', string='Pens')
    active_flock_count = fields.Integer(compute='_compute_counts', string='Active Flocks')
    total_birds = fields.Integer(compute='_compute_counts', string='Live Birds')

    notes = fields.Text(string='Notes')

    # -----------------------------------------------------------------------
    # Computed
    # -----------------------------------------------------------------------
    @api.depends('pen_ids', 'pen_ids.flock_ids', 'pen_ids.flock_ids.state',
                 'pen_ids.flock_ids.current_birds')
    def _compute_counts(self):
        for farm in self:
            farm.pen_count = len(farm.pen_ids)
            active_flocks = farm.pen_ids.flock_ids.filtered(lambda f: f.state == 'active')
            farm.active_flock_count = len(active_flocks)
            farm.total_birds = sum(active_flocks.mapped('current_birds'))

    # -----------------------------------------------------------------------
    # Smart-button actions
    # -----------------------------------------------------------------------
    def action_view_pens(self):
        self.ensure_one()
        return {
            'name': _('Pens in %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'taghini.pen',
            'view_mode': 'list,form',
            'domain': [('farm_id', '=', self.id)],
            'context': {'default_farm_id': self.id},
        }

    def action_view_flocks(self):
        self.ensure_one()
        flock_ids = self.pen_ids.flock_ids.ids
        return {
            'name': _('Flocks in %s') % self.name,
            'type': 'ir.actions.act_window',
            'res_model': 'taghini.flock',
            'view_mode': 'list,form',
            'domain': [('id', 'in', flock_ids)],
            'context': {},
        }

    def _get_or_create_receiving_location(self):
        """Return the farm's receiving location, creating one under its warehouse if missing."""
        self.ensure_one()
        if self.receiving_location_id:
            return self.receiving_location_id
        if not self.warehouse_id:
            raise UserError(_("Farm '%s' has no Warehouse configured.") % self.name)
        parent_loc = self.warehouse_id.view_location_id or self.warehouse_id.lot_stock_id.location_id
        loc = self.env['stock.location'].sudo().search([
            ('name', '=', 'Farm Receiving'),
            ('location_id', '=', parent_loc.id),
            ('usage', '=', 'internal'),
            ('company_id', 'in', [self.company_id.id, False]),
        ], limit=1)
        if not loc:
            loc = self.env['stock.location'].sudo().create({
                'name': 'Farm Receiving',
                'location_id': parent_loc.id,
                'usage': 'internal',
                'company_id': self.company_id.id,
            })
        self.receiving_location_id = loc.id
        return loc

    def _get_or_create_scrap_location(self, kind='mortality'):
        """Return a dedicated virtual scrap location for 'mortality' or 'culling'."""
        self.ensure_one()
        field_name = 'culling_location_id' if kind == 'culling' else 'mortality_location_id'
        existing = self[field_name]
        if existing:
            return existing
        loc_name = 'Farm Culling' if kind == 'culling' else 'Farm Mortality'
        loc = self.env['stock.location'].sudo().search([
            ('name', '=', loc_name),
            ('usage', '=', 'inventory'),
            ('company_id', 'in', [self.company_id.id, False]),
        ], limit=1)
        if not loc:
            parent_loc = self.env.ref('stock.stock_location_locations_virtual', raise_if_not_found=False)
            loc = self.env['stock.location'].sudo().create({
                'name': loc_name,
                'location_id': parent_loc.id if parent_loc else False,
                'usage': 'inventory',
                'company_id': self.company_id.id,
            })
        self[field_name] = loc.id
        return loc

    def _get_or_create_transit_location(self):
        """Return a transit location for farm-to-abattoir dispatches."""
        self.ensure_one()
        if self.transit_location_id:
            return self.transit_location_id
        loc = self.env['stock.location'].sudo().search([
            ('name', '=', 'Farm-to-Abattoir Transit'),
            ('usage', '=', 'transit'),
            ('company_id', 'in', [self.company_id.id, False]),
        ], limit=1)
        if not loc:
            loc = self.env['stock.location'].sudo().create({
                'name': 'Farm-to-Abattoir Transit',
                'usage': 'transit',
                'company_id': False,
            })
        self.transit_location_id = loc.id
        return loc

    def _get_or_create_egg_location(self, kind='egg_room'):
        """Return 'egg_room_location_id' or 'hatchery_location_id', creating under warehouse if missing."""
        self.ensure_one()
        field_name = 'hatchery_location_id' if kind == 'hatchery' else 'egg_room_location_id'
        if self[field_name]:
            return self[field_name]
        if not self.warehouse_id:
            raise UserError(_("Farm '%s' has no Warehouse configured.") % self.name)
        parent_loc = self.warehouse_id.view_location_id or self.warehouse_id.lot_stock_id.location_id
        loc_name = 'Hatchery' if kind == 'hatchery' else 'Egg Room'
        loc = self.env['stock.location'].sudo().search([
            ('name', '=', loc_name),
            ('location_id', '=', parent_loc.id),
            ('usage', '=', 'internal'),
            ('company_id', 'in', [self.company_id.id, False]),
        ], limit=1)
        if not loc:
            loc = self.env['stock.location'].sudo().create({
                'name': loc_name,
                'location_id': parent_loc.id,
                'usage': 'internal',
                'company_id': self.company_id.id,
            })
        self[field_name] = loc.id
        return loc

    # --- UNIQUE SEQUENCE ID & DISPLAY NAME ---
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('code') or vals.get('code') == 'New':
                vals['code'] = self.env['ir.sequence'].next_by_code('taghini.farm') or 'New'
        farms = super().create(vals_list)
        for farm in farms:
            if farm.warehouse_id and not farm.receiving_location_id:
                farm._get_or_create_receiving_location()
        return farms

    def _compute_display_name(self):
        for record in self:
            code = record.code
            name = record.name
            if code and code != 'New' and name and name != code:
                record.display_name = f"[{code}] {name}"
            else:
                record.display_name = name or code or _('New')

    def init(self):
        super().init()
        farms_without_code = self.search([
            '|', ('code', '=', False), ('code', '=', 'New')
        ], order='id asc')
        for farm in farms_without_code:
            seq_val = self.env['ir.sequence'].next_by_code('taghini.farm')
            farm.code = seq_val or f"FRM/{farm.id:03d}"
