# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class ReferenceDocument(models.Model):
    _name = "ce.reference.document"
    _description = "Tipo de documento de referencia"
    _order = "code asc"

    active = fields.Boolean(default=True)
    code = fields.Char()
    name = fields.Char()

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"({record.code}) {record.name}"


class ReferenceCode(models.Model):
    _name = "ce.reference.code"
    _description = "Codigos de referencia"
    _order = "code asc"

    active = fields.Boolean(default=True)
    code = fields.Char()
    name = fields.Char()

    @api.depends('code', 'name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"({record.code}) {record.name}"
