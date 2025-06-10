# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime, timedelta, date
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = "res.partner"

    commercial_name = fields.Char()
    identification_id = fields.Many2one("ce.identification.type", required=False, string="Identification Type")
    l10n_cr_activity_id = fields.Many2one("ce.economic.activity", string="Economic Activity")

    # === Exonerations fields === #
    l10n_cr_exoneration_authorization = fields.Boolean('Exoneration or Authorization')
    l10n_cr_document_type_id = fields.Many2one('ce.exoneration.type',
                                               string='Tipo de Documento de Exoneracion o Autorizacion')
    l10n_cr_institution_name = fields.Char('Nombre de Institucion', size=160)
    l10n_cr_exoneration_name = fields.Char(string='Nombre')
    l10n_cr_document_number = fields.Char('Numero de Documento', size=17)
    l10n_cr_issue_date = fields.Datetime('Fecha de Emision')
    l10n_cr_percentage_exoneration = fields.Float(
        string="Percentage Exoneration",
        default=0.00
    )
    l10n_cr_date_expiration = fields.Date(
        string="Expiration Date"
    )
    l10n_cr_allowed_cabys_ids = fields.One2many(
        comodel_name='res.partner.cabys.line',
        inverse_name='parent_id',
        string='Allowed CABYS Codes'
    )
    # l10n_cr_exoneration_expired = fields.Boolean(default=False, compute="_compute_l10n_cr_exoneration_expired")
    l10n_cr_exoneration_state = fields.Selection([('active', 'Active'),
                                                  ('close_to_expiring', 'Close to expiring'),
                                                  ('expired', 'Expired')], default='active',
                                                 compute="_compute_l10n_cr_exoneration_state")

    @api.depends("l10n_cr_date_expiration")
    def _compute_l10n_cr_exoneration_state(self):
        for partner in self:
            if partner.l10n_cr_date_expiration and (partner.l10n_cr_date_expiration) <= (
                    date.today() - timedelta(days=8)):
                partner.l10n_cr_exoneration_state = 'close_to_expiring'
            elif partner.l10n_cr_date_expiration and partner.l10n_cr_date_expiration <= date.today():
                partner.l10n_cr_exoneration_state = 'expired'
            else:
                partner.l10n_cr_exoneration_state = 'active'

    @api.constrains('l10n_cr_percentage_exoneration')
    def _check_cl10n_cr_percentage_exoneration(self):
        for partner in self:
            if partner.l10n_cr_percentage_exoneration < 0.00:
                raise ValidationError(_("The percentage exoneration cannot be negative."))


class ResPartnerCabysLine(models.Model):
    _name = "res.partner.cabys.line"
    _description = "Allowed CABYS"

    parent_id = fields.Many2one(
        comodel_name='res.partner'
    )
    product_id = fields.Many2one(
        comodel_name='product.product',
        string="Product"
    )
    cabys_code = fields.Char(
        string="CABYS Code",
        size=13
    )
    exoneration_code = fields.Char(
        string="Exoneration Code",
        size=13
    )

    @api.onchange("product_id")
    def onchange_product_id(self):
        if self.product_id and self.product_id.cabys_code:
            self.cabys_code = self.product_id.cabys_code
            self.exoneration_code = self.product_id.cabys_code
