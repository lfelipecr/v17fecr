# -*- coding: utf-8 -*-

from odoo import models, fields, api


class PosPaymentMethod(models.Model):
    _inherit = "pos.payment.method"

    l10n_cr_payment_method_id = fields.Many2one("l10n_cr.payment_method", "Payment Method")
