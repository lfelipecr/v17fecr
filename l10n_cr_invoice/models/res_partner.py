# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class ResPartner(models.Model):
    _inherit = "res.partner"

    commercial_name = fields.Char()
    identification_id = fields.Many2one("ce.identification.type", required=False, string="Identification Type")
    # fax = fields.Char()
    activity_id = fields.Many2one("ce.economic.activity", string="Default Economic Activity")
