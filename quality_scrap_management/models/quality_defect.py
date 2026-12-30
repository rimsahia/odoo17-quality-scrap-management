from odoo import api, fields, models
from odoo.exceptions import UserError


class QualityDefectLine(models.Model):
    _name = 'quality.defect'
    _description = 'Quality Defect Breakdown Line'

    inspection_id = fields.Many2one(
        'quality.inspection',
        string='Quality Inspection',
        required=True,
        ondelete='cascade',
    )
    defect_type = fields.Selection([
        ('dimensional', 'Dimensional Defect'),
        ('surface', 'Surface Defect'),
        ('material', 'Material Defect'),
        ('assembly', 'Assembly Defect'),
        ('functional', 'Functional Failure'),
        ('other', 'Other'),
    ], string='Defect Type', required=True, default='dimensional')
    quantity = fields.Float(string='Quantity', required=True, default=1.0)
    description = fields.Char(string='Notes / Root Cause')

    _sql_constraints = [
        ('positive_defect_qty', 'CHECK(quantity > 0)', 'Defect quantity must be strictly positive.'),
    ]

    def _check_inspection_editable(self):
        for line in self:
            if line.inspection_id.state == 'done':
                raise UserError(
                    'Cannot add, modify, or delete defect lines on a validated inspection (%s).'
                    % line.inspection_id.name
                )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._check_inspection_editable()
        return records

    def write(self, vals):
        self._check_inspection_editable()
        if 'inspection_id' in vals:
            target = self.env['quality.inspection'].browse(vals['inspection_id'])
            if target.exists() and target.state == 'done':
                raise UserError(
                    'Cannot move a defect line onto a validated inspection (%s).' % target.name
                )
        return super().write(vals)

    def unlink(self):
        self._check_inspection_editable()
        return super().unlink()
