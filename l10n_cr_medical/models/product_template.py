# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ProductTemplate(models.Model):
    _inherit = "product.template"

    l10n_cr_medication_registry = fields.Char(string="Medication Registry")
    l10n_cr_pharmaceutical_form_id = fields.Many2one("l10n_cr.pharmaceutical.form", string="Pharmaceutical Form")
