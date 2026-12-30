from odoo import fields, models, tools


class QualityKpiSummary(models.Model):
    _name = 'quality.kpi.summary'
    _description = 'Weighted Quality KPI Summary'
    _auto = False
    _order = 'product_id'

    product_id = fields.Many2one('product.product', string='Product', readonly=True)
    inspection_count = fields.Integer(string='Inspections', readonly=True)
    total_inspected_qty = fields.Float(string='Total Inspected Qty', readonly=True)
    total_accepted_qty = fields.Float(string='Total Accepted Qty', readonly=True)
    total_rejected_qty = fields.Float(string='Total Rejected Qty', readonly=True)
    weighted_defect_rate = fields.Float(string='Overall Defect Rate (%)', readonly=True, digits=(16, 2))
    weighted_yield_rate = fields.Float(string='Overall FPY (%)', readonly=True, digits=(16, 2))
    total_scrap_cost = fields.Float(string='Total Scrap Cost', readonly=True, digits=(16, 2))

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT
                    MIN(id) AS id,
                    product_id,
                    COUNT(id) AS inspection_count,
                    SUM(inspected_qty) AS total_inspected_qty,
                    SUM(accepted_qty) AS total_accepted_qty,
                    SUM(rejected_qty) AS total_rejected_qty,
                    CASE
                        WHEN SUM(inspected_qty) > 0
                        THEN ROUND(((SUM(rejected_qty) / SUM(inspected_qty)) * 100.0)::numeric, 2)
                        ELSE 0.0
                    END AS weighted_defect_rate,
                    CASE
                        WHEN SUM(inspected_qty) > 0
                        THEN ROUND(((SUM(accepted_qty) / SUM(inspected_qty)) * 100.0)::numeric, 2)
                        ELSE 0.0
                    END AS weighted_yield_rate,
                    ROUND(SUM(scrap_cost)::numeric, 2) AS total_scrap_cost
                FROM quality_inspection
                WHERE state = 'done'
                GROUP BY product_id
            )
        """ % self._table)
