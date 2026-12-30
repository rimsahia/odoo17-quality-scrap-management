from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_STATE_TRANSITION_CTX = '_qc_allow_state_transition'


class QualityInspection(models.Model):
    _name = 'quality.inspection'
    _description = 'Manufacturing Quality Inspection'
    _order = 'inspection_date desc, id desc'

    def _default_rejection_threshold(self):
        param = self.env['ir.config_parameter'].sudo().get_param(
            'quality_scrap_management.rejection_threshold', default='10.0'
        )
        try:
            return float(param)
        except (TypeError, ValueError):
            return 10.0

    name = fields.Char(
        string='Inspection Reference',
        required=True,
        copy=False,
        readonly=True,
        default='New',
    )
    production_id = fields.Many2one(
        'mrp.production',
        string='Manufacturing Order',
        required=True,
        ondelete='restrict',
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        related='production_id.product_id',
        store=True,
        readonly=True,
    )
    inspector_id = fields.Many2one(
        'res.users',
        string='Inspector',
        default=lambda self: self.env.user,
        required=True,
    )
    inspection_date = fields.Datetime(
        string='Inspection Date',
        default=fields.Datetime.now,
        required=True,
    )

    # Batch quantities & configurable threshold
    inspected_qty = fields.Float(string='Inspected Quantity', required=True, default=100.0)
    rejection_threshold = fields.Float(
        string='Rejection Threshold (%)',
        default=_default_rejection_threshold,
        required=True,
        help='Defect rate (%) at or above which the batch is classified as Rejected.',
    )
    defect_line_ids = fields.One2many(
        'quality.defect',
        'inspection_id',
        string='Defect Breakdown',
    )
    rejected_qty = fields.Float(
        string='Rejected Quantity (Scrap)',
        compute='_compute_quality_kpis',
        store=True,
    )
    accepted_qty = fields.Float(
        string='Accepted Quantity',
        compute='_compute_quality_kpis',
        store=True,
    )

    # KPIs
    defect_rate = fields.Float(
        string='Defect Rate (%)',
        compute='_compute_quality_kpis',
        store=True,
        digits=(16, 2),
    )
    yield_rate = fields.Float(
        string='First Pass Yield (%)',
        compute='_compute_quality_kpis',
        store=True,
        digits=(16, 2),
    )
    unit_cost = fields.Float(
        string='Unit Cost',
        related='product_id.standard_price',
        store=True,
        readonly=True,
    )
    scrap_cost = fields.Float(
        string='Estimated Scrap Cost',
        compute='_compute_quality_kpis',
        store=True,
        digits=(16, 2),
    )

    inspection_result = fields.Selection([
        ('accepted', 'Accepted'),
        ('partial', 'Partially Accepted'),
        ('rejected', 'Rejected'),
    ], string='Inspection Result', compute='_compute_quality_kpis', store=True)

    state = fields.Selection([
        ('draft', 'Draft'),
        ('done', 'Validated'),
    ], string='Status', default='draft', readonly=True, copy=False)

    scrap_id = fields.Many2one(
        'stock.scrap',
        string='Linked Scrap Order',
        readonly=True,
        copy=False,
    )
    scrap_state = fields.Selection(
        related='scrap_id.state',
        string='Scrap Status',
        readonly=True,
    )
    corrective_action = fields.Text(string='Corrective Action / Notes')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('state') and vals['state'] != 'draft':
                raise UserError(
                    'Inspections must be created in Draft state and validated via the Validate action.'
                )
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('quality.inspection') or 'QC-NEW'
        return super().create(vals_list)

    def write(self, vals):
        # Enforce state transitions strictly through action_validate() / action_reset_draft()
        if 'state' in vals and not self.env.context.get(_STATE_TRANSITION_CTX):
            raise UserError(
                'Direct modification of the inspection state is not allowed. '
                'Use the Validate Inspection or Reset to Draft buttons.'
            )

        allowed_when_done = {'scrap_id', 'state'}
        if not set(vals.keys()).issubset(allowed_when_done):
            for rec in self:
                if rec.state == 'done':
                    raise UserError(
                        'Validated inspection %s is locked and cannot be edited. '
                        'A Quality Manager must reset it to Draft first.' % rec.name
                    )

        if 'scrap_id' in vals and not self.env.context.get(_STATE_TRANSITION_CTX):
            for rec in self:
                if rec.scrap_id:
                    raise UserError(
                        'Cannot overwrite the linked Scrap Order on inspection %s.' % rec.name
                    )

        return super().write(vals)

    def unlink(self):
        for rec in self:
            if rec.state == 'done':
                raise UserError(
                    'Cannot delete a validated inspection (%s). Reset it to Draft first.' % rec.name
                )
        return super().unlink()

    @api.depends('inspected_qty', 'defect_line_ids.quantity', 'unit_cost', 'rejection_threshold')
    def _compute_quality_kpis(self):
        for rec in self:
            total_defects = sum(rec.defect_line_ids.mapped('quantity'))
            rec.rejected_qty = total_defects
            rec.accepted_qty = max(rec.inspected_qty - total_defects, 0.0)
            rec.scrap_cost = round(total_defects * rec.unit_cost, 2)

            if rec.inspected_qty > 0:
                rate = (total_defects / rec.inspected_qty) * 100.0
                rec.defect_rate = round(rate, 2)
                rec.yield_rate = round(max(100.0 - rate, 0.0), 2)
            else:
                rec.defect_rate = 0.0
                rec.yield_rate = 0.0

            if total_defects == 0:
                rec.inspection_result = 'accepted'
            elif rec.inspected_qty > 0 and rec.defect_rate < rec.rejection_threshold and total_defects < rec.inspected_qty:
                rec.inspection_result = 'partial'
            else:
                rec.inspection_result = 'rejected'

    @api.constrains('inspected_qty', 'defect_line_ids', 'rejection_threshold')
    def _check_quantities(self):
        for rec in self:
            if rec.inspected_qty <= 0:
                raise ValidationError('Inspected quantity must be greater than zero.')
            if not (0.0 < rec.rejection_threshold <= 100.0):
                raise ValidationError('Rejection threshold must be between 0% and 100%.')
            if sum(rec.defect_line_ids.mapped('quantity')) > rec.inspected_qty:
                raise ValidationError('Total defective quantity cannot exceed the inspected quantity.')

    def action_validate(self):
        for rec in self:
            if rec.state == 'done':
                raise UserError('Inspection %s is already validated.' % rec.name)
            if not rec.production_id:
                raise UserError('A Manufacturing Order must be linked before validation.')
            if rec.inspected_qty <= 0:
                raise UserError('Inspected quantity must be strictly positive.')
            if rec.rejected_qty > rec.inspected_qty:
                raise UserError('Rejected quantity cannot exceed inspected quantity.')
            if rec.inspection_result == 'rejected' and not (rec.corrective_action and rec.corrective_action.strip()):
                raise UserError(
                    'Please document a Corrective Action / Notes before validating a Rejected batch.'
                )
            rec.with_context(**{_STATE_TRANSITION_CTX: True}).write({'state': 'done'})

    def action_reset_draft(self):
        if not (
            self.env.user.has_group('quality_scrap_management.group_quality_manager')
            or self.env.user.has_group('base.group_system')
        ):
            raise UserError('Only Quality Managers or Administrators can reset a validated inspection.')
        for rec in self:
            if rec.scrap_id and rec.scrap_id.state == 'done':
                raise UserError(
                    'Cannot reset %s to Draft because its linked Scrap Order (%s) is already validated in inventory.'
                    % (rec.name, rec.scrap_id.name)
                )
            rec.with_context(**{_STATE_TRANSITION_CTX: True}).write({'state': 'draft'})

    def action_create_scrap(self):
        self.ensure_one()
        if self.state != 'done':
            raise UserError('Please validate the inspection before registering scrap in inventory.')
        if self.scrap_id:
            raise UserError('A scrap order (%s) is already linked to this inspection.' % self.scrap_id.name)
        if self.rejected_qty <= 0:
            raise UserError('No rejected quantity to move to scrap.')

        scrap_location = self.env['stock.location'].search(
            [('scrap_location', '=', True), ('company_id', 'in', (self.production_id.company_id.id, False))],
            limit=1,
        )
        source_location = self.production_id.location_dest_id or self.env.ref('stock.stock_location_stock')
        scrap_vals = {
            'product_id': self.product_id.id,
            'product_uom_id': self.product_id.uom_id.id,
            'scrap_qty': self.rejected_qty,
            'production_id': self.production_id.id,
            'location_id': source_location.id,
            'origin': self.name,
        }
        if scrap_location:
            scrap_vals['scrap_location_id'] = scrap_location.id

        scrap = self.env['stock.scrap'].create(scrap_vals)
        res = scrap.action_validate()
        self.with_context(**{_STATE_TRANSITION_CTX: True}).write({'scrap_id': scrap.id})

        if isinstance(res, dict) and res.get('res_model') == 'stock.warn.insufficient.qty.scrap':
            return res

        return {
            'type': 'ir.actions.act_window',
            'name': 'Scrap Order',
            'res_model': 'stock.scrap',
            'view_mode': 'form',
            'res_id': scrap.id,
        }
