# -*- coding: utf-8 -*-

{
    "name": "CABYS para Costa Rica",
    'countries': ['cr'],
    "summary": "Datos de CABYS para Comprobantes Electronicos de Costa Rica.",
    "version": "18.0.1.0.0",
    "author": "SEGU",
    "license": "LGPL-3",
    "category": "Localization",
    "depends": ["l10n_cr_invoice"],
    "data": [
         "data/code_type_product.xml",
         "data/ce.product.cabys.csv",
         "security/ir.model.access.csv",
         "views/product_view.xml",
         "views/cabys_relacionados_views.xml",
         "views/res_config_settings_view.xml",
     ],
    "auto_install": False,
}
