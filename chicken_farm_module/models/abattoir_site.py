from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class TaghiniAbattoir(models.Model):
    _name = 'taghini.abattoir'
    _description = 'Abattoir Site'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name asc'

    name = fields.Char(string='Abattoir Name', required=True, tracking=True)
    code = fields.Char(
        string='Abattoir Code / ID',
        copy=False,
        default='New',
        help="Unique identifier or short code, e.g. ABT/2026/001."
    )
    active = fields.Boolean(default=True)

    company_id = fields.Many2one(
        'res.company', string='Company', required=True,
        default=lambda self: self.env.company, tracking=True
    )

    warehouse_id = fields.Many2one(
        'stock.warehouse', string='Warehouse',
        domain="[('company_id', '=', company_id)]",
        required=True, tracking=True,
        help="The warehouse that represents this abattoir. Drives intake, production, and cold-room stock moves."
    )

    stock_location_id = fields.Many2one(
        'stock.location', string='Main Stock Location',
        related='warehouse_id.lot_stock_id', store=True, readonly=True,
        help="Automatically set from the abattoir warehouse."
    )

    abattoir_location_id = fields.Many2one(
        'stock.location', string='Live Bird Intake Location',
        domain="[('usage', '=', 'internal')]", check_company=False,
        tracking=True,
        help="Where live birds are transferred on harvest."
    )
    wip_location_id = fields.Many2one(
        'stock.location', string='Processing / WIP Location',
        domain="[('usage', '=', 'internal')]", check_company=False,
        tracking=True,
        help="Work-in-progress location while birds are being slaughtered and cut."
    )
    storage_location_id = fields.Many2one(
        'stock.location', string='Storage / Freezer Location',
        domain="[('usage', '=', 'internal')]", check_company=False,
        tracking=True,
        help="Default destination where finished meat products are posted after abattoir processing."
    )
    byproduct_location_id = fields.Many2one(
        'stock.location', string='By-Products Location',
        domain="[('usage', '=', 'internal')]", check_company=False,
        tracking=True,
        help="Location for recoverable by-products / residuals (e.g. gizzards, feet, offal)."
    )
    waste_location_id = fields.Many2one(
        'stock.location', string='Processing Waste Location',
        domain="[('usage', '=', 'inventory')]", check_company=False,
        help="Virtual scrap/loss location for processing waste."
    )
    processing_loss_threshold_pct = fields.Float(
        string='Max Normal Processing Loss (%)',
        default=35.0,
        help="If processing weight loss % exceeds this threshold, Manager approval is required before posting to stock."
    )
    cold_room_location_id = fields.Many2one(
        'stock.location', string='Cold Room Location',
        domain="[('usage', '=', 'internal')]", check_company=False,
        tracking=True,
        help="Selling-point cold room location."
    )
    freezer_location_id = fields.Many2one(
        'stock.location', string='Freezer Location',
        domain="[('usage', '=', 'internal')]", check_company=False,
        tracking=True,
        help="Deep freezer location for long-term storage."
    )
    doa_location_id = fields.Many2one(
        'stock.location', string='DOA / Reception Scrap Location',
        domain="[('usage', '=', 'inventory')]", check_company=False,
        help="Virtual scrap location for birds Dead on Arrival at abattoir reception."
    )
    transit_loss_location_id = fields.Many2one(
        'stock.location', string='Transit Variance Loss Location',
        domain="[('usage', '=', 'inventory')]", check_company=False,
        help="Virtual scrap/adjustment location for approved farm-to-abattoir transit variances."
    )

    manager_id = fields.Many2one(
        'res.users', string='Abattoir Manager', tracking=True,
        domain="[('company_ids', 'in', company_id)]"
    )
    user_ids = fields.Many2many(
        'res.users', 'taghini_abattoir_user_rel', 'abattoir_id', 'user_id',
        string='Assigned Users',
        help="Users permitted to operate at this abattoir."
    )

    notes = fields.Text(string='Notes')

    @api.constrains('code')
    def _check_unique_code(self):
        for rec in self:
            if rec.code and rec.code != 'New':
                dup = self.search_count([('id', '!=', rec.id), ('code', '=', rec.code)])
                if dup:
                    raise ValidationError(_("Abattoir Code '%s' must be unique.") % rec.code)

    @api.onchange('warehouse_id')
    def _onchange_warehouse_id(self):
        if self.warehouse_id and self.warehouse_id.lot_stock_id:
            if not self.abattoir_location_id:
                self.abattoir_location_id = self.warehouse_id.lot_stock_id
            if not self.storage_location_id:
                self.storage_location_id = self.warehouse_id.lot_stock_id

    def _get_or_create_inventory_scrap_loc(self, field_name, loc_name):
        self.ensure_one()
        if self[field_name]:
            return self[field_name]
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

    def _get_or_create_doa_location(self):
        return self._get_or_create_inventory_scrap_loc('doa_location_id', 'Abattoir DOA Mortality')

    def _get_or_create_transit_loss_location(self):
        return self._get_or_create_inventory_scrap_loc('transit_loss_location_id', 'Farm-to-Abattoir Transit Loss')

    def _get_or_create_waste_location(self):
        return self._get_or_create_inventory_scrap_loc('waste_location_id', 'Abattoir Processing Waste')

    def _get_or_create_internal_loc(self, field_name, loc_name):
        self.ensure_one()
        if self[field_name]:
            return self[field_name]
        parent_loc = self.warehouse_id.view_location_id or self.warehouse_id.lot_stock_id.location_id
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

    def _get_or_create_wip_location(self):
        return self._get_or_create_internal_loc('wip_location_id', 'Abattoir Processing / WIP')

    def _get_or_create_byproduct_location(self):
        return self._get_or_create_internal_loc('byproduct_location_id', 'Abattoir By-Products')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('code', 'New') == 'New':
                vals['code'] = self.env['ir.sequence'].next_by_code('taghini.abattoir.site') or 'New'
        return super().create(vals_list)
