# -*- coding: utf-8 -*-

{
    "name": "FE Medicamento - Costa Rica",
    "summary": "Datos de uso para medicamentos de Comprobantes Electronicos de Costa Rica",
    'countries': ['cr'],
    "version": "18.0.1.0.0",
    "author": "SEGU",
    "license": "LGPL-3",
    "category": "Localization",
    "depends": ["l10n_cr_invoice"],
    "data": [
         "data/l10n_cr.pharmaceutical.form.csv",
         "security/ir.model.access.csv",
         "views/product_view.xml",
         "views/l10n_cr_pharmaceutical_form.xml",
     ],
}
