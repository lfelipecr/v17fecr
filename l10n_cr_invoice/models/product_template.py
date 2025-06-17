# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ProductTemplate(models.Model):
    _inherit = "product.template"

    cabys_code = fields.Char(string="Código CAByS", size=13, help='Código CAByS del Ministerio de Hacienda')
    l10n_sv_tariff_item = fields.Char(string="Partida arancelaria", size=12,
                                      help="Partida arancelaria para factura de exportación")
