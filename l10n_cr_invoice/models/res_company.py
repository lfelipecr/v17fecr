# -*- coding: utf-8 -*-

from odoo import models, fields, api, Command
from odoo.exceptions import UserError
import json
from ..hacienda_api import get_economic_activities
import logging
_logger = logging.getLogger(__name__)


class ResCompany(models.Model):
    _inherit = 'res.company'

    # l10n_cr_country_code = fields.Char(related="country_id.code", search='_search_country_code',
    #                                    string="Country Code", readonly=True)
    setting_id = fields.Many2one('cr.ce.setting', string="Configuración Comprobante Electrónico")
    l10n_cr_economic_activity_ids = fields.Many2many('ce.economic.activity', string="Economic Activities")
    l10n_cr_provider_system = fields.Char(help='Proveedor de sistemas para emisión de Comprobantes',
                                          string="Provider System")
    l10n_cr_auth_user = fields.Char(string="Usuario de API", tracking=True)
    l10n_cr_auth_pass = fields.Char(string="Password de API")
    l10n_cr_test_env = fields.Boolean(
        string='Test environment',
        help='Enable the usage of test credentials',
        default=True)

    # @api.model
    # def _search_country_code(self, operator, operand):
    #     return [('country_id.code', operator, operand)]

    def get_economic_activity(self):
        if not self.vat:
            return False

        peticion, vals = get_economic_activities(self.vat)
        if peticion.status_code in (200, 202) and len(peticion._content) > 0:
            contenido = json.loads(str(peticion._content, 'utf-8'))

            if contenido.get('actividades'):
                actividades = contenido.get('actividades')
                if len(actividades) < 1:
                    raise UserError("No se encontraron actividades económicas para la identificación: " + str(self.vat))

                EconomicActivity = self.env['ce.economic.activity']
                for a in actividades:
                    search_ae = EconomicActivity.search([('code', '=', a['codigo'])])

                    if search_ae:
                        self.l10n_cr_economic_activity_ids = [Command.set(search_ae.ids)]
                    else:
                        activity = EconomicActivity.create({
                            'code': a['codigo'],
                            'name': a['descripcion'],
                        })
                        self.l10n_cr_economic_activity_ids = [Command.set(activity.ids)]
        else:
            output = 'Codigo: ' + str(
                peticion.status_code) + ', Mensaje: ' + str(peticion._content.decode())
            _logger.error(output)

    def action_view_economic_activity(self):
        self.ensure_one()
        action = self.env.ref("l10n_cr_invoice.action_res_caecr").read()[0]
        if self.economic_activity_ids:
            action["views"] = [(self.env.ref("l10n_cr_invoice.view_res_caecr_tree").id, "tree"),
                               (self.env.ref("l10n_cr_invoice.view_res_caecr_form").id, "form")]
            action["domain"] = [('id', 'in', self.economic_activity_ids.ids)]
        else:
            action = {"type": "ir.actions.act_window_close"}

        return action
