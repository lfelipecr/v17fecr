# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class AccountPaymentRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    l10n_cr_payment_method_id = fields.Many2one(
        comodel_name='l10n_cr.payment_method',
        string="Payment Way",
        readonly=False, store=True,
        # compute='_compute_l10n_mx_edi_payment_method_id',
        help="Indicates the way the payment was/will be received, where the options could be: "
             "Cash, Nominal Check, Credit Card, etc.")

    def _create_payments(self):
        res = super()._create_payments()
        if self.line_ids.move_id.payment_term_type_id.code == "10":
            # Venta a crédito en IVA
            move_id = self.line_ids.move_id
            move_id.l10n_cr_receipt_payment_send(payment_date=self.payment_date, memo=self.communication)

        return res
