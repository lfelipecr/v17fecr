# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from ..hacienda_api import HaciendaApi
from odoo.exceptions import ValidationError
import requests


class CeSetting(models.Model):
    _name = "cr.ce.setting"
    _inherit = ['portal.mixin', 'mail.thread']
    _description = "Configuracion Comprobantes Electronicos"

    @api.model
    def _default_settings_version(self):
        return self.env.ref("l10n_cr_invoice.version_4_4")

    name = fields.Char(required=True, tracking=True)
    environment = fields.Selection([
        ('api-stag', 'Pruebas'),
        ('api-prod', 'Producción'),
    ], required=True, tracking=True)
    version_id = fields.Many2one('cr.ce.version', string="Version", tracking=True, ondelete='restrict',
                                 default=_default_settings_version)
    auth_user = fields.Char(string="Usuario de API", tracking=True)
    auth_pass = fields.Char(string="Password de API", tracking=True)
    p12_file = fields.Binary(string="Llave Criptografica")
    p12_name = fields.Char(string="Llave Criptografica")
    p12_pin = fields.Char(string="PIN p12")
    company_id = fields.Many2one("res.company", string="Company", ondelete='cascade', tracking=True, readonly=True,
                                 default=lambda self: self.env.company)

    def action_verify(self):
        self.ensure_one()
        hacienda_api = HaciendaApi(self)
        try:
            kernel = hacienda_api.getToken()
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'type': 'info',
                    'sticky': False,
                    'message': kernel,
                }
            }

        except requests.exceptions.MissingSchema:
            raise ValidationError(_("Wrong external service URL"))

        except requests.exceptions.ConnectionError:
            raise ValidationError(_("Check you connection"))
