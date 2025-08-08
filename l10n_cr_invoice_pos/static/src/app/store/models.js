/** @odoo-module */

import { Order, Payment } from "@point_of_sale/app/store/models";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";
import { ErrorPopup } from "@point_of_sale/app/errors/popups/error_popup";
import { _t } from "@web/core/l10n/translation";

patch(PosStore.prototype, {

    async _processData(loadedData) {
        await super._processData(...arguments);
        if (this.is_cr_country()){
            this.identification_type = loadedData['ce.identification.type'];
            this.county = loadedData['res.country.county'];
            this.district = loadedData['res.country.district'];
            this.neighborhood = loadedData['res.country.neighborhood'];
        }
    },
    /**
     * Envia un arreglo con las ordenes al servidor.
     * @param {Object} orders - Objeto con la lista de ordenes
     * @param {Object} options - Objeto con los configuracion opcional
     * @returns {Promise} Promise con la lista de ids generados en el servidor
     * @private
     */
    _save_to_server (orders, options) {
        let self = this;
        let server = super._save_to_server(...arguments);

        if (this.is_cr_country()){
            server.then(function (result){
                let currentOrder = self.get_order();
                if (result.length > 0 && currentOrder){
                    if (result[0].pos_reference == currentOrder.name){
                        currentOrder.reference_nc = result[0].reference_nc;
                        currentOrder.consecutivo = result[0].consecutivo;
                        currentOrder.number_electronic = result[0].number_electronic;
                        currentOrder.voucher_name = result[0].voucher_name;
                        currentOrder.QR_code = result[0].QR_code;
                    }
                }
            });
        }
        return server;
    },
    is_cr_country() {
        return this.company.country?.code == "CR";
    },
});

patch(Order.prototype, {

    init_from_JSON(json) {
        super.init_from_JSON(...arguments);
        this.consecutivo = json.consecutivo;
        this.number_electronic = json.number_electronic;
        this.voucher_name = json.voucher_name;
        this.reference_nc = json.referene_nc;
        this.QR_code = json.QR_code;
    },
    export_as_JSON() {
        var json = super.export_as_JSON(...arguments);
        if (!this.pos.is_cr_country()){
            return json;
        }

        json.consecutivo = this.consecutivo;
        json.number_electronic = this.number_electronic;
        json.reference_nc = this.reference_nc;
        json.invoice_id = this.invoice_id;
        json.number_electronic = this.number_electronic;
        json.to_invoice = this.to_invoice;
        json.voucher_name = this.voucher_name;
        json.QR_code = this.QR_code;
        return json;
    },
    export_for_printing() {
        let result = super.export_for_printing(...arguments);
        if (!this.pos.is_cr_country()){
            return result;
        }

        result.partner = this.get_partner();
        result.number_electronic = this.number_electronic;
        result.consecutivo = this.consecutivo;
        result.reference_nc = this.reference_nc;
        result.voucher_name = this.voucher_name;
        result.QR_code = this.QR_code;
        if (this.is_copy) {
            result.is_copy = this.is_copy;
        }
        return result;
    },
    async pay () {
        if (this.pos.is_cr_country()){
            let empty_product_cabys_code = this.validate_empty_product_cabys_code();
            if (empty_product_cabys_code) {
                this.env.services.popup.add(ErrorPopup, {
                    title: _t("Validation Error"),
                    body: _t("There are products without CABYS."),
                });
                return;
            }
        }

        await super.pay(...arguments);
    },
    validate_empty_product_cabys_code() {
        let orderlines = this.get_orderlines();
        const empty_product_cabys_code = orderlines.find(
//            (line) => line.product.cabys_code == undefined || line.product.cabys_code == false
            (line) => line.product.product_cabys_id == undefined || line.product.product_cabys_id == false
        );
        return empty_product_cabys_code;
    },
    isFactura() {
        let partner = this.get_partner();
        if (!partner){
            return false
        }

        if (!partner.identification_id){
            return false;
        }

        if ((partner.identification_id && partner.identification_id[1] !== "Cédula jurídica")){
            return false;
        }

        if ((partner.email == undefined || partner.email == false)) {
            return false;
        }
        return true;
    },
    set_partner(partner) {
        super.set_partner(...arguments);
        if (this.pos.is_cr_country() && this.isFactura()) {
            this.to_invoice = true;
        }
    }
});

