from odoo import fields, models


class NetvisorProduct(models.Model):
    """Binding Model for the Netvisor Product"""

    _name = "netvisor.product"
    _inherit = "netvisor.binding"
    _inherits = {"product.product": "odoo_id"}
    _description = "Netvisor Product"

    odoo_id = fields.Many2one(
        comodel_name="product.product",
        string="Odoo Product",
        required=True,
        ondelete="cascade",
    )

    _odoo_uniq = models.Constraint(
        "unique(backend_id, odoo_id)",
        "A Netvisor binding for this record already exists.",
    )

    def netvisor_import_products(self, company=False):
        """
        Import all products from Netvisor
        :return:
        """
        backend = self.get_netvisor_backend(company)
        endpoint = "productlist.nv"
        records = backend._api_request_get(endpoint)

        if backend.company_id:
            self = self.with_context(company_id=backend.company_id.id)

        for record in records:
            job_desc = self.env._(
                "Netvisor: import product '%(product)s'",
                product=record.get("NetvisorKey") or record.get("Name"),
            )
            self.with_delay(description=job_desc).netvisor_import_product(
                record.get("NetvisorKey"), backend.company_id
            )

    def netvisor_export_products(self, company):
        """
        Export all products of a company to Netvisor
        :param company: Company record of the backend
        :return:
        """
        # All the company's own and shared products are exported on purpose
        Product = self.env["product.product"]
        records = Product.search(Product._check_company_domain(company))

        for record in records:
            job_desc = self.env._(
                "Netvisor: export product '%(product)s'", product=record.display_name
            )
            self.with_delay(description=job_desc).netvisor_export_product(
                record, company.id
            )

    def netvisor_import_product(self, netvisor_key, company=False):
        """
        Import a product from Netvisor
        :param netvisor_key: Netvisor external ID
        :return:
        """
        backend = self.get_netvisor_backend(company)

        with backend.work_on(self._name) as work:
            importer = work.component(usage="import.mapper")
            return importer.import_product(backend, netvisor_key)

    def netvisor_export_product(self, record, company=False):
        """
        Export a product to Netvisor
        :param record: Product record
        :param company: Company ID
        :return:
        """
        if not company and record.company_id:
            company = record.company_id.id

        backend = self.get_netvisor_backend(company)

        with backend.work_on(self._name) as work:
            exporter = work.component(usage="export.mapper")
            return exporter.export_product(backend, record)
