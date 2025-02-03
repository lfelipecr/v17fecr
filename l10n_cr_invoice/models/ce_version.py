# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class Version(models.Model):
    _name = "cr.ce.version"
    _description = "Activar Certificado Electronico"

    name = fields.Char(required=True)
    stag_token_url = fields.Char(string="Probar Token URL", required=True)
    stag_api_url = fields.Char(string="Test API URL", required=True)
    namespace_url = fields.Char(string="Nameespace URL", required=True)
    publication_date = fields.Char(string="Fecha de Publicacion", required=True)
    url = fields.Char(string="Resolucion URL", required=True)
    prod_api_url = fields.Char(string="Produccion API URL", required=True)
    prod_token_url = fields.Char(string="Produccion Token URL", required=True)
    active = fields.Boolean(default=True)
    resolution = fields.Char()
