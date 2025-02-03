# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class PosConfig(models.Model):
    _inherit = 'pos.config'

    terminal_id = fields.Many2one('ce.terminal', string="Terminal", help="Terminal o Punto de venta.")
    l10n_cr_fiscal_journal = fields.Boolean(
        string='Fiscal POS',
        related='invoice_journal_id.l10n_cr_fiscal_journal',
    )

    def open_ui(self):
        """Open the pos interface with config_id as an extra argument.

        In vanilla PoS each user can only have one active session, therefore it was not needed to pass the config_id
        on opening a session. It is also possible to login to sessions created by other users.

        :returns: dict
        """
        self.ensure_one()
        if not self.terminal_id and self.l10n_cr_fiscal_journal:
            raise UserError(_("Not found terminal for this TPV."))

        return super().open_ui()
