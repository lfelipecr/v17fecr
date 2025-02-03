/** @odoo-module */

import { ReprintReceiptButton } from "@point_of_sale/app/screens/ticket_screen/reprint_receipt_button/reprint_receipt_button";
import { patch } from "@web/core/utils/patch";

patch(ReprintReceiptButton.prototype, {
    async click() {
        let order = this.props.order;
        order.is_copy = true;
        await super.click(...arguments);
    }
});