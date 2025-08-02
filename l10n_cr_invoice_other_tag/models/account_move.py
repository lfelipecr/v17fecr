# -*- coding: utf-8 -*-

from odoo import models, fields, api, _, Command
from odoo.exceptions import UserError, ValidationError, RedirectWarning


class AccountMove(models.Model):
    _inherit = "account.move"

    l10n_cr_order_number = fields.Char()
