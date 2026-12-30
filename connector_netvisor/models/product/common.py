from odoo import fields, models


class Product(models.Model):
    _inherit = "product.product"

    netvisor_bind_ids = fields.One2many(
        comodel_name="netvisor.product",
        inverse_name="odoo_id",
        string="Netvisor Bindings",
    )

    def action_netvisor_export_record(self, use_queue=True, company_id=False):
        """
        Export product(s) to Netvisor
        :return:
        """
        for record in self:
            netvisor_model = self.env["netvisor.product"]
            record_company_id = company_id or record.company_id.id

            if record_company_id:
                netvisor_model = netvisor_model.with_context(
                    company_id=record_company_id
                )

            if use_queue:
                # Queued sending
                job_desc = self.env._(
                    "Netvisor: export product '%(product)s'",
                    product=record.display_name,
                )
                netvisor_model.with_delay(description=job_desc).netvisor_export_product(
                    record, record_company_id
                )
            else:
                # Immediate sending
                netvisor_model.netvisor_export_product(record, record_company_id)

    def action_netvisor_import_record(self, company_id=False):
        for record in self:
            netvisor_model = self.env["netvisor.product"]
            record_company_id = company_id or record.company_id.id

            if record_company_id:
                netvisor_model = netvisor_model.with_context(
                    company_id=record_company_id
                )

            for binding in record.netvisor_bind_ids:
                netvisor_model.netvisor_import_product(
                    binding.external_id, record_company_id
                )
