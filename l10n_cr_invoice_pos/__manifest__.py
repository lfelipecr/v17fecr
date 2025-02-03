# -*- coding: utf-8 -*-

{
    "name": "FE - Costa Rica POS",
    "version": "17.0.0.1.0",
    "author": "SEGU",
    "license": "LGPL-3",
    "category": "Localization",
    "summary": "Facturación electronica Costa Rica POS.",
    "description": "Factura Electronica Costa Rica. Version(es) 4.2 - 4.3",
    "depends": ["point_of_sale", "l10n_cr_invoice"],
    "data": [
        "views/pos_config_views.xml",
        "views/pos_order_views.xml",
        "views/ce_document_view.xml",
        "report/report_ticket_pos.xml",
        "report/pos_actions.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "l10n_cr_invoice_pos/static/src/app/**/*",
            "l10n_cr_invoice_pos/static/src/css/pos.css",
            "l10n_cr_invoice_pos/static/src/css/button.css",
        ],
    },
}
