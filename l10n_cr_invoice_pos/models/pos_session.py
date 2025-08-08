# -*- coding: utf-8 -*-

from odoo import models
import logging
_logger = logging.getLogger(__name__)


class PosSession(models.Model):
    _inherit = "pos.session"

    def _loader_params_product_product(self):
        result = super()._loader_params_product_product()
        if self.company_id.country_code == 'CR':
            result['search_params']['fields'].append('product_cabys_id')
        return result

    def _loader_params_res_partner(self):
        result = super()._loader_params_res_partner()
        if self.company_id.country_code == 'CR':
            result['search_params']['fields'].append('vat')
            result['search_params']['fields'].append('identification_id')
            result['search_params']['fields'].append('country_id')
            result['search_params']['fields'].append('state_id')
            result['search_params']['fields'].append('canton_id')
            result['search_params']['fields'].append('distrito_id')
            result['search_params']['fields'].append('neighborhood_id')
            result['search_params']['fields'].append('street')
        return result

    def _pos_ui_models_to_load(self):
        result = super()._pos_ui_models_to_load()
        if self.company_id.country_code == 'CR':
            result.extend([
                'ce.identification.type',
                'res.country.county',
                'res.country.district',
                'res.country.neighborhood',
                'ce.product.cabys',
            ])
        return result

    def _loader_params_ce_identification_type(self):
        return {
            'search_params': {
                'fields': ['id', 'name']
            }
        }

    def _get_pos_ui_ce_identification_type(self, params):
        return self.env['ce.identification.type'].search_read(**params['search_params'])

    def _loader_params_res_country_state(self):
        return {
            'search_params': {
                'domain': [('country_id', '=', self.env.company.country_id[0].id)],
                'fields': ['id', 'name', 'country_id']
            }
        }

    def _get_pos_ui_res_country_state(self, params):
        return self.env['res.country.state'].search_read(**params['search_params'])

    # Canton
    def _loader_params_res_country_county(self):
        return {
            'search_params': {
                'fields': ['id', 'name', 'state_id']
            }
        }

    def _get_pos_ui_res_country_county(self, params):
        return self.env['res.country.county'].search_read(**params['search_params'])

    # Distritos
    def _loader_params_res_country_district(self):
        return {
            'search_params': {
                'fields': ['id', 'name', 'county_id']
            }
        }

    def _get_pos_ui_res_country_district(self, params):
        return self.env['res.country.district'].search_read(**params['search_params'])

    # Barrios
    def _loader_params_res_country_neighborhood(self):
        return {
            'search_params': {
                'fields': ['id', 'name', 'district_id']
            }
        }

    def _get_pos_ui_res_country_neighborhood(self, params):
        return self.env['res.country.neighborhood'].search_read(**params['search_params'])

    # CABYS
    def _loader_params_ce_product_cabys(self):
        return {
            'search_params': {
                'fields': ['id', 'name']
            }
        }

    def _get_pos_ui_ce_product_cabys(self, params):
        return self.env['ce.product.cabys'].search_read(**params['search_params'])
