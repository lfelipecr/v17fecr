# -*- coding: utf-8 -*-

from datetime import datetime
from odoo.addons.l10n_cr_invoice.hacienda_api import HACIENDA_URL_BASE
from odoo import http
from odoo.exceptions import UserError
from odoo.http import request
import json
import logging
import requests
_logger = logging.getLogger(__name__)


class POSController(http.Controller):

    @http.route('/pos/partner_hacienda_autocomplete', type='json', auth="user")
    def partner_hacienda_autocomplete(self, **kwargs):
        if kwargs.get('vat') and kwargs.get('country_id'):
            vat = kwargs['vat']
            country_id = kwargs['country_id']
            is_cr_partner = bool(country_id == http.request.env.ref("base.cr").id)
            exist_cedula = http.request.env["res.partner"].search_count([('vat', '=', vat)])

            if is_cr_partner and vat and not exist_cedula:
                # company_id = request.env.user.company_id
                url_base = HACIENDA_URL_BASE
                if url_base:
                    # Limpia caracteres en blanco en los extremos
                    url_base = url_base.strip()

                    # Elimina la barra al final de la URL para prevenir error al conectarse
                    if url_base[-1:] == '/':
                        url_base = url_base[:-1]

                    end_point = url_base + '/fe/ae?identificacion=' + vat

                    headers = {
                        'content-type': 'application/json',
                    }

                    # Petición GET a la API
                    try:
                        peticion = requests.get(end_point, headers=headers, timeout=10)
                    except Exception as e:
                        raise UserError(e)

                    # Respuesta de la API
                    if peticion.status_code in (200, 202) and len(peticion._content) > 0:
                        data = {}

                        contenido = json.loads(str(peticion._content, 'utf-8'))
                        # company_id.ultima_respuesta = ultimo_mensaje

                        if 'nombre' in contenido and 'tipoIdentificacion' in contenido:
                            id_type = request.env['ce.identification.type']

                            if 'tipoIdentificacion' in contenido:
                                tipoIdentificacion = contenido.get('tipoIdentificacion')
                                if tipoIdentificacion == '01':  # Cedula Fisica
                                    data["identification_id"] = id_type.search([('code', '=', '01')], limit=1).id
                                elif tipoIdentificacion == '02':  # Cedula Juridica
                                    data["identification_id"] = id_type.search([('code', '=', '02')], limit=1).id
                                elif tipoIdentificacion == '03':
                                    data["identification_id"] = id_type.search([('code', '=', '03')], limit=1).id
                                elif tipoIdentificacion == '04':
                                    data["identification_id"] = id_type.search([('code', '=', '04')], limit=1).id
                                elif tipoIdentificacion == '05':
                                    data["identification_id"] = id_type.search([('code', '=', '05')], limit=1).id

                        if contenido.get('nombre'):
                            name = contenido['nombre']
                            data["name"] = name

                        return data
                    else:
                        output = 'Fecha/Hora: ' + str(datetime.now()) + ', Codigo: ' + str(
                            peticion.status_code) + ', Mensaje: ' + str(peticion._content.decode())
                        _logger.error(output)
