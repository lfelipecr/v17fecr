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

        cedoc = args[0]
        classdoc = args[1]
        other = classdoc.OtrosType()
        other_text = classdoc.OtroTextoType(codigo="NumeroVendedor", valueOf_="dsds")
        # other_text = classdoc.OtroTextoType(codigo="NumeroOrden", valueOf_="dsds")
        # other_text = classdoc.OtroTextoType(codigo="EnviarGLN", valueOf_="dsds")
        # other_text = classdoc.OtroTextoType(codigo="FechaOrden", valueOf_="dsds")
        # other_text = classdoc.OtroTextoType(codigo="NumeroRecepcion", valueOf_="dsds")
        other.add_OtroTexto(other_text)
        cedoc.set_Otros(other)
        a = 12

