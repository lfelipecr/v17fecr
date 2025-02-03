# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError, RedirectWarning
from io import BytesIO
from . import FE
from . import TE
from . import ND
from . import NC
from . import FEE
from . import FEC
from . import REP
from datetime import datetime, timedelta
from ..hacienda_api import HaciendaApi
from ..hacienda_api import HACIENDA_RESOLUTION_URL
from ..hacienda_api import HACIENDA_NAMESPACE_URL
from collections import defaultdict
import xml.etree.ElementTree as ET
import pytz
import base64
import phonenumbers
import qrcode
import re
import subprocess
import tempfile
import logging

_logger = logging.getLogger(__name__)

VOUCHER_TYPE_XMLNS = {
    '01': 'facturaElectronica',
    '02': 'notaDebitoElectronica',
    '03': 'notaCreditoElectronica',
    '04': 'tiqueteElectronico',
    '05': 'mensajeReceptor',
    '06': 'mensajeReceptor',
    '07': 'mensajeReceptor',
    '08': 'facturaElectronicaCompra',
    '09': 'facturaElectronicaExportacion',
    '10': 'reciboElectronicoPago',
}
VOUCHER_TYPE_ABBR = {
    '01': 'FE',
    '02': 'ND',
    '03': 'NC',
    '04': 'TE',
    '05': 'CCE',
    '06': 'CPCE',
    '07': 'RCE',
    '08': 'FEC',
    '09': 'FEE',
}


class Document(models.Model):
    _name = "ce.document"
    _rec_name = "number"
    _description = "Documento Electronico"
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin']
    _order = "create_date desc"

    TYPE_INVOICE = [
        ('out_invoice', 'Cliente'),
        ('in_invoice', 'Proveedor'),
        ('out_refund', 'Reembolso Cliente'),
        ('in_refund', 'Reembolso Proveedor'),
        ('out_ticket', 'Ticket Cliente'),
        ('in_ticket', 'Ticket Proveedor'),
    ]

    @api.model
    def default_get(self, fields_list):
        result = super(Document, self).default_get(fields_list)
        force_economic_activity = self.env.context.get('force_economic_activity')
        if force_economic_activity:
            result['economic_activity_id'] = force_economic_activity
        else:
            economic_activity_ids = self.env.company.economic_activity_ids
            result['economic_activity_id'] = economic_activity_ids and economic_activity_ids[0].id or False

        return result

    name = fields.Char(string="Clave", copy=False, readonly=True)
    state = fields.Selection(selection=[('pending', "Pendiente"),
                                        ('sent', "Enviado"),
                                        ('accepted', "Aceptado"),
                                        ('partially', 'Parcialmente Aceptado'),
                                        ('denied', 'Rechazado')],
                             string="State", default='pending', copy=False, help="States for use internal.")
    state_mail = fields.Selection(
        selection=[('not_sent', 'No enviado'),
                   ('sent', 'Enviado'),
                   ('not_mail', 'Sin Correo')], string="Estado Correo",
        default='not_sent', copy=False)
    invoice_id = fields.Many2one('account.move', string="Invoice", copy=False, readonly=True, ondelete='restrict')
    invoice_name = fields.Char(related='invoice_id.name', string="Invoice", copy=False)
    invoice_type = fields.Selection(selection=TYPE_INVOICE, string="Internal Type", copy=False, readonly=True)
    partner_id = fields.Many2one('res.partner', string="Empresa", copy=False, readonly=True)
    terminal_id = fields.Many2one('ce.terminal', string="Terminal", copy=False, readonly=True)
    location_id = fields.Many2one('ce.location', related="terminal_id.location_id", string="Lugar", store=True,
                                  readonly=True, copy=False)
    company_id = fields.Many2one('res.company', string="Compañia", readonly=True, copy=False)
    economic_activity_id = fields.Many2one('ce.economic.activity', string="Economic Activity", ondelete="restrict")
    voucher_type_id = fields.Many2one("ce.voucher.type", string="Voucher Type",
                                      copy=False, readonly=True,
                                      ondelete="restrict")
    voucher_type_code = fields.Char(related="voucher_type_id.code", string="Código del Tipo de documento", copy=False)
    currency_id = fields.Many2one('res.currency', readonly=True, string='Currency')
    xml_amount_tax = fields.Monetary(string="Impuesto", compute='_amount_total', store=True,
                                     copy=False, currency_field='currency_id')
    xml_amount_total = fields.Monetary(string="Importe total", compute='_amount_total', store=True,
                                       copy=False, currency_field='currency_id')
    situation = fields.Selection(
        selection=[('normal', 'Normal'),
                   ('contingency', 'Contingencia'),
                   ('no_internet', 'Sin Internet')],
        string="Status Voucher", required=True, default='normal', copy=False, readonly=True)
    xml_file = fields.Binary(string="Archivo XML", attachment=True, copy=False)
    xml_file_name = fields.Char(string="Nombre Archivo XML", copy=False)
    xml_mr_file = fields.Binary(string="Archivo XML MR", attachment=True, copy=False)
    xml_mr_file_name = fields.Char(string="Nombre Archivo XML MR", copy=False)
    date_issue = fields.Datetime(copy=False)
    ind_state = fields.Selection(selection=[
        ('not_sent', "No Enviado"),
        ('recibido', "Recibido"),
        ('aceptado', "Aceptado"),
        ('rechazado', "Rechazado"),
        ('error', "Error"),
        ('procesando', "Procesando")],
        string="Hacienda State", default='not_sent', copy=False)
    number = fields.Char(string="Consecutive", copy=False, readonly=True)
    xml_mh_file = fields.Binary(string="Archivo XML MH", attachment=True, copy=False)
    xml_mh_file_name = fields.Char(string="Nombre Archivo XML MH", copy=False)
    message_detail = fields.Text(string="Detalle del Mensaje", copy=False)

    # help to reference the current rejected document
    ref_ids = fields.Many2many('ce.reference', string='Reference Documents')
    is_ref = fields.Boolean(default=False, help="Indicates whether the document is a substitute for a rejected invoice")

    # QR
    QR_code = fields.Binary(string="Code QR", readonly=True, copy=False)

    # === COMPUTE METHODS ===#

    @api.depends('invoice_id')
    def _amount_total(self):
        for env in self:
            if env.invoice_id:
                env.xml_amount_total = env.invoice_id.amount_total
                env.xml_amount_tax = env.invoice_id.amount_tax
                env.invoice_id = env.invoice_id.id

    # ===== BUTTONS =====

    def genXML(self, reference_nc=None, forzar=False):
        company_id = self.company_id
        if not forzar and self.xml_file:
            raise UserError('Ya existe un XML')

        if not company_id.economic_activity_ids:
            raise UserError(_("Not exist Economic Activity for this company."))

        ceconfig_id = company_id.setting_id or company_id.parent_id.setting_id
        if not ceconfig_id:
            action = self.env.ref("base.action_res_company_form")
            msg = _("Must be selected an Environment in a Company.")
            raise RedirectWarning(msg, action.id, _("Go to Setting"))

        now = datetime.now(pytz.timezone('America/Costa_Rica'))
        now = now.replace(microsecond=0)
        activity_code_sender = self.economic_activity_id.code
        provider_system = self.company_id.partner_id.vat
        voucher_type_code = self.voucher_type_code

        def get_condition_sale():
            condition_sale = (self.invoice_id
                              and self.invoice_id.invoice_payment_term_id.payment_type_id.code
                              or "01")
            return condition_sale

        def get_payment_way():
            payment_methods = []
            if not (self.invoice_id and self.invoice_id.journal_pay_ids):
                payment_methods.append('01')
            else:
                exist_pay_code = self.invoice_id.journal_pay_ids.filtered(lambda pay: pay.code_cr)
                if not exist_pay_code:
                    raise UserError(_('There are payment methods without a Hacienda code.'))

                for i, pay in enumerate(self.invoice_id.journal_pay_ids, 1):
                    payment_methods.append(pay.code_cr)
                    if i >= 4:
                        break

            return payment_methods

        if voucher_type_code == '01':
            rootTag = 'FacturaElectronica'
            classdoc = FE
            emisor = self.gen_emisor(classdoc)
            receptor = self.gen_receptor(classdoc)
            cedoc = FE.FacturaElectronica(Clave=self.name,
                                          ProveedorSistemas=provider_system,
                                          CodigoActividadEmisor=activity_code_sender,
                                          NumeroConsecutivo=self.number,
                                          FechaEmision=now,
                                          Emisor=emisor,
                                          Receptor=receptor,
                                          CondicionVenta=get_condition_sale(),
                                          # MedioPago=get_condition_sale(),
                                          )
            if get_condition_sale() in ("02", "08", "10"):
                cedoc.set_MedioPago(get_payment_way())

            other_charges = self._gen_other_charges(classdoc)
            if other_charges:
                cedoc.set_OtrosCargos(other_charges)

            cedoc = self._gen_detail_and_resumen(cedoc, classdoc)
        if voucher_type_code == '04':
            rootTag = 'TiqueteElectronico'
            classdoc = TE
            emisor = self.gen_emisor(classdoc)
            cedoc = TE.TiqueteElectronico(Clave=self.name,
                                          CodigoActividad=activity_code_sender,
                                          NumeroConsecutivo=self.number,
                                          FechaEmision=now,
                                          Emisor=emisor,
                                          CondicionVenta=get_condition_sale(),
                                          MedioPago=get_payment_way(),
                                          )
            other_charges = self._gen_other_charges(classdoc)
            if other_charges:
                cedoc.set_OtrosCargos(other_charges)

            cedoc = self._gen_detail_and_resumen(cedoc, classdoc)
        if voucher_type_code == '02':
            rootTag = 'NotaDebitoElectronica'
            classdoc = ND
            emisor = self.gen_emisor(classdoc)
            cedoc = ND.NotaDebitoElectronica(Clave=self.name,
                                             CodigoActividad=activity_code_sender,
                                             NumeroConsecutivo=self.number,
                                             FechaEmision=now,
                                             Emisor=emisor,
                                             CondicionVenta=get_condition_sale(),
                                             MedioPago=get_payment_way(),
                                             )
            receptor = self.gen_receptor(classdoc)
            cedoc.set_Receptor(receptor)
            other_charges = self._gen_other_charges(classdoc)
            if other_charges:
                cedoc.set_OtrosCargos(other_charges)

            cedoc = self._gen_detail_and_resumen(cedoc, classdoc)
            self._add_informacion_referencia(cedoc, classdoc, reference_nc)
        if voucher_type_code == '03':
            rootTag = 'NotaCreditoElectronica'
            classdoc = NC
            emisor = self.gen_emisor(classdoc)
            cedoc = NC.NotaCreditoElectronica(Clave=self.name,
                                              CodigoActividad=activity_code_sender,
                                              NumeroConsecutivo=self.number,
                                              FechaEmision=now,
                                              Emisor=emisor,
                                              CondicionVenta=get_condition_sale(),
                                              MedioPago=get_payment_way(),
                                              )
            receptor = self.gen_receptor(classdoc)
            cedoc.set_Receptor(receptor)
            other_charges = self._gen_other_charges(classdoc)
            if other_charges:
                cedoc.set_OtrosCargos(other_charges)

            cedoc = self._gen_detail_and_resumen(cedoc, classdoc)
            self._add_informacion_referencia(cedoc, classdoc, reference_nc)
        if voucher_type_code == '08':
            rootTag = 'FacturaElectronicaCompra'
            activity_code_buyer = '722003'
            classdoc = FEC
            emisor = self.gen_emisor(classdoc)
            receptor = self.gen_receptor(classdoc)
            cedoc = FEC.FacturaElectronicaCompra(Clave=self.name,
                                                 CodigoActividad=activity_code_sender,
                                                 CodigoActividadReceptor=activity_code_buyer,
                                                 NumeroConsecutivo=self.number,
                                                 FechaEmision=now,
                                                 Emisor=emisor,
                                                 Receptor=receptor,
                                                 CondicionVenta=get_condition_sale(),
                                                 MedioPago=get_payment_way(),
                                                 )
            other_charges = self._gen_other_charges(classdoc)
            if other_charges:
                cedoc.set_OtrosCargos(other_charges)

            cedoc = self._gen_detalle_and_resumen(cedoc, classdoc)
        if voucher_type_code == '09':
            rootTag = 'FacturaElectronicaExportacion'
            classdoc = FEE
            emisor = self.gen_emisor(classdoc)
            cedoc = FEE.FacturaElectronicaExportacion(Clave=self.name,
                                                      CodigoActividad=activity_code_sender,
                                                      NumeroConsecutivo=self.number,
                                                      FechaEmision=now,
                                                      Emisor=emisor,
                                                      CondicionVenta=get_condition_sale(),
                                                      MedioPago=get_payment_way(),
                                                      )
            other_charges = self._gen_other_charges(classdoc)
            if other_charges:
                cedoc.set_OtrosCargos(other_charges)

            receptor = self.gen_receptor(classdoc)
            cedoc = self._gen_detail_and_resumen(cedoc, classdoc)
            cedoc.set_Receptor(receptor)
        if voucher_type_code == '10':
            rootTag = 'ReciboElectronicoPago'
            classdoc = REP
            emisor = self.gen_emisor(classdoc)
            cedoc = REP.ReciboElectronicoPago(Clave=self.name,
                                              CodigoActividad=activity_code_sender,
                                              NumeroConsecutivo=self.number,
                                              FechaEmision=now,
                                              Emisor=emisor,
                                              CondicionVenta=get_condition_sale(),
                                              MedioPago=get_payment_way(),
                                              )
            other_charges = self._gen_other_charges(classdoc)
            if other_charges:
                cedoc.set_OtrosCargos(other_charges)

            receptor = self.gen_receptor(classdoc)
            cedoc = self._gen_detail_and_resumen(cedoc, classdoc)
            cedoc.set_Receptor(receptor)

        xmlType = VOUCHER_TYPE_XMLNS[voucher_type_code]
        ns = HACIENDA_NAMESPACE_URL + xmlType + '"'
        file = tempfile.NamedTemporaryFile(delete=False)
        cedoc.export(file, 0, name_=rootTag, namespacedef_=ns, pretty_print=True)
        file.write(b'\n')
        file.close()
        return self.sign_doc(file.name, ceconfig_id)

    def action_send_to_hacienda(self):
        self.ensure_one()
        company_id = self.company_id
        ceconfig_id = company_id.setting_id or company_id.parent_id.setting_id
        if not ceconfig_id:
            action = self.env.ref("base.action_res_company_form")
            msg = _("Must be selected an Environment in a Company.")
            raise RedirectWarning(msg, action.id, _("Go to Setting"))

        return self._sendXMLtoMH()

    def action_request_state_to_hacienda(self):
        self.ensure_one()
        company_id = self.company_id
        ceconfig_id = company_id.setting_id or company_id.parent_id.setting_id
        if not ceconfig_id:
            action = self.env.ref("base.action_res_company_form")
            msg = _("Must be selected an Environment in a Company.")
            raise RedirectWarning(msg, action.id, _("Go to Setting"))

        return self._enviarMH()

    def action_send_mail(self):
        self._send_mail()

    def action_view_document_reference(self):
        self.ensure_one()
        ref_number = self.ref_ids[0].ref_number

        return {
            'type': 'ir.actions.act_window',
            'name': _('Document Reference'),
            'res_model': 'ce.document',
            'view_mode': 'tree,form',
            'domain': [('name', '=', ref_number)],
        }

    # === BUSINESS METHODS ===#
    def generate_qr_code(self, name):
        qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=20, border=4)
        qr.add_data(name)
        qr.make(fit=True)
        img = qr.make_image()
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        qrcode_img = base64.b64encode(buffer.getvalue())
        self.QR_code = qrcode_img

    def gen_emisor(self, classdoc):
        """Retorna la instancia del emisor

            :param object classdoc: Clase del tipo de documento.
            """
        voucher_type_code = self.voucher_type_code

        if not self.company_id.vat:
            raise ValidationError(_('Your company has not defined an NIF.'))
        if not self.company_id.name:
            raise ValidationError(_('Your company has not defined an Name.'))
        if not self.company_id.street or not len(str(self.company_id.street).strip()):
            action = self.env.ref("base.action_res_company_form")
            msg = _('Your company has not defined a street.')
            raise RedirectWarning(msg, action.id, _("Go to Companies"))

        if self.voucher_type_code == '08':
            partner_id = self.partner_id
        else:
            partner_id = self.company_id.partner_id

        emisor_name = partner_id.name.replace('&', ' ')
        emisor_name = self.limit(emisor_name, 80)
        if not partner_id.identification_id:
            raise ValidationError(_('Your company has not defined a Tax Identification Number Type'))
        identificacion = classdoc.IdentificacionType(Tipo=partner_id.identification_id.code,
                                                     Numero=partner_id.vat.replace('-', ''))
        if not partner_id.email:
            raise ValidationError(_('Your company has not defined an email which is mandatory'))
        if ((partner_id.state_id.code is False) or
                (partner_id.canton_id.code is False) or
                (partner_id.distrito_id.code is False)):
            raise ValidationError(_('Your Company is missing some address required values (State, Canton or Distrito)'))

        emisor = classdoc.EmisorType(Nombre=emisor_name,
                                     Identificacion=identificacion,
                                     # Ubicacion=ubicacion,
                                     CorreoElectronico=partner_id.email)
        if voucher_type_code != '10':
            ubicacion = classdoc.UbicacionType(Provincia=self.char_or_int(partner_id.state_id.code),
                                               Canton=self.char_or_int(partner_id.canton_id.code),
                                               Distrito=self.char_or_int(partner_id.distrito_id.code),
                                               OtrasSenas=self.limit(partner_id.street, 250),
                                               )
            # ubicacion.set_OtrasSenas(self.limit(partner_id.street or "NA", 250))
            emisor.set_Ubicacion(ubicacion)

            if partner_id.neighborhood_id.name:
                # ubicacion.set_Barrio(self.char_or_int(partner_id.neighborhood_id.code))
                ubicacion.set_Barrio(self.limit(partner_id.neighborhood_id.name, 50))

        if partner_id.commercial_name:
            emisor_commercial_name = partner_id.commercial_name.replace('&', ' ')
            emisor.set_NombreComercial(self.limit(emisor_commercial_name, 80))
        if partner_id.phone or partner_id.mobile:
            tel = partner_id.phone if partner_id.phone else partner_id.mobile
            phone = phonenumbers.parse(tel, 'CR')
            emisor.set_Telefono(classdoc.TelefonoType(CodigoPais=phone.country_code,
                                                      NumTelefono=phone.national_number))
        if partner_id.fax and partner_id.country_id:
            if isinstance(partner_id.fax, str):
                fax = int(partner_id.fax.replace('-', ''))
                emisor.set_Fax(classdoc.TelefonoType(CodigoPais=partner_id.country_id.phone_code,
                                                     NumTelefono=fax))

        return emisor

    def gen_receptor(self, classdoc):
        """Logica y validaciones del receptor de tipo de documento.

            :param object classdoc: Clase del tipo de documento.
            :returns: obj del comprador del tipo de documento electronico.
            """

        if not self.partner_id:
            return None

        voucher_type_code = self.voucher_type_code
        if voucher_type_code == '08':
            partner_id = self.company_id.partner_id
        else:
            partner_id = self.partner_id

        if voucher_type_code in ['01', '08']:
            """Factura electrónica"""
            if not partner_id.identification_id:
                raise ValidationError(_('Debe especificar Tipo de identificacion.'))
            if not partner_id.vat:
                raise ValidationError(_('Debe especificar VAT.'))
            if partner_id.country_id == self.env.ref("base.cr"):
                if not partner_id.state_id:
                    raise ValidationError(_('The province of partner must be required.'))
                if partner_id.state_id:
                    if not partner_id.state_id.code:
                        raise ValidationError(
                            'La Provincia del cliente seleccionado no tiene codigo para Hacienda, favor corregir!')
                if not partner_id.canton_id:
                    raise ValidationError(_('Then canton of partner must be required.'))
                if partner_id.canton_id:
                    if not partner_id.canton_id.code:
                        raise ValidationError(
                            'El canton del cliente seleccionado no tiene codigo para Hacienda, favor corregir!')
                if not partner_id.distrito_id:
                    raise ValidationError(_('Then distrito of partner must be required.'))
                if partner_id.distrito_id:
                    if not partner_id.distrito_id.code:
                        raise ValidationError(
                            'El distrito del cliente seleccionado no tiene codigo para Hacienda, favor corregir!')

            if not partner_id.street:
                raise ValidationError(_('The buyer has not defined a street.'))

            receptor_name = self.limit(partner_id.name, 80)
            receptor = classdoc.ReceptorType(Nombre=receptor_name, Identificacion=None)
            receptor.set_Identificacion(classdoc.IdentificacionType(Tipo=partner_id.identification_id.code,
                                                                    Numero=partner_id.vat.replace('-', '')))
            if partner_id.commercial_name:
                receptor_commercial_name = partner_id.commercial_name.replace('&', ' ')
                receptor.set_NombreComercial(self.limit(receptor_commercial_name, 80))

            if voucher_type_code != '10':
                if partner_id.state_id and partner_id.canton_id and partner_id.distrito_id:
                    ubicacion = classdoc.UbicacionType(Provincia=self.char_or_int(partner_id.state_id.code),
                                                       Canton=self.char_or_int(partner_id.canton_id.code),
                                                       Distrito=self.char_or_int(partner_id.distrito_id.code),
                                                       OtrasSenas=self.limit(partner_id.street, 250),
                                                       )
                    # if partner_id.neighborhood_id.code:
                    #     ubicacion.set_Barrio(self.char_or_int(partner_id.neighborhood_id.code))

                    if partner_id.neighborhood_id.name:
                        ubicacion.set_Barrio(self.limit(partner_id.neighborhood_id.name, 50))

                    # ubicacion.set_OtrasSenas(self.limit(partner_id.street or "NA", 250))
                    receptor.set_Ubicacion(ubicacion)

            if partner_id.phone or partner_id.mobile:
                tel = partner_id.phone if partner_id.phone else partner_id.mobile
                phone = phonenumbers.parse(tel, 'CR')
                receptor.set_Telefono(
                    classdoc.TelefonoType(CodigoPais=phone.country_code,
                                          NumTelefono=phone.national_number))
            if partner_id.fax and partner_id.country_id:
                if isinstance(partner_id.fax, str):
                    fax = int(partner_id.fax.replace('-', ''))
                    receptor.set_Fax(
                        classdoc.TelefonoType(CodigoPais=partner_id.country_id.phone_code,
                                              NumTelefono=fax))
            if partner_id.email:
                receptor.set_CorreoElectronico(partner_id.email)

            return receptor

        elif voucher_type_code == '09':
            """Factura electrónica de exportación"""

            if not partner_id.identification_id:
                raise ValidationError(_('Debe especificar Tipo de identificacion.'))
            if not partner_id.vat:
                raise ValidationError(_('Debe especificar VAT.'))
            receptor_name = self.limit(partner_id.name, 80)
            receptor = classdoc.ReceptorType(Nombre=receptor_name, Identificacion=None)
            receptor.set_IdentificacionExtranjero(self.limit(partner_id.vat, 20))
            receptor.set_OtrasSenasExtranjero(partner_id.street or "NA")
            if partner_id.fax and partner_id.country_id:
                if isinstance(partner_id.fax, str):
                    fax = int(partner_id.fax.replace('-', ''))
                    receptor.set_Fax(classdoc.TelefonoType(CodigoPais=partner_id.country_id.phone_code,
                                                           NumTelefono=fax))
            if partner_id.email:
                receptor.set_CorreoElectronico(partner_id.email)

            return receptor
        else:
            """ NC y ND"""

            receptor_name = self.limit(partner_id.name, 80)
            receptor = classdoc.ReceptorType(Nombre=receptor_name, Identificacion=None)

            if partner_id.commercial_name:
                receptor_commercial_name = partner_id.commercial_name.replace('&', ' ')
                receptor.set_NombreComercial(self.limit(receptor_commercial_name, 80))

            if partner_id.country_id == self.env.ref("base.cr"):
                receptor.set_Identificacion(classdoc.IdentificacionType(Tipo=partner_id.identification_id.code,
                                                                        Numero=partner_id.vat.replace('-', '')))
                if partner_id.state_id and partner_id.canton_id and partner_id.distrito_id:
                    ubicacion = classdoc.UbicacionType(Provincia=self.char_or_int(partner_id.state_id.code),
                                                       Canton=self.char_or_int(partner_id.canton_id.code),
                                                       Distrito=self.char_or_int(partner_id.distrito_id.code))
                    if partner_id.neighborhood_id.code:
                        ubicacion.set_Barrio(self.char_or_int(partner_id.neighborhood_id.code))
                    ubicacion.set_OtrasSenas(self.limit(partner_id.street or "NA", 250))
                    receptor.set_Ubicacion(ubicacion)
            else:
                receptor.set_IdentificacionExtranjero(self.limit(partner_id.vat, 20))
                receptor.set_OtrasSenasExtranjero(partner_id.street or "NA")

            if partner_id.phone or partner_id.mobile:
                tel = partner_id.phone if partner_id.phone else partner_id.mobile
                phone = phonenumbers.parse(tel, 'CR')
                receptor.set_Telefono(
                    classdoc.TelefonoType(CodigoPais=phone.country_code,
                                          NumTelefono=phone.national_number))
            if partner_id.fax and partner_id.country_id:
                if isinstance(partner_id.fax, str):
                    fax = int(partner_id.fax.replace('-', ''))
                    receptor.set_Fax(
                        classdoc.TelefonoType(CodigoPais=partner_id.country_id.phone_code,
                                              NumTelefono=fax))
            if partner_id.email:
                receptor.set_CorreoElectronico(partner_id.email)

            return receptor

    def _gen_other_charges(self, classdoc):
        """ Otros cargos que forman parte del costo total de la línea de detalle.

            :param object classdoc: Clase del tipo de documento.
            :returns: list
            """

        other_charges = []
        other_group_id = self.env["account.tax.group"].search(
            [("name", '=', 'Impuesto de servicio 10%'),
             ('company_id', 'parent_of', self.company_id.ids),
             ('country_id', '=', self.env.ref("base.cr").id)], limit=1)
        if self.invoice_id:
            lines = self.invoice_id.invoice_line_ids
        else:
            if 'order_id' in self._fields:
                order_id = self.order_id
                lines = order_id.lines

        for i, line in enumerate(self._iterable_products_xml(lines),  1):
            display_type = False
            if self.invoice_id:
                if line.display_type != 'product':
                    display_type = True

            if not display_type:
                if self.invoice_id:
                    taxes = line.tax_ids
                else:
                    taxes = line.tax_ids_after_fiscal_position

                for t in taxes.filtered(lambda l: l.tax_group_id.id == other_group_id.id):
                    charges = classdoc.OtrosCargosType(TipoDocumento="06",
                                                       MontoCargo=abs(line.price_subtotal * (t.amount / 100)),
                                                       Porcentaje=t.amount,
                                                       Detalle=t.name,
                                                       )
                    other_charges.append(charges)

        return other_charges

    def _iterable_products_xml(self, lines):
        return lines

    def _get_item_total_vals(self, invoice_line, detailed_type):
        """
        :param invoice_line: The lines invoicing.
        :param detailed_type: Mercancias o bienes.
        :return: {
            'total_exempt': 0.0,    # Total exento
            'total_exonerado': 0.0,    # Total exonerado
            'total_taxable'    : 0.0,    # Total grabado con IVA
        }
        """

        currency = self.currency_id
        dict_total = {}
        totals_taxable_vals = defaultdict(int)
        totals_exonerado_vals = defaultdict(int)
        totals_exempt_vals = defaultdict(int)
        exoneration = False

        if (self.invoice_id.fiscal_position_id
                and self.invoice_id.fiscal_position_id.exoneration_id
                and not self.invoice_id.exoneration_id
                and self.voucher_type_id.code != '09'):
            exoneration = True
            self.invoice_id.exoneration_id = self.invoice_id.fiscal_position_id.exoneration_id
        elif (self.invoice_id.fiscal_position_id
              and self.invoice_id.exoneration_id
              and self.voucher_type_id.code != '09'):
            exoneration = True

        for i, line in enumerate(self._iterable_products_xml(invoice_line), 1):
            display_type = False
            if self.invoice_id:
                if line.display_type != 'product':
                    display_type = True

            if not display_type:
                product_id = line.product_id
                if self.invoice_id:
                    quantity = line.quantity
                    taxes = line.tax_ids
                else:
                    quantity = line.qty
                    taxes = line.tax_ids_after_fiscal_position

                if taxes:
                    line_taxes = taxes.compute_all(
                        price_unit=line.price_unit,
                        currency=currency,
                        product=product_id,
                        partner=self.partner_id,
                    )
                else:
                    line_taxes = {
                        'total_excluded': 1 * line.price_unit,
                    }

                price_unit = round(line_taxes['total_excluded'], 5)
                base_line = abs(round(price_unit * quantity, 5))
                porcentaje_exoneracion = 0.0
                
                # Taxes with IVA.
                for t in taxes.filtered(
                        lambda l: l.iva_tax_rate in ["02", "03", "04", "05", "06", "07", "08", "09"]):

                    imp = t
                    if exoneration and self.invoice_id.fiscal_position_id:
                        for tax_map in self.invoice_id.fiscal_position_id.tax_ids:
                            if tax_map.tax_dest_id.id == t.id and \
                                    tax_map.tax_src_id.id in line.product_id.taxes_id.ids:
                                imp = tax_map.tax_src_id

                    if exoneration:
                        fpos = self.invoice_id.fiscal_position_id

                        for tax_map in fpos.tax_ids:
                            if tax_map.tax_dest_id.id == t.id and tax_map.tax_src_id.id == imp.id:
                                original_tax_amount = float(tax_map.tax_src_id.amount) / 100
                                purchase_amount = int(imp.amount - t.amount)
                                porcentaje_exoneracion_calculo = float(purchase_amount) / 100
                                porcentaje_exoneracion = porcentaje_exoneracion_calculo / original_tax_amount
                                break

                    if t.amount:
                        if product_id.detailed_type in detailed_type:
                            # totals_taxable_vals[base_line] = base_line
                            totals_exonerado_vals[base_line] = base_line * porcentaje_exoneracion
                            totals_taxable_vals[base_line] += (base_line * (1 - porcentaje_exoneracion))

                # Taxes exempt.
                for t in taxes.filtered(
                        lambda l: l.iva_tax_rate in ["01"]):

                    imp = t
                    if exoneration and self.invoice_id.fiscal_position_id:
                        for tax_map in self.invoice_id.fiscal_position_id.tax_ids:
                            if tax_map.tax_dest_id.id == t.id and \
                                    tax_map.tax_src_id.id in line.product_id.taxes_id.ids:
                                imp = tax_map.tax_src_id

                    if exoneration:
                        fpos = self.invoice_id.fiscal_position_id

                        for tax_map in fpos.tax_ids:
                            if tax_map.tax_dest_id.id == t.id and tax_map.tax_src_id.id == imp.id:
                                original_tax_amount = float(tax_map.tax_src_id.amount) / 100
                                purchase_amount = int(imp.amount - t.amount)
                                porcentaje_exoneracion_calculo = float(purchase_amount) / 100
                                porcentaje_exoneracion = porcentaje_exoneracion_calculo / original_tax_amount
                                break

                    if not t.amount:
                        if product_id.detailed_type in detailed_type:

                            aa = line_taxes["taxes"]
                            filtrada = list(filter(lambda x: x["name"] == t.name, aa))

                            if (filtrada and not filtrada[0]["amount"]):
                                if totals_taxable_vals[base_line] == 0:
                                    totals_exonerado_vals[base_line] += base_line * porcentaje_exoneracion
                                    totals_exempt_vals[base_line] += base_line

        total_taxable = sum([v for k, v in totals_taxable_vals.items()])
        dict_total["total_taxable"] = total_taxable
        total_exempt = sum([v for k, v in totals_exempt_vals.items()])
        dict_total["total_exempt"] = total_exempt
        total_exonerado = sum([v for k, v in totals_exonerado_vals.items()])
        dict_total["total_exonerado"] = total_exonerado
        return dict_total

    def _gen_detail_and_resumen(self, cedoc, classdoc):
        """Detalle y Resumen

            :param object cedoc: Instancia del Elemento raiz.
            :param object classdoc: Clase del tipo de documento.
            :param char reference_nc: Origen.

            :returns: object cedoc
            """
        condicion_venta = cedoc.get_CondicionVenta()

        if condicion_venta != '01':  # es a credito u otros
            mayor = 1
            for pline in self.invoice_id.invoice_payment_term_id.line_ids:
                if pline.nb_days > mayor:
                    mayor = pline.nb_days
            cedoc.set_PlazoCredito(mayor)

        detail = classdoc.DetalleServicioType()
        currency = self.currency_id
        total_discount = 0.0

        if self.invoice_id:
            lines = self.invoice_id.invoice_line_ids
            _date = self.invoice_id.invoice_date
        else:
            if 'order_id' in self._fields:
                order_id = self.order_id
                lines = order_id.lines
                _date = self.order_id.date_order

        exoneration = False

        if (self.invoice_id.fiscal_position_id
                and self.invoice_id.fiscal_position_id.exoneration_id
                and not self.invoice_id.exoneration_id
                and self.voucher_type_id.code != '09'):
            exoneration = True
            self.invoice_id.exoneration_id = self.invoice_id.fiscal_position_id.exoneration_id
        elif (self.invoice_id.fiscal_position_id
              and self.invoice_id.exoneration_id
              and self.voucher_type_id.code != '09'):
            exoneration = True

        tax_data = self.get_taxed_amount_data(lines)
        total_iva = sum(
            [
                tax_data["02_taxed_amount"],
                tax_data["03_taxed_amount"],
                tax_data["04_taxed_amount"],
                tax_data["05_taxed_amount"],
                tax_data["06_taxed_amount"],
                tax_data["07_taxed_amount"],
                tax_data["08_taxed_amount"],
                tax_data["09_taxed_amount"],
            ]
        )

        total_servicio_gravado = 0.0
        total_servicio_exento = 0.0
        total_mercaderia_gravado = 0.0
        total_mercaderia_exento = 0.0
        total_mercaderia_exonerado = 0.0
        totalServExonerado = 0.0
        base_subtotal = 0.0
        for i, line in enumerate(self._iterable_products_xml(lines),  1):
            discount_amount = 0.0
            display_type = False
            if self.invoice_id:
                if line.display_type != 'product':
                    display_type = True

            if not display_type:
                total_impuestos = 0.0
                product_id = line.product_id

                if self.invoice_id:
                    quantity = line.quantity
                    taxes = line.tax_ids
                else:
                    quantity = line.qty
                    taxes = line.tax_ids_after_fiscal_position

                for tax in taxes:
                    if not tax.code_cr:
                        raise ValidationError(
                            'Por favor configure los campos código y tarifa '
                            'para el impuesto {}'.format(tax.name)
                        )

                if self.voucher_type_code != "10" and not product_id.cabys_code:
                    raise ValidationError(
                        f"El producto {product_id.name} carece de Codigo CABYS, no se puede generar XML. Origen: {self.get_origin_name()}")

                if product_id.cabys_code and len(product_id.cabys_code) < 13:
                    raise UserError(
                        f"El codigo CABYS {product_id.cabys_code} del producto {product_id.name} debe tener minimo 13 digitos para poder ser aceptado por Hacienda, "
                        "de lo contrario sera rechazado incluso existiendo códigos de 12 dígitos correctos.")

                item = classdoc.LineaDetalleType(
                    NumeroLinea=i,
                    # Codigo=self.limit(product_id.cabys_code, 13),
                    CodigoCABYS=self.voucher_type_code in ("01", "02", "03", "04") and product_id.cabys_code or None,
                    Cantidad=abs(quantity),
                    PrecioUnitario=abs(line.price_unit),
                    BaseImponible=0.00 if self.voucher_type_code == "01" else None,
                    ImpuestoAsumidoEmisorFabrica=0.00 if self.voucher_type_code == "01" else None,
                )
                # if self.voucher_type_code in ("01", "02", "03", "04"):
                #     item.set_CodigoCABYS(product_id.cabys_code)

                if 'l10n_cr_medication_registry' in product_id._fields and product_id.l10n_cr_medication_registry:
                    item.set_RegistroMedicamento(self.limit(product_id.l10n_cr_medication_registry, 100))
                if ('l10n_cr_pharmaceutical_form_id' in product_id._fields and
                        product_id.l10n_cr_pharmaceutical_form_id and product_id.l10n_cr_pharmaceutical_form_id.code):
                    item.set_FormaFarmaceutica(product_id.l10n_cr_pharmaceutical_form_id.code)
                if self.voucher_type_code == "09":
                    if product_id.partida_arancelaria and len(product_id.partida_arancelaria) < 12:
                        raise UserError(
                            "Partida arancelaria del producto %s debe tener 12 digitos. Digitos actuales: %s" % (
                                product_id.name, len(product_id.partida_arancelaria)))

                if self.voucher_type_code == '09' and product_id.partida_arancelaria:
                    item.set_PartidaArancelaria(self.limit(product_id.partida_arancelaria, 12))
                if product_id.barcode:
                    item.add_CodigoComercial(
                        classdoc.CodigoType(Tipo='03', Codigo=self.limit(product_id.barcode, 20)))
                if product_id.default_code:
                    item.add_CodigoComercial(
                        classdoc.CodigoType(Tipo='04', Codigo=self.limit(product_id.default_code, 20)))
                if line.product_uom_id:
                    if not line.product_uom_id.code:
                        raise ValidationError('La unidad de medida no tiene codigo para Hacienda.')
                    item.set_UnidadMedida(line.product_uom_id.code)
                    item.set_UnidadMedidaComercial(self.limit(line.product_uom_id.name, 20))
                else:
                    item.set_UnidadMedida('Unid')

                item.set_Detalle(self.limit(line.name, 160))
                if taxes:
                    line_taxes = taxes.compute_all(
                        price_unit=line.price_unit,
                        currency=currency,
                        product=product_id,
                        partner=self.partner_id
                    )
                else:
                    line_taxes = {
                        'total_excluded': 1 * line.price_unit,
                    }

                price_unit = round(line_taxes['total_excluded'], 5)
                base_line = abs(round(price_unit * quantity, 5))
                item.set_MontoTotal(base_line)
                if line.discount > 0:
                    price_wo_discount = quantity * line.price_unit
                    price_with_discount = price_wo_discount * (1 - (line.discount / 100.0))
                    discount_amount = (
                        abs(round(price_with_discount - price_wo_discount, 2))
                        if line.discount
                        else 0
                    )

                    total_discount += discount_amount
                    discount = classdoc.DescuentoType(MontoDescuento=discount_amount,
                                                      NaturalezaDescuento="Descuento Comercial")
                    item.add_Descuento(discount)

                subtotal_line = base_line - discount_amount
                base_subtotal += subtotal_line
                item.set_SubTotal(abs(subtotal_line))
                impuesto_neto = 0.0
                # porcentaje_exoneracion = 0.0

                # Only taxes with codes IVA.
                for t in taxes.filtered(
                        lambda l: l.iva_tax_rate in ["01", "02", "03", "04", "05", "06", "07", "08", "09"]):
                    imp = t
                    if exoneration and self.invoice_id.fiscal_position_id:
                        for tax_map in self.invoice_id.fiscal_position_id.tax_ids:
                            if tax_map.tax_dest_id.id == t.id and \
                                    tax_map.tax_src_id.id in line.product_id.taxes_id.ids:
                                imp = tax_map.tax_src_id

                    impuesto = classdoc.ImpuestoType(Codigo=imp.code_cr, Tarifa=imp.amount)
                    if imp.code_cr in ['01', '07']:
                        impuesto.set_CodigoTarifaIVA(imp.iva_tax_rate or '08')

                    if exoneration:
                        fpos = self.invoice_id.fiscal_position_id
                        exo_doc = self.invoice_id.exoneration_id

                        for tax_map in fpos.tax_ids:
                            if tax_map.tax_dest_id.id == t.id and tax_map.tax_src_id.id == imp.id:
                                # original_tax_amount = float(tax_map.tax_src_id.amount) / 100
                                purchase_amount = int(imp.amount - t.amount)
                                porcentaje_exoneracion_calculo = float(purchase_amount) / 100
                                monto_exoneracion = line.price_subtotal * porcentaje_exoneracion_calculo
                                # porcentaje_exoneracion = porcentaje_exoneracion_calculo / original_tax_amount
                                exoneration = classdoc.ExoneracionType(TipoDocumento=exo_doc.document_type_id.ce_code,
                                                                       NumeroDocumento=exo_doc.document_number,
                                                                       NombreInstitucion=exo_doc.institution_name,
                                                                       FechaEmision=exo_doc.issue_date,
                                                                       PorcentajeExoneracion=purchase_amount,
                                                                       MontoExoneracion=monto_exoneracion,
                                                                       )
                                impuesto.set_Exoneracion(exoneration)
                                break

                    # if t.amount:
                    #     if product_id.detailed_type == 'service':
                    #         totalServExonerado += round(base_line * porcentaje_exoneracion, 5)
                    #         total_servicio_gravado += base_line * (1 - porcentaje_exoneracion)
                    #     else:
                    #         total_mercaderia_exonerado += base_line * porcentaje_exoneracion
                    #         total_mercaderia_gravado += base_line * (1 - porcentaje_exoneracion)
                    # else:
                    #     if product_id.detailed_type == 'service':
                    #         totalServExonerado += round(base_line * porcentaje_exoneracion, 5)
                    #         total_servicio_exento += subtotal_line
                    #     else:
                    #         total_mercaderia_exonerado += base_line * porcentaje_exoneracion
                    #         total_mercaderia_exento += subtotal_line

                    monto_impuesto = float(subtotal_line * imp.amount) / 100
                    impuesto.set_Monto(abs(monto_impuesto))
                    if self.voucher_type_id.code != '09':
                        impuesto_neto += (0
                                          if self.invoice_id.exoneration_id.purchase_amount == 100.00
                                          else (
                                              impuesto.get_Monto()
                                              if not impuesto.get_Exoneracion()
                                              else
                                              impuesto.get_Monto() - impuesto.get_Exoneracion().get_MontoExoneracion()
                                          ))

                    if imp.amount:
                        item.add_Impuesto(impuesto)

                total_service = self._get_item_total_vals(lines, ['service'])
                total_product = self._get_item_total_vals(lines, ['consu', 'product'])
                totals_vals = {"TotalServ": total_service,
                               "TotalMercancias": total_product}
                totals_vals = totals_vals
                if totals_vals["TotalServ"]:
                    total_servicio_gravado = totals_vals["TotalServ"]['total_taxable']
                    total_servicio_exento = totals_vals["TotalServ"]['total_exempt']
                    totalServExonerado = totals_vals["TotalServ"]['total_exonerado']
                if totals_vals["TotalMercancias"]:
                    total_mercaderia_gravado = totals_vals["TotalMercancias"]['total_taxable']
                    total_mercaderia_exento = totals_vals["TotalMercancias"]['total_exempt']
                    total_mercaderia_exonerado = totals_vals["TotalMercancias"]['total_exonerado']

                monto_total_linea = impuesto_neto + abs(subtotal_line)
                total_impuestos += impuesto_neto
                item.set_ImpuestoNeto(abs(impuesto_neto))
                item.set_MontoTotalLinea(abs(monto_total_linea))
                detail.add_LineaDetalle(item)

        if total_mercaderia_exonerado == total_mercaderia_exento:
            total_mercaderia_exonerado = 0
        if totalServExonerado == total_servicio_exento:
            totalServExonerado = 0

        cedoc.set_DetalleServicio(detail)
        resumen = classdoc.ResumenFacturaType(TotalComprobante=abs(self.xml_amount_total), CodigoTipoMoneda =None)

        # if currency.id != self.company_id.currency_id.id:
        if self.invoice_id:
            code_currency_type = classdoc.CodigoMonedaType(CodigoMoneda=self.invoice_id.currency_id.name)
            rate = self.invoice_id.currency_rate
            code_currency_type.set_TipoCambio(abs(rate))
        elif 'order_id' in self._fields:
            code_currency_type = classdoc.CodigoMonedaType(CodigoMoneda=self.order_id.currency_id.name)
            date = _date
            rate = currency.with_context(dict(self._context or {}, date=date)).rate
            rate = round(1.0 / rate, 5)
            code_currency_type.set_TipoCambio(abs(rate))

        resumen.set_CodigoTipoMoneda(code_currency_type)

        resumen.set_TotalServGravados(abs(total_servicio_gravado))
        if self.voucher_type_id.code != '09' and totalServExonerado > 0.0:
            resumen.set_TotalServExonerado(totalServExonerado)
        resumen.set_TotalMercanciasGravadas(abs(total_mercaderia_gravado))
        resumen.set_TotalMercanciasExentas(abs(total_mercaderia_exento))
        resumen.set_TotalServExentos(abs(total_servicio_exento))
        if self.voucher_type_id.code != '09' and total_mercaderia_exonerado > 0.0:
            resumen.set_TotalMercExonerada(total_mercaderia_exonerado)
        total_taxed = total_servicio_gravado + total_mercaderia_gravado
        resumen.set_TotalGravado(round(abs(total_taxed), 5))
        resumen.set_TotalExento(resumen.get_TotalMercanciasExentas() + resumen.get_TotalServExentos())

        if self.voucher_type_id.code != '09':
            resumen.set_TotalExonerado(round(abs(totalServExonerado + total_mercaderia_exonerado), 5))
        if self.voucher_type_id.code != '09':
            total_sale = float(resumen.get_TotalGravado()) + float(resumen.get_TotalExento()) + float(
                resumen.get_TotalExonerado())
        else:
            total_sale = float(resumen.get_TotalGravado()) + float(resumen.get_TotalExento())

        if total_discount > 0.0:
            resumen.set_TotalDescuentos(total_discount)

        resumen.set_TotalVenta(abs(total_sale))

        total_desglose_impuesto = classdoc.TotalDesgloseImpuesto(Codigo="01",
                                                                 CodigoTarifaIVA="08",
                                                                 TotalMontoImpuesto=130.00000)

        resumen.add_TotalDesgloseImpuesto(total_desglose_impuesto)

        resumen.set_TotalVentaNeta(float(resumen.get_TotalVenta()) - float(resumen.get_TotalDescuentos()))
        resumen.set_TotalImpuesto(abs(total_iva))
        if cedoc.get_OtrosCargos():
            total_other_charges = sum([other.get_MontoCargo() for other in cedoc.get_OtrosCargos()])
            resumen.set_TotalOtrosCargos(total_other_charges)

        cedoc.set_ResumenFactura(resumen)
        return cedoc

    def get_desglose_impuesto_data(self, cedoc=None, classdoc=None):
        """fdfdf

        :return: [{
            'tax_code': '01',    # Codigo
            'iva_tax_rate_code': '08',    # CodigoTarifaIVA
            'amount_total'    : 130.0,    # TotalMontoImpuesto
        }]
        """

        # detail_lines = cedoc.get_DetalleServicio().get_LineaDetalle()
        # for line in detail_lines:
        #     for tax in line.get_Impuesto():
        #         tax_code = tax.get_Codigo()
        #         iva_tax_rate_code = tax.get_CodigoTarifaIVA()
        #         amount_total = tax.get_Monto()
        #         self.tax_total_values[tax_code] = {
        #             'iva_tax_rate_code': iva_tax_rate_code,
        #             'amount_total': amount_total,
        #         }

        # tax_total_values = {}

        for move in self:
            if move.invoice_id.is_invoice(include_receipts=True):
                base_lines = move.invoice_id.invoice_line_ids.filtered(lambda line: line.display_type == 'product')
                base_line_values_list = [line._convert_to_tax_base_line_dict() for line in base_lines]
                a = 12
                # sign = move.direction_sign
                # if move.id:
                #     # The invoice is stored so we can add the early payment discount lines directly to reduce the
                #     # tax amount without touching the untaxed amount.
                #     base_line_values_list += [
                #         {
                #             **line._convert_to_tax_base_line_dict(),
                #             'handle_price_include': False,
                #             'quantity': 1.0,
                #             'price_unit': sign * line.amount_currency,
                #         }
                #         for line in move.line_ids.filtered(lambda line: line.display_type == 'epd')
                #     ]
                #
                # kwargs = {
                #     'base_lines': base_line_values_list,
                #     'currency': move.currency_id or move.journal_id.currency_id or move.company_id.currency_id,
                # }

                # if move.id:
                #     kwargs['tax_lines'] = [
                #         line._convert_to_tax_line_dict()
                #         for line in move.line_ids.filtered(lambda line: line.display_type == 'tax')
                #     ]
                # else:
                #     # In case the invoice isn't yet stored, the early payment discount lines are not there. Then,
                #     # we need to simulate them.
                #     epd_aggregated_values = {}
                #     for base_line in base_lines:
                #         if not base_line.epd_needed:
                #             continue
                #         for grouping_dict, values in base_line.epd_needed.items():
                #             epd_values = epd_aggregated_values.setdefault(grouping_dict, {'price_subtotal': 0.0})
                #             epd_values['price_subtotal'] += values['price_subtotal']
                #
                #     for grouping_dict, values in epd_aggregated_values.items():
                #         taxes = None
                #         if grouping_dict.get('tax_ids'):
                #             taxes = self.env['account.tax'].browse(grouping_dict['tax_ids'][0][2])
                #
                #         kwargs['base_lines'].append(self.env['account.tax']._convert_to_tax_base_line_dict(
                #             None,
                #             partner=move.partner_id,
                #             currency=move.currency_id,
                #             taxes=taxes,
                #             price_unit=values['price_subtotal'],
                #             quantity=1.0,
                #             account=self.env['account.account'].browse(grouping_dict['account_id']),
                #             analytic_distribution=values.get('analytic_distribution'),
                #             price_subtotal=values['price_subtotal'],
                #             is_refund=move.move_type in ('out_refund', 'in_refund'),
                #             handle_price_include=False,
                #             extra_context={'_extra_grouping_key_': 'epd'},
                #         ))
                # kwargs['is_company_currency_requested'] = move.currency_id != move.company_id.currency_id
                # move.tax_totals = self.env['account.tax']._prepare_tax_totals(**kwargs)
                # if move.invoice_cash_rounding_id:
                #     rounding_amount = move.invoice_cash_rounding_id.compute_difference(move.currency_id, move.tax_totals['amount_total'])
                #     totals = move.tax_totals
                #     totals['display_rounding'] = True
                #     if rounding_amount:
                #         if move.invoice_cash_rounding_id.strategy == 'add_invoice_line':
                #             totals['rounding_amount'] = rounding_amount
                #             totals['formatted_rounding_amount'] = formatLang(self.env, totals['rounding_amount'], currency_obj=move.currency_id)
                #         elif move.invoice_cash_rounding_id.strategy == 'biggest_tax':
                #             if totals['subtotals_order']:
                #                 max_tax_group = max((
                #                     tax_group
                #                     for tax_groups in totals['groups_by_subtotal'].values()
                #                     for tax_group in tax_groups
                #                 ), key=lambda tax_group: tax_group['tax_group_amount'])
                #                 max_tax_group['tax_group_amount'] += rounding_amount
                #                 max_tax_group['formatted_tax_group_amount'] = formatLang(self.env, max_tax_group['tax_group_amount'], currency_obj=move.currency_id)
                #         totals['amount_total'] += rounding_amount
                #         totals['formatted_amount_total'] = formatLang(self.env, totals['amount_total'], currency_obj=move.currency_id)


    def _add_informacion_referencia(self, cedoc, classdoc, reference_nc):
        """Informacion Referencia

                :param object cedoc: Instancia del Elemento raiz.
                :param object classdoc: Clase del tipo de documento.
                :param char reference_nc: Origen.

                :returns: object cedoc
                """

        info_reference = classdoc.InformacionReferenciaType()
        if self.invoice_id:
            info_reference.set_TipoDoc(self.invoice_id.cod_doc_ref or "04")
        if self.invoice_id and self.invoice_id.cod_doc_ref != '13':
            if self.voucher_type_code == '02':
                numero_ref = self.invoice_id.debit_origin_id.document_id.name
            elif self.voucher_type_code == '03':
                numero_ref = self.invoice_id.numero_ref or reference_nc
            else:
                numero_ref = "%s%s%s%s" % (
                    self.terminal_id.location_id.code,
                    self.terminal_id.code,
                    self.invoice_id.cod_doc_ref,
                    str(self.invoice_id.numero_ref).zfill(10))
                numero_ref = self.invoice_id.gen_key_numeric(numero_ref)
            if not numero_ref:
                raise UserError(_("There is not Clave numerica to modifier."))
            info_reference.set_Numero(numero_ref)
        elif 'order_id' in self._fields and self.order_id:
            info_reference.set_TipoDoc("04")
            if reference_nc:
                numero_ref = reference_nc
            else:
                numero_ref = self.order_id.pos_order_id.clave_cr
            info_reference.set_Numero(numero_ref)
        if self.invoice_id.cod_doc_ref == '08':
            date_issue = self.date_issue
        else:
            date_issue = self.GetTimeNow()
        info_reference.set_FechaEmision(date_issue)
        if self.invoice_id and self.invoice_id.cod_doc_ref != '13':
            info_reference.set_Codigo(self.invoice_id.cod_referencia_id.code or "01")
            info_reference.set_Razon(self.invoice_id.reason_ref or "Anulacion")
        elif 'order_id' in self._fields and self.order_id:
            info_reference.set_Codigo(self.order_id.reference_code_id.code)
            info_reference.set_Razon("Anulacion")

        cedoc.add_InformacionReferencia(info_reference)

    def get_taxed_amount_data(self, lines):
        """Invoice amounts related values.

        Código del impuesto la tarifa del impuesto, Nota #8
        01 IVA
        02 Impuesto Selectivo de Consumo
        03 Impuesto Unico a los Combustibles
        04 Impuesto específico de Bebidas Alcoholicas
        05 Impuesto especifico sobre las bebidas envasadas sin contenido alcoholico y jabones de tocador
        06 Impuesto a los productos de tabaco
        07 IVA (calculo especial)
        08 IVA Regimen de Bienes Usados (Factor)
        12 Impuesto especifico al cemento
        99 Otros

        Código de la tarifa del IVA
        01 Tarifa 0% (Exento)
        02 Tarifa Reducida 1%
        03 Tarifa reducida 2%
        04 Tarifa reducida 4%
        05 Transitorio 0%
        06 Transitorio 4%
        07 Transitorio 8%
        08 Tarifa General 13%
        09 Tarifa reducida 0.5%

        :param list lines: Lines of document.
        """

        iva_data = {
            "total_taxed_amount": 0,
            "02_taxed_base": 0,
            "03_taxed_base": 0,
            "04_taxed_base": 0,
            "05_taxed_base": 0,
            "06_taxed_base": 0,
            "07_taxed_base": 0,
            "08_taxed_base": 0,
            "09_taxed_base": 0,

            "02_taxed_amount": 0,
            "03_taxed_amount": 0,
            "04_taxed_amount": 0,
            "05_taxed_amount": 0,
            "06_taxed_amount": 0,
            "07_taxed_amount": 0,
            "08_taxed_amount": 0,
            "09_taxed_amount": 0,
            "exempt_amount": 0,
        }

        tax_data = [
            line.tax_ids.compute_all(
                price_unit=line.price_subtotal,
                currency=line.currency_id,
                product=line.product_id,
                partner=self.partner_id,
                handle_price_include=False,
            )
            for line in self._iterable_products_xml(lines)
        ]

        iva_data["total_taxed_amount"] = sum(
            line["total_excluded"] for line in tax_data
        )

        for line_taxes in tax_data:
            for tax in line_taxes["taxes"]:
                if not tax["amount"]:
                    iva_data["exempt_amount"] += tax["base"]

                tax_id = self.env["account.tax"].browse(tax["id"])
                if tax_id.iva_tax_rate == '02':
                    iva_data["02_taxed_base"] += tax["base"]
                    iva_data["02_taxed_amount"] += tax["amount"]
                if tax_id.iva_tax_rate == '03':
                    iva_data["03_taxed_base"] += tax["base"]
                    iva_data["03_taxed_amount"] += tax["amount"]
                if tax_id.iva_tax_rate == '04':
                    iva_data["04_taxed_base"] += tax["base"]
                    iva_data["04_taxed_amount"] += tax["amount"]
                if tax_id.iva_tax_rate == '05':
                    iva_data["05_taxed_base"] += tax["base"]
                    iva_data["05_taxed_amount"] += tax["amount"]
                if tax_id.iva_tax_rate == '06':
                    iva_data["06_taxed_base"] += tax["base"]
                    iva_data["06_taxed_amount"] += tax["amount"]
                if tax_id.iva_tax_rate == '07':
                    iva_data["07_taxed_base"] += tax["base"]
                    iva_data["07_taxed_amount"] += tax["amount"]
                if tax_id.iva_tax_rate == '08':
                    iva_data["08_taxed_base"] += tax["base"]
                    iva_data["08_taxed_amount"] += tax["amount"]
                if tax_id.iva_tax_rate == '09':
                    iva_data["09_taxed_base"] += tax["base"]
                    iva_data["09_taxed_amount"] += tax["amount"]

        return iva_data

    def sign_doc(self, filename, ceconfig):
        if ceconfig.state == 'expired':
            action = self.env.ref("base.action_res_company_form")
            msg = _("Certificate is expired.")
            raise RedirectWarning(msg, action.id, _("Go to Setting"))

        if ceconfig.state == 'valid' and ceconfig.days_to_expire() < 0:
            "Si el certificado esta verificado y los dias restante de vencimiento es 0."
            ceconfig.write({'state': 'expired'})
            action = self.env.ref("base.action_res_company_form")
            msg = _("Certificate days to expired.")
            raise RedirectWarning(msg, action.id, _("Go to Setting"))

        ce_name = self.name
        args = 'mv ' + filename
        args = args.split()
        signed_filename = "/tmp/{}.xml".format(ce_name)
        args.append(signed_filename)
        subprocess.run(args)
        xml_f = open(signed_filename, 'rb')
        xml_file = xml_f.read()
        xml_encoded = bytes(xml_file)
        subprocess.call(['rm', '-f', signed_filename])
        hacienda_api = HaciendaApi(ceconfig)
        try:
            xml_signed = hacienda_api.generate_signature(xml_encoded, HACIENDA_RESOLUTION_URL)
        except Exception as e:
            _logger.error(e)
            raise UserError('Error al firmar. Compruebe las credenciales.')

        _logger.info("##### CE FIRMADO: " + signed_filename)

        if not self.xml_file:
            self.write({
                "xml_file": base64.b64encode(xml_signed),
                # "xml_file_name": "%s_%s.xml" % (VOUCHER_TYPE_ABBR[self.voucher_type_code], self.number),
                "xml_file_name": "%s_%s.xml" % (VOUCHER_TYPE_ABBR[self.voucher_type_code], self.name),
            })
        self.generate_qr_code(self.name)
        xml_f.close()
        return True

    def get_origin_name(self):
        return self.invoice_id and self.invoice_id.name or ''

    @staticmethod
    def limit(literal, limit):
        return (literal[:limit - 3] + '...') if len(literal) > limit else literal

    def char_or_int(self, value):
        ret_val = value
        if isinstance(value, str):
            ret_val = int(value)
        return ret_val

    def GetTimeNow(self):
        now_utc = datetime.now(pytz.timezone('UTC'))
        now_cr = now_utc.astimezone(pytz.timezone('America/Costa_Rica'))
        return now_cr

    def NumeroCedula(self, partner):
        inv_cedula = str(partner.vat).zfill(12)
        cedula_emisor = self.limit(inv_cedula, 20)
        return cedula_emisor

    @api.model
    def _sendXMLtoMH(self, max_doc=10):
        if self:
            documents = self
        else:
            documents = self.search([('ind_state', 'in', ['not_sent'])], order='id', limit=max_doc)
        _logger.info('\n_sendXMLtoMH\n %r \n\n', documents)

        if not documents:
            return
        for doc in documents:
            company_id = doc.company_id
            ceconfig = company_id.setting_id or company_id.parent_id.setting_id
            if not ceconfig:
                return

            hacienda_api = HaciendaApi(ceconfig)

            if not doc.xml_file:
                doc.genXML()

            if not doc.xml_file:
                doc.message_post(subject='Informacion:', body='Registro sin XML, no se pudo crear el archivo.')
            else:
                post_json = hacienda_api.postMH(doc, doc.GetTimeNow().strftime("%Y-%m-%dT%H:%M:%S-06:00"))
                response_status = post_json.get('status')
                response_text = post_json.get('text')
                if 200 <= response_status <= 299:
                    doc.state = 'sent'
                    doc.ind_state = 'procesando'
                elif response_status == 429:
                    raise UserError(str(response_text))
                else:
                    if response_text.find('ya fue recibido anteriormente') != -1:
                        doc.state = 'sent'
                        doc.ind_state = 'procesando'
                        doc.message_post(
                            subject='Informacion:',
                            body='Ya recibido anteriormente, se pasa a consultar')
                    else:
                        doc.ind_state = 'error'
                        doc.message_post(subject='Error', body=response_text)

                if not doc.partner_id.email and doc.voucher_type_code != '04':
                    doc.message_post(subject='Email', body='No se envio el email porque la Empresa No tiene un e-mail')
                    doc.state_mail = 'not_mail'

    @api.model
    def _enviarMH(self, max_doc=10, max_dias=1, tipo=None):
        """Consultar Facturas Hacienda"""

        if self:
            documents = self
        else:
            fecha_origen = datetime.now() - timedelta(days=max_dias)
            list_domain = ['recibido', 'procesando']
            if tipo:
                list_domain = tipo
            documents = self.search([
                # ('ind_state', 'in', ['recibido','procesando','not_sent','error'])
                ('ind_state', 'in', list_domain),
                ('create_date', '>=', fecha_origen)
            ], order='id', limit=max_doc)
        _logger.info('\n_enviarMH\n %r \n\n', documents)

        if not documents:
            return

        for doc in documents:
            company_id = doc.company_id
            ceconfig = company_id.setting_id or company_id.parent_id.setting_id
            if not ceconfig:
                return

            hacienda_api = HaciendaApi(ceconfig)
            get_json = hacienda_api.getMH(doc)
            status = get_json['status']
            if 200 <= status <= 299:
                doc.ind_state = get_json.get('ind-estado')
                doc.state = 'accepted' if get_json.get('ind-estado') == 'aceptado' else 'partially'

                if doc.ind_state == 'rechazado' and doc.invoice_id:
                    doc.invoice_id.with_context(
                        cancelled_by_dgii=True
                    ).action_cancel_()

            elif status == 400:
                _logger.warning('Documento:%s no encontrado en Hacienda.  Estado: %s', doc.number,
                                get_json.get('ind-estado'))
                continue
            else:
                _logger.error('Documento: - Error inesperado en Consulta Hacienda - Abortando')
                continue
            if get_json.get('respuesta-xml'):
                doc.write({
                    'xml_mh_file_name': 'MH_%s.xml' % doc.name,
                    'xml_mh_file': get_json.get('respuesta-xml'),
                    'message_detail': self.getDetalleMensaje(get_json.get('respuesta-xml')),
                })

    def getDetalleMensaje(self, xml_mh_file):
        # DetalleMensaje
        xml = str(base64.b64decode(xml_mh_file).decode())
        string_xml_repl = re.sub(' xmlns="[^"]+"', '', xml, count=1)  # Remplaza xmlns por un vacio
        root = ET.fromstring(string_xml_repl)
        message = root.findall('DetalleMensaje')[0].text
        return message

    @api.model
    def _send_mail(self, max_mails=10, max_dias=1):
        """Envia email al cliente. De forma masiva (cron) o para un solo registro (Bton Send Email).

            """

        if self:
            documents = self
        else:
            date_origin = datetime.now() - timedelta(days=max_dias)
            documents = self.search([
                ('ind_state', '=', 'aceptado'),
                ('invoice_type', 'in', ['out_invoice', 'out_refund']),
                ('create_date', '>=', date_origin),
                ('state_mail', 'not in', ['sent', 'not_mail'])], order='id', limit=max_mails)

        _logger.info('\n\n %r \n\n', documents)
        if not documents:
            return

        email_template = self.env.ref(
            'account.email_template_edi_invoice', False)
        if email_template:
            email_template.attachment_ids = [(5, 0, 0)]
        else:
            _logger.warning('El template de factura de email no existe')
            return

        for doc in documents:
            if doc.partner_id and doc.partner_id.email and doc.voucher_type_code != '04':
                # Se agregan los documentos nuevamente en vista de que los metodos anteriores fallaron
                # Adjuntos
                ir_attachment = self.env['ir.attachment'].sudo()
                xml_vals = {'name': str(doc.xml_file_name),
                            'datas': doc.xml_file,
                            'res_id': doc.id,
                            'res_model': self._name,
                            'type': 'binary',
                            }
                attachment_xml_file = ir_attachment.create(xml_vals)
                xml_mh_vals = {'name': str(doc.xml_mh_file_name),
                               'datas': doc.xml_mh_file,
                               'res_id': doc.id,
                               'res_model': self.name,
                               'type': 'binary',
                               }
                attachment_xml_mh = ir_attachment.create(xml_mh_vals)
                attachment_ids = []
                if attachment_xml_file:
                    attachment_ids.append(attachment_xml_file.id)
                if attachment_xml_mh:
                    attachment_ids.append(attachment_xml_mh.id)

                if attachment_ids:
                    email_template.attachment_ids = [(6, 0, attachment_ids)]
                    email_template.subject = "{{ object.company_id.name }} Factura (Ref {{ object.name or 'n/a' }})"

                    email_template.with_context(type='binary',
                                                default_type='binary').send_mail(
                        doc.invoice_id.id,
                        raise_exception=False,
                        force_send=True)

                    # Se eliminan los archivos creados previamente para no generar basura
                    attachment_xml_file.unlink()
                    attachment_xml_mh.unlink()
                    email_template.attachment_ids = [(5, 0, 0)]
                    doc.state_mail = 'sent'
                    doc.message_post(subject='Email', body='Factura enviada')

            else:
                doc.message_post(subject='Email', body='Factura No enviada, la Empresa no tiene email')


class DocumentReference(models.Model):
    _name = 'ce.reference'
    _description = 'Document Reference'

    name = fields.Char('Name')
    ref_doctype = fields.Many2one('ce.reference.document', string='Document Reference Type', required=True)
    ref_number = fields.Char(string='Reference Number', required=True)
    ref_date = fields.Datetime(string='Reference Creation Date', required=True)
    ref_code = fields.Many2one('ce.reference.code', string='Reference Code', required=True)
    ref_reason = fields.Char(string='Reference Reason', required=True)
    company_id = fields.Many2one('res.company', string='Company', required=True)
