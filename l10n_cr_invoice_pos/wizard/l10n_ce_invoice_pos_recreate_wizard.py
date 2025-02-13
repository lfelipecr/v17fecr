from odoo import api, fields, models, Command


class L10nCrInvoicePosRecreateWizard(models.Model):
    _name = 'l10n_cr_invoice_pos.recreate.wizard'
    _description = "Create a global invoice"

    pos_order_ids = fields.Many2many(comodel_name='pos.order')

    # @api.model
    # def default_get(self, fields_list):
    #     # EXTENDS 'base'
    #     results = super().default_get(fields_list)
    #
    #     if 'move_ids' in results:
    #         source_invoices = self.env['account.move'].browse(results['move_ids'][0][2])
    #         invoices = source_invoices._l10n_mx_edi_check_invoices_for_global_invoice()
    #         results['move_ids'] = [Command.set(invoices.ids)]
    #
    #     return results

    def action_create_global_invoice(self):
        self.ensure_one()
        self.pos_order_ids._l10n_cr_invoice_pos_recreate_try()
