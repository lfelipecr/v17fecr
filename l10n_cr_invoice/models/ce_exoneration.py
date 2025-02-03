# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ExoAuthDocType(models.Model):
    _name = 'ce.exoneration.type'
    _description = 'Exoneration or Authorization Document Type'

    name = fields.Char(required=True)
    ce_code = fields.Char('Code', size=2, required=True)

    @api.depends('ce_code', 'name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = f"({record.ce_code}) {record.name}"


class CrCeExoneration(models.Model):
    _name = 'ce.exoneration'
    _description = 'Exoneration or Authorization Document'

    _sql_constraints = [
        (
            'check_percent_exoneration_not_negative',
            'CHECK(purchase_amount > 0.0)',
            "The percent exoneration cannot be negative.",
        ),
    ]

    name = fields.Char(string='Referencia de Exoneracion o Documento')
    document_type_id = fields.Many2one('ce.exoneration.type', string='Tipo de Documento de Exoneracion o Autorizacion')
    document_number = fields.Char('Numero de Documento', size=17)
    institution_name = fields.Char('Nombre de Institucion', size=160)
    issue_date = fields.Datetime('Fecha de Emision')
    purchase_amount = fields.Float('Porcentaje de Exoneracion')
