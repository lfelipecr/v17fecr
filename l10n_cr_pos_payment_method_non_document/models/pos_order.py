# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class PosOrder(models.Model):
    _inherit = "pos.order"

    non_document = fields.Boolean(
        string="Non Document"
    )

    @api.model
    def _order_fields(self, ui_order):
        res = super()._order_fields(ui_order)
        res['non_document'] = ui_order.get('non_document', False)
        return res

    def create_from_non_document(self):
        if not self.document_id:
            terminal_id = self.session_id.config_id.terminal_id
            if not terminal_id:
                return False

            return self.l10n_cr_create_document(terminal_id, code='04')

        return False

    def can_create_document(self, order):
        res = super().can_create_document(order)
        return res and not order.non_document
