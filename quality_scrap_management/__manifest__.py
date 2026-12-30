{
    'name': 'Quality Control & Scrap Tracking',
    'version': '17.0.3.0.0',
    'category': 'Manufacturing/Quality',
    'summary': 'Manufacturing quality inspections, defect breakdown, validated scrap integration, and weighted KPI dashboard',
    'description': '''
        Development of a Quality Control and Scrap Tracking Module for Manufacturing Operations
        Using Odoo 17 Community Edition (v3).
        Features:
        - Quality inspection records linked to Manufacturing Orders (mrp.production)
        - Multi-line defect classification and breakdown (quality.defect)
        - Configurable acceptance/rejection defect rate thresholds (Settings + per inspection)
        - Model-level state transition enforcement (prevents bypassing action_validate / action_reset_draft)
        - Role-based security groups: Quality User and Quality Manager
        - One-click validated integration with native Odoo Inventory Scrap (stock.scrap)
        - Weighted Quality KPI Summary Dashboard (SQL view: Σ rejected / Σ inspected)
    ''',
    'author': 'Rim Sahia',
    'depends': ['base', 'sale_management', 'stock', 'mrp'],
    'data': [
        'security/quality_security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/res_config_settings_views.xml',
        'views/quality_inspection_views.xml',
        'views/quality_dashboard_views.xml',
        'views/quality_menus.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
