# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class AccountFiscalPosition(models.Model):
    _inherit = "account.fiscal.position"

    exoneration_authorization = fields.Boolean('Exoneration or Authorization')
    exoneration_id = fields.Many2one('ce.exoneration', string='Exoneration or Authorization Document Type')
