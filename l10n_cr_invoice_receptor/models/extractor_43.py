# -*- coding: utf-8 -*-
from odoo import http, _, fields, SUPERUSER_ID
from odoo.http import request, Response
from datetime import datetime
from odoo.exceptions import UserError, ValidationError
from dateutil.relativedelta import relativedelta
from lxml import etree
from . import FE_43
from . import NC_43
from . import ND_43
from passlib.hash import pbkdf2_sha512
from odoo.osv.expression import OR
import xmltodict
import tempfile
import subprocess
import logging
import os
import json
import xml.etree.ElementTree as ET
import base64

_logger = logging.getLogger(__name__)
NCF_DICT = {
    "31": "e-fiscal",
    "32": "e-consumer",
    "33": "e-debit_note",
    "34": "e-credit_note",
    "41": "e-informal",
    "43": "e-minor",
    "44": "e-special",
    "45": "e-governmental",
    "46": "e-export",
    "47": "e-exterior",
}

TYPE_TAX_INTERNAL_USE = {
    "31": "sale",
    "32": "sale",
    "33": "sale",
    "34": "sale",
    "41": "purchase",
    "43": "purchase",
    "44": "sale",
    "45": "sale",
    "46": "sale",
    "47": "purchase",
}

NETVUX_CODE_ERROR = [
    {'value': "88", 'description': "Error de validacion sintactica del XML por los XSD"},
    {'value': "89", 'description': "Error de validacion"},
    {'value': "99", 'description': "Error al enviar a la DGII"},
]



def l10n_cr_create_partner_from_doc():
    pass

def l10n_cr_create_get_product():
    pass

def l10n_cr_create_invoice():
    pass

def _l10n_cr_prepare_invoice_model():
    pass

def _l10n_cr_gen_otra_mondeda():
    pass

def parse_xsd(xml_file, xsd_file):
    result = {}
    try:
        xml_doc = etree.parse(xml_file)
        xmlschema_doc = etree.parse(xsd_file)
        xmlschema = etree.XMLSchema(xmlschema_doc)
        is_valid = xmlschema.validate(xml_doc)

        validation_errors = []

        if not is_valid:
            for error in xmlschema.error_log:
                if "Missing child element(s)" not in error.message:
                    validation_errors.append(error.message)

        # Si hay errores de validación, lanzar una excepción
        if validation_errors:
            raise etree.DocumentInvalid(", ".join(validation_errors))

        result["message"] = "El documento XML ha sido validado correctamente con respecto al esquema XSD."
        result["valid"] = True

    except etree.XMLSyntaxError as e:
        result["message"] = f"Error de sintaxis XML: {str(e)}"
        result["valid"] = False

    except etree.DocumentInvalid as e:
        result["message"] = f"Error de validación: {str(e)}"
        result["valid"] = False

    except Exception as e:
        result["message"] = f"Error inesperado: {str(e)}"
        result["valid"] = False

    return result


def read_file_parse_xsd(xml_data, path):
    SITE_ROOT = os.path.dirname(os.path.realpath(__file__))
    PARENT_ROOT = os.path.abspath(os.path.join(SITE_ROOT, os.pardir))
    w_dirname_cert = '/data/xsd/'
    w_path_dir_cert = PARENT_ROOT + w_dirname_cert
    file = tempfile.NamedTemporaryFile(delete=False)
    file.write(xml_data)
    file.close()
    filename = file.name
    path_acecf = w_path_dir_cert + path
    result = parse_xsd(filename, path_acecf)
    subprocess.call(['rm', '-f', filename])
    return result
