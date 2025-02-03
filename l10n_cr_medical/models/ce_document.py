# -*- coding: utf-8 -*-

from odoo import models, fields, api, _

import logging

_logger = logging.getLogger(__name__)


class Document(models.Model):
    _inherit = "ce.document"

    def set_item_additional_vals(self, line, item, cedoc, classdoc):
        """Set additional values to the item.

        :param line: The line invoicing.
        :param item: The item to set the values.
        :param cedoc: The root element.
        :param classdoc: The class of the document.
        """

        product_id = line.product_id
        if product_id.l10n_cr_medication_registry:
            item.set_RegistroMedicamento(self.limit(product_id.l10n_cr_medication_registry, 100))
        if product_id.l10n_cr_pharmaceutical_form_id and product_id.l10n_cr_pharmaceutical_form_id.code:
            item.set_FormaFarmaceutica(product_id.l10n_cr_pharmaceutical_form_id.code)
