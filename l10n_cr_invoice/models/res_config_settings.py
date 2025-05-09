# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    module_l10n_cr_partner_autocomplete = fields.Boolean("Hacienda Partner Autocomplete",
                                                         config_parameter='l10n_cr_partner_autocomplete.hacienda_autocomplete')
    l10n_cr_provider_system = fields.Char(related='company_id.l10n_cr_provider_system', readonly=False)
    l10n_cr_test_env = fields.Boolean(related='company_id.l10n_cr_test_env', readonly=False)

    def l10n_cr_action_verify(self):
        self.ensure_one()
        # environment = 'api-stag' if self.l10n_cr_test_env else 'api-prod'

        interface = self.env["cr.ce.setting"].search([('company_id', '=', self.company_id.id)], limit=1)
        if not interface:
            return

        return interface.action_verify()

