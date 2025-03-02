# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    create_product_from_xml = fields.Boolean(default=False,
                                             config_parameter='l10n_cr_invoice_receptor.create_product_from_xml')
    create_activity_from_xml = fields.Boolean(default=False,
                                              config_parameter='l10n_cr_invoice_receptor.create_activity_from_xml')
    # xml_version = fields.Char(config_parameter='l10n_cr_invoice_receptor.xml_version')
