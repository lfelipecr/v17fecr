# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class AccountTax(models.Model):
    _inherit = "account.tax"

    def _get_l10n_cr_taxes_code(self):
        """ Return the list of taxes codes required by Hacienda. """
        return [
            ("01", _("01 - Impuesto al Valor Agregado")),
            ("02", _("02 - Impuesto Selectivo de Consumo")),
            ("03", _("03 - Impuesto Único a los Combustibles")),
            ("04", _("04 - Impuesto específico de Bebidas Alcohólicas")),
            ("05", _("05 - Impuesto Específico sobre las bebidas envasadas sin contenido alcohólico y jabones de tocador")),
            ("06", _("06 - Impuesto a los Productos de Tabaco")),
            ("07", _("07 - IVA (cálculo especial)")),
            ("08", _("08 - IVA Régimen de Bienes Usados (Factor)")),
            ("12", _("12 - Impuesto Específico al Cemento")),
            ("99", _("99 - Otros")),
        ]

    def _get_l10n_cr_iva_tax_rate(self):
        """ Return the list of IVA taxes rates and codes  required by Hacienda. """
        return [
            ("01", _("01 - Tarifa 0% (Exento)")),
            ("02", _("02 - Tarifa reducida 1%")),
            ("03", _("03- Tarifa reducida 2%")),
            ("04", _("04- Tarifa reducida 4%")),
            ("05", _("05 - Transitorio 0%")),
            ("06", _("06 - Transitorio 4%")),
            ("07", _("07 - Transitorio 8%")),
            ("08", _("08 - Tarifa general 13%")),
            ("09", _("09 - Tarifa reducida 0.5%)")),
        ]

    code_cr = fields.Selection(string="Código de impuesto", selection="_get_l10n_cr_taxes_code")
    code_pricelist = fields.Char(string="Código Tarifa IVA", size=2)  # TODO: Eliminar esto en un futuro
    name_pricelist = fields.Char(string="Nombre Tarifa IVA")  # TODO: Eliminar esto en un futuro
    iva_tax_rate = fields.Selection(string="IVA Tax Rate", selection="_get_l10n_cr_iva_tax_rate")
