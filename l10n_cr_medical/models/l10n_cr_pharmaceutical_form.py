# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class PharmaceuticalForm(models.Model):
    _name = "l10n_cr.pharmaceutical.form"
    _description = "Pharmaceutical Form"

    code = fields.Char()
    name = fields.Char()

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"({rec.code}) {rec.name}"

    @api.model
    def _name_search(self, search_value, args=None, operator='ilike', limit=100, order=None):
        """ search in name, code and category"""
        args = args or []
        # search in name and code
        domain = args + ['|', ('name', operator, search_value), ('code', operator, search_value)]
        return self._search(domain, limit=limit, order=order)
