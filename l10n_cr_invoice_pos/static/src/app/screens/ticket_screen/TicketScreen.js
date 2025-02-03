/** @odoo-module */

import { TicketScreen } from "@point_of_sale/app/screens/ticket_screen/ticket_screen";
import { patch } from "@web/core/utils/patch";

patch(TicketScreen.prototype, {
    async onDoRefund() {
        //Este metodo es llamado al dar clik en Refund

        if (this.pos.is_cr_country()) {
            let order = this.getSelectedOrder();
            let partner = order.get_partner();
            var destinationOrder =
                this.props.destinationOrder && partner === this.props.destinationOrder.get_partner()
                    ? this.props.destinationOrder
                    : this._getEmptyOrder(partner);

            let result = await this.orm.call("pos.order", "get_from_ui", [order.name]);

            if (destinationOrder){
                destinationOrder.reference_nc = result.reference_nc;
                if (result.voucher_code == '01'){
                    destinationOrder.to_invoice = true;
                }
            }
        }

        await super.onDoRefund(...arguments);
    }
});
