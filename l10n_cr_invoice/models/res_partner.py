# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime, timedelta, date
from odoo.exceptions import ValidationError

DESCRIPTION_INSTITUTION_CODE = [
    ('01', 'Ministerio de Hacienda'),
    ('02', 'Ministerio de Relaciones Exteriores y Culto'),
    ('03', 'Ministerio de Agricultura y Ganadería'),
    ('04', 'Ministerio de Economía, Industria y Comercio'),
    ('05', 'Cruz Roja Costarricense'),
    ('06', 'Asociación Obras del Espíritu Santo'),
    ('07', 'Asociación Obras del Espíritu Santo'),
    ('08', 'Federación Cruzada Nacional de protección al Anciano (Fecrunapa)'),
    ('09', 'Escuela de Agricultura de la Región Húmeda (EARTH)'),
    ('10', 'Instituto Centroamericano de Administración de Empresas (INCAE)'),
    ('11', 'Instituto Centroamericano de Administración de Empresas (INCAE)'),
    ('12', 'Autoridad Reguladora de los Servicios Públicos (Aresep)'),
    ('99', 'Otros'),
]


class ResPartner(models.Model):
    _inherit = "res.partner"

    commercial_name = fields.Char()
    identification_id = fields.Many2one("ce.identification.type", required=False, string="Identification Type")
    l10n_cr_activity_id = fields.Many2one("ce.economic.activity", string="Economic Activity")

    # === Exonerations fields === #
    l10n_cr_exoneration_authorization = fields.Boolean('Exoneration or Authorization')
    l10n_cr_document_type_id = fields.Many2one('ce.exoneration.type',
                                               string='Tipo de Documento de Exoneracion o Autorizacion')
    l10n_cr_institution_name = fields.Selection(DESCRIPTION_INSTITUTION_CODE, 'Nombre de Institucion',
                                                help="NOTA 23: ANEXOS y ESTRCUTURAS")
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
    def _check_l10n_cr_percentage_exoneration(self):
        for partner in self:
            if partner.l10n_cr_percentage_exoneration < 0.00:
                raise ValidationError(_("The percentage exoneration cannot be negative."))

    # @api.onchange('l10n_cr_document_number')
    # def _onchange_exoneration_number(self):
    #     if self.exoneration_number:
    #         self.definir_informacion_exo(self.l10n_cr_document_number)
    #
    # def definir_informacion_exo(self, cedula):
    #     url_base = self.sudo().env.company.url_base_exo
    #     if url_base:
    #         url_base = url_base.strip()
    #
    #         if url_base[-1:] == '/':
    #             url_base = url_base[:-1]
    #
    #         end_point = url_base + 'autorizacion=' + cedula
    #
    #         headers = {
    #             'content-type': 'application/json',
    #         }
    #
    #         peticion = requests.get(end_point, headers=headers, timeout=10)
    #
    #         ultimo_mensaje = 'Fecha/Hora: ' + str(datetime.now()) + ', Codigo: ' + str(
    #             peticion.status_code) + ', Mensaje: ' + str(peticion._content.decode())
    #
    #         if peticion.status_code in (200, 202) and len(peticion._content) > 0:
    #             contenido = json.loads(str(peticion._content, 'utf-8'))
    #
    #             self.sudo().env.company.ultima_respuesta_exo = ultimo_mensaje
    #
    #             if 'identificacion' in contenido:
    #                 if self.vat != contenido.get('identificacion'):
    #                     raise UserError(_('El código de exoneración no concuerda con la cédula del socio de negocio.'))
    #                 fecha_emision = datetime.strptime(str(contenido.get('fechaEmision'))[:10], '%Y-%m-%d')
    #                 self.date_issue = fecha_emision
    #                 fecha_vencimiento = datetime.strptime(str(contenido.get('fechaVencimiento'))[:10], '%Y-%m-%d')
    #                 self.date_expiration = fecha_vencimiento
    #                 self.percentage_exoneration = float(contenido.get('porcentajeExoneracion'))
    #                 self.institution_name = contenido.get('nombreInstitucion')
    #                 if contenido.get('cabys'):
    #                     self.allowed_cabys_ids = [(0, 0, {'name': code}) for code in contenido.get('cabys')]
    #
    #                 tipo_documento = contenido.get('tipoDocumento')
    #
    #                 autorizacion = self.env['aut.ex'].sudo().search([('code',
    #                                                                   '=',
    #                                                                   tipo_documento.get('codigo')),
    #                                                                  ('active', '=', True)], limit=1)
    #
    #                 if len(autorizacion) > 0:
    #                     self.type_exoneration = autorizacion.id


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
