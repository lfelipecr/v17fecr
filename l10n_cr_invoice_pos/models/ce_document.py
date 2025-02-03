# -*- coding: utf-8 -*-

from odoo import models, fields, api, _

import logging
_logger = logging.getLogger(__name__)


class Document(models.Model):
	_inherit = "ce.document"

	order_id = fields.Many2one('pos.order', string="Order POS", readonly=True)

	@api.depends('invoice_id', 'order_id')
	def _amount_total(self):
		super(Document, self)._amount_total()
		for env in self:
			if env.order_id:
				env.xml_amount_total = abs(env.order_id.amount_total or 0.0)
				env.xml_amount_tax = abs(env.order_id.amount_tax or 0.0)

	def get_origin_name(self):
		res = super().get_origin_name()
		return self.order_id and self.order_id.name or res
