# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class PosPaymentMethod(models.Model):
    _inherit = 'pos.payment.method'

    non_document = fields.Boolean(
        string="Non Document"
    )
