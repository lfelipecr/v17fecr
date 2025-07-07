# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class EconomicActivity(models.Model):
    _name = 'ce.economic.activity'
    _description = 'Economic Activity'
    _order = 'sequence'

    code = fields.Char(required=True, help='Economic Activity Code')
    name = fields.Char('Activity', required=True, help='Economic Activity Name')
    sequence = fields.Integer()
    active = fields.Boolean(default=True)

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"({record.code}) {record.name}"

    @api.model
    def _name_search(self, search_value, args=None, operator='ilike', limit=100, order=None):
        """ search in name, code and category"""
        args = args or []
        # search in name and code
        domain = args + ['|', ('name', operator, search_value), ('code', operator, search_value)]
        return self._search(domain, limit=limit, order=order)
