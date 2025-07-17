/** @odoo-module */

import { Order } from "@point_of_sale/app/store/models";
import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";

//patch(PosStore.prototype, {
//
//    /**
//     * Envia un arreglo con las ordenes al servidor.
//     * @param {Object} orders - Objeto con la lista de ordenes
//     * @param {Object} options - Objeto con los configuracion opcional
//     * @returns {Promise} Promise con la lista de ids generados en el servidor
//     * @private
//     */
//    _save_to_server (orders, options) {
//        let self = this;
//        let server = super._save_to_server(...arguments);
//        server.then(function (result){
//            let currentOrder = self.get_order();
//            if (result.length > 0 && currentOrder){
//                if (result[0].pos_reference == currentOrder.name){
//                    currentOrder.non_document = result[0].non_document;
//                }
//            }
//        });
//
//        return server;
//    },
//});

//patch(Order.prototype, {
//
//    init_from_JSON(json) {
//        super.init_from_JSON(...arguments);
//        this.non_document = json.non_document;
//    },
//    export_as_JSON() {
//        var json = super.export_as_JSON(...arguments);
//        json.non_document = this.non_document;
//        return json;
//    },
//});

