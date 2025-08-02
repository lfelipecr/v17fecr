# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class Document(models.Model):
    _inherit = "ce.document"

    def set_item_additional_vals(self, line, item, *args):
        """Set additional values to the item.

        :param line: The line invoicing.
        :param item: The item to set the values.
        :param args: Additional arguments.
        """

        super().set_item_additional_vals(line, item, *args)

        if self.invoice_id:
            invoice_user_id = (
                    self.invoice_id.invoice_user_id
                    or self.invoice_id.partner_id.user_id
                    or self.env.user
            )
            order_number = self.invoice_id.l10n_cr_order_number or ""
            delivery_date = self.invoice_id.l10n_cr_delivery_date.strftime('%Y-%m-%d')
            reception_number = self.invoice_id.l10n_cr_reception_number
        else:
            invoice_user_id = (
                    self.order_id.user_id
                    or self.order_id.partner_id.user_id
                    or self.env.user
            )
            order_number = ""
            delivery_date = ""
            reception_number = ""

        cedoc = args[0]
        classdoc = args[1]
        other = classdoc.OtrosType()
        other_text = classdoc.OtroTextoType(codigo="NumeroVendedor", valueOf_=invoice_user_id.partner_id.company_registry)
        other_text2 = classdoc.OtroTextoType(codigo="NumeroOrden", valueOf_=order_number)
        other_text3 = classdoc.OtroTextoType(codigo="EnviarGLN", valueOf_=self.terminal_id.code or "")
        other_text4 = classdoc.OtroTextoType(codigo="FechaOrden", valueOf_=delivery_date)
        other_text5 = classdoc.OtroTextoType(codigo="NumeroRecepcion", valueOf_=reception_number)
        other.add_OtroTexto(other_text)
        other.add_OtroTexto(other_text2)
        other.add_OtroTexto(other_text3)
        other.add_OtroTexto(other_text4)
        other.add_OtroTexto(other_text5)
        cedoc.set_Otros(other)

