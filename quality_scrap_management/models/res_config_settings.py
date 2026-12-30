from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    qc_rejection_threshold = fields.Float(
        string='Default Rejection Threshold (%)',
        default=10.0,
        config_parameter='quality_scrap_management.rejection_threshold',
        help='If an inspection defect rate is greater than or equal to this value, the batch is marked Rejected.',
    )
