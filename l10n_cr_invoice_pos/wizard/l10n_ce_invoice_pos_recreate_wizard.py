from odoo import api, fields, models, Command


class L10nCrInvoicePosRecreateWizard(models.Model):
    _name = 'l10n_cr_invoice_pos.recreate.wizard'
    _description = "Create a global invoice"

    pos_order_ids = fields.Many2many(comodel_name='pos.order')

    def action_create_global_invoice(self):
        self.ensure_one()
        self.pos_order_ids._l10n_cr_invoice_pos_recreate_try()
