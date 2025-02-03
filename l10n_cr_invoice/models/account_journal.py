# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class AccountJournal(models.Model):
    _inherit = "account.journal"

    def _get_l10n_cr_payment_method(self):
        """ Return the list of payment method codes required by Hacienda. """
        return [
            ("01", _("01 - Efectivo")),
            ("02", _("02 - Tarjeta")),
            ("03", _("03 - Cheque")),
            ("04", _("04 - Transferencia – depósito bancario")),
            ("05", _("05 - Recaudado por terceros")),
            ("99", _("99 - Otros (se debe indicar el medio de pago)")),
        ]

    code_cr = fields.Selection(string="Código Medio de Pago CR", selection="_get_l10n_cr_payment_method")
    l10n_cr_fiscal_journal = fields.Boolean(
        string="Fiscal Journal"
    )

    def init(self):
        for j in self.search([('type', 'in', ['sale', 'purchase', 'bank', 'cash'])]):
            if j.type in ['sale', 'purchase']:
                j.secure_sequence_id.update({'use_date_range': None})
            if j.type == 'cash' and j.name == 'Efectivo':
                j.code_cr = '01'
                continue

    @api.model
    def _create_sequence(self, vals, refund=False):
        res = super(AccountJournal, self)._create_sequence(vals, refund)
        if vals.get('type') in ['sale', 'purchase'] or vals.get('refund_sequence_number_next'):
            res.update({'use_date_range': None})
        return res

    @api.constrains("l10n_cr_fiscal_journal")
    def _check_cr_fiscal_company(self):
        for journal in self:
            if journal.l10n_cr_fiscal_journal and not journal.company_id.vat:
                raise UserError(_("Company does not have a VAT defined"))
