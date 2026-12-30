from odoo.addons.component.core import Component
from odoo.addons.connector.components.mapper import mapping


class NetvisorPartnerImportMapper(Component):
    _inherit = "netvisor.partner.import.mapper"

    @mapping
    def name_extension(self, record):
        return {"name_extension": self._get_partner_base(record).get("NameExtension")}
