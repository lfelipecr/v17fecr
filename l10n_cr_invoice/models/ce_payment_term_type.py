# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class PaymentTermType(models.Model):
    _name = "ce.payment.term.type"
    _description = "Tipos de Termino de Pago"
    _order = "code asc"

    active = fields.Boolean(default=True)
    code = fields.Char()
    name = fields.Char()
