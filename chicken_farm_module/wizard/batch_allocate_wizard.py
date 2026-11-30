from odoo import api, fields, models, _
from odoo.exceptions import UserError


class BatchAllocateWizard(models.TransientModel):
    _name = 'taghini.batch.allocate.wizard'
    _description = 'Allocate Batch Birds to Pens (Draft)'

    batch_type = fields.Selection([
        ('broiler', 'Broiler'),
        ('breeder', 'Breeder'),
    ], string='Batch Type', required=True, default='broiler')

    chicken_batch_id = fields.Many2one('taghini.chicken.batch', string='Broiler Batch')
    breeder_batch_id = fields.Many2one('taghini.breeder.batch', string='Breeder Batch')
    farm_id = fields.Many2one('taghini.farm', string='Farm', required=True)
    placement_date = fields.Date(string='Placement Date', default=fields.Date.context_today, required=True)

    product_id = fields.Many2one(
        'product.product', string='Bird Variant',
        domain="[('product_tmpl_id.bird_variant', '=', True)]"
    )
    standard_id = fields.Many2one(
        'taghini.farm.standard', string='Growth Profile',
        domain="[('standard_type', '=', 'broiler')]"
    )

    available_qty = fields.Integer(string='Available Unallocated Birds', compute='_compute_available')
    available_female_qty = fields.Integer(string='Available Females', compute='_compute_available')
    available_male_qty = fields.Integer(string='Available Males', compute='_compute_available')
    total_planned_qty = fields.Integer(string='Total Planned Allocation', compute='_compute_planned')

    line_ids = fields.One2many('taghini.batch.allocate.wizard.line', 'wizard_id', string='Pen Allocations')

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if res.get('chicken_batch_id'):
            batch = self.env['taghini.chicken.batch'].browse(res['chicken_batch_id'])
            if batch.farm_id and not res.get('farm_id'):
                res['farm_id'] = batch.farm_id.id
            if batch.product_id and not res.get('product_id'):
                res['product_id'] = batch.product_id.id
            if not res.get('standard_id'):
                std = self.env['taghini.farm.standard'].search([('standard_type', '=', 'broiler')], limit=1)
                if std:
                    res['standard_id'] = std.id
        elif res.get('breeder_batch_id'):
            batch = self.env['taghini.breeder.batch'].browse(res['breeder_batch_id'])
            if batch.farm_id and not res.get('farm_id'):
                res['farm_id'] = batch.farm_id.id
        return res

    @api.depends('batch_type', 'chicken_batch_id.remaining_quantity',
                 'breeder_batch_id.remaining_female_qty', 'breeder_batch_id.remaining_male_qty')
    def _compute_available(self):
        for rec in self:
            if rec.batch_type == 'breeder' and rec.breeder_batch_id:
                rec.available_female_qty = rec.breeder_batch_id.remaining_female_qty
                rec.available_male_qty = rec.breeder_batch_id.remaining_male_qty
                rec.available_qty = rec.available_female_qty + rec.available_male_qty
            elif rec.chicken_batch_id:
                rec.available_female_qty = 0
                rec.available_male_qty = 0
                rec.available_qty = rec.chicken_batch_id.remaining_quantity
            else:
                rec.available_female_qty = 0
                rec.available_male_qty = 0
                rec.available_qty = 0

    @api.depends('line_ids.total_birds')
    def _compute_planned(self):
        for rec in self:
            rec.total_planned_qty = sum(rec.line_ids.mapped('total_birds'))

    def action_create_allocations(self):
        """Create draft pen series records without moving stock yet."""
        self.ensure_one()
        active_lines = self.line_ids.filtered(lambda l: l.total_birds > 0)
        if not active_lines:
            raise UserError(_("Please add at least one pen allocation with a positive bird quantity."))

        seen_pens = set()
        for line in active_lines:
            if line.pen_id.id in seen_pens:
                raise UserError(_("Pen '%s' is listed more than once.") % line.pen_id.display_name)
            seen_pens.add(line.pen_id.id)
            if line.pen_id.capacity > 0 and line.total_birds > line.pen_id.capacity:
                raise UserError(_(
                    "Allocation Exceeds Pen Capacity!\n\n"
                    "Pen '%(pen)s' has a maximum capacity of %(cap)s birds, "
                    "but you entered %(qty)s birds."
                ) % {
                    'pen': line.pen_id.display_name,
                    'cap': f"{line.pen_id.capacity:,}",
                    'qty': f"{line.total_birds:,}",
                })

        if self.batch_type == 'broiler':
            if not self.chicken_batch_id:
                raise UserError(_("Source Broiler Batch is required."))
            if not self.product_id:
                raise UserError(_("Please select the Bird Variant."))
            if not self.standard_id:
                raise UserError(_("Please select a Growth Profile."))
            total = sum(active_lines.mapped('quantity_placed'))
            if total > self.chicken_batch_id.remaining_quantity:
                raise UserError(_(
                    "Total planned allocation (%(tot)s) exceeds unallocated batch quantity (%(rem)s)."
                ) % {'tot': f"{total:,}", 'rem': f"{self.chicken_batch_id.remaining_quantity:,}"})

            created = self.env['taghini.flock']
            for line in active_lines:
                created |= self.env['taghini.flock'].create({
                    'name': f"Batch - {line.pen_id.name} - {self.placement_date}",
                    'batch_id': self.chicken_batch_id.id,
                    'pen_model_id': line.pen_id.id,
                    'product_id': self.product_id.id,
                    'standard_id': self.standard_id.id,
                    'start_date': self.placement_date,
                    'breed': self.chicken_batch_id.breed or 'Ross 308',
                    'quantity_placed': line.quantity_placed,
                    'state': 'draft',
                })
            res_model = 'taghini.flock'
        else:
            if not self.breeder_batch_id:
                raise UserError(_("Source Breeder Batch is required."))
            tot_f = sum(active_lines.mapped('initial_females'))
            tot_m = sum(active_lines.mapped('initial_males'))
            if tot_f > self.breeder_batch_id.remaining_female_qty:
                raise UserError(_(
                    "Total planned females (%(tot)s) exceed unallocated females (%(rem)s)."
                ) % {'tot': f"{tot_f:,}", 'rem': f"{self.breeder_batch_id.remaining_female_qty:,}"})
            if tot_m > self.breeder_batch_id.remaining_male_qty:
                raise UserError(_(
                    "Total planned males (%(tot)s) exceed unallocated males (%(rem)s)."
                ) % {'tot': f"{tot_m:,}", 'rem': f"{self.breeder_batch_id.remaining_male_qty:,}"})

            created = self.env['taghini.breeder.flock']
            for line in active_lines:
                created |= self.env['taghini.breeder.flock'].create({
                    'batch_id': self.breeder_batch_id.id,
                    'pen_id': line.pen_id.id,
                    'start_date': self.placement_date,
                    'initial_females': line.initial_females,
                    'initial_males': line.initial_males,
                    'state': 'draft',
                })
            res_model = 'taghini.breeder.flock'

        return {
            'name': _('Draft Pen Allocations (Ready to Activate)'),
            'type': 'ir.actions.act_window',
            'res_model': res_model,
            'view_mode': 'list,form',
            'domain': [('id', 'in', created.ids)],
            'target': 'current',
        }


class BatchAllocateWizardLine(models.TransientModel):
    _name = 'taghini.batch.allocate.wizard.line'
    _description = 'Batch Pen Allocation Wizard Line'

    wizard_id = fields.Many2one('taghini.batch.allocate.wizard', required=True, ondelete='cascade')
    batch_type = fields.Selection(related='wizard_id.batch_type')
    farm_id = fields.Many2one(related='wizard_id.farm_id')
    pen_id = fields.Many2one(
        'taghini.pen', string='Pen / House', required=True,
        domain="[('farm_id', '=', farm_id)]"
    )
    pen_capacity = fields.Integer(related='pen_id.capacity', string='Pen Capacity', readonly=True)
    quantity_placed = fields.Integer(string='Birds to Allocate', default=0)
    initial_females = fields.Integer(string='Females', default=0)
    initial_males = fields.Integer(string='Males', default=0)
    total_birds = fields.Integer(string='Total Birds', compute='_compute_total_birds')

    @api.depends('batch_type', 'quantity_placed', 'initial_females', 'initial_males')
    def _compute_total_birds(self):
        for line in self:
            if line.batch_type == 'breeder':
                line.total_birds = (line.initial_females or 0) + (line.initial_males or 0)
            else:
                line.total_birds = line.quantity_placed or 0
