/** @odoo-module */

import { PartnerDetailsEdit } from "@point_of_sale/app/screens/partner_list/partner_editor/partner_editor";
import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";

patch(PartnerDetailsEdit.prototype, {
    setup() {
        super.setup();
        if (this.pos.is_cr_country()){
            this.intFields = this.intFields.concat(['canton_id', 'distrito_id', 'neighborhood_id', 'identification_id']);
            const partner = this.props.partner;
            this.changes.identification_id = partner.identification_id ? partner.identification_id[0] : "";
            this.changes.canton_id = partner.canton_id ? partner.canton_id[0] : "";
            this.changes.distrito_id = partner.distrito_id ? partner.distrito_id[0] : "";
            this.changes.neighborhood_id = partner.neighborhood_id ? partner.neighborhood_id[0] : "";
        }
        this.notification = useService("pos_notification");
        this.rpc = useService("rpc");
    },
    async refreshData(){
        self = this;
        const vat = this.changes.vat;
        const country_id = this.changes.country_id;
        try {
            let data = await this.rpc('/pos/partner_hacienda_autocomplete',
                {vat: vat, country_id: country_id}
            );
            if (data){
                this.changes.name = data.name;
                this.changes.identification_id = data.identification_id;
                this.saveChanges();
            }
            else {
                this.notification.add(
                    _t("Not found payer with this RNC or already exists!."),
                    9000
                );
            }
        } catch (error) {
            self.notification.add(
                _t("Unable to connection."),
                9000
            );
        }
    }
});
