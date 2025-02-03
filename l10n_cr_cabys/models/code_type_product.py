# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class CodeTypeProduct(models.Model):
    _name = "code.type.product"
    _description = "Code Type Product"

    code = fields.Char()
    name = fields.Char()
