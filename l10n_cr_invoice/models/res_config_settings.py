# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    module_l10n_cr_partner_autocomplete = fields.Boolean("Hacienda Partner Autocomplete",
                                                         config_parameter='l10n_cr_partner_autocomplete.hacienda_autocomplete')
    l10n_cr_provider_system = fields.Char(related='company_id.l10n_cr_provider_system', readonly=False)
