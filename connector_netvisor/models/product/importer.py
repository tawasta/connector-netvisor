import logging

from odoo.exceptions import ValidationError

from odoo.addons.component.core import Component
from odoo.addons.connector.components.mapper import mapping

_logger = logging.getLogger(__name__)


class NetvisorProductImportMapper(Component):
    _name = "netvisor.product.import.mapper"
    _description = "Netvisor Product Import Mapper"
    _usage = "import.mapper"
    _inherit = "base.import.mapper"
    _apply_on = ["netvisor.product"]

    def import_product(self, backend, netvisor_key):
        """
        Import or update a product from Netvisor
        :param backend: Netvisor backend record
        :param netvisor_key: Netvisor id
        :return:
        """
        netvisor_model = self.env["netvisor.product"]
        odoo_model = self.env["product.product"]

        endpoint = f"getproduct.nv?id={netvisor_key}"
        product = backend._api_request_get(endpoint)

        values = self.map_record(product).values()
        values["company_id"] = backend.company_id.id

        existing_record = False

        # Omit empty values to avoid removing existing information from Odoo
        values = {k: v for k, v in values.items() if v}

        # Search for existing binding
        existing_binding = netvisor_model.search(
            [
                ("external_id", "=", netvisor_key),
                ("backend_id", "=", backend.id),
            ],
            limit=1,
        )

        if existing_binding:
            if existing_binding.backend_id.product_import_update:
                # Binding exists: update values
                existing_binding.odoo_id.with_context(skip_export=True).write(values)
                return self.env._(
                    "Updated values for product '%(product)s'",
                    product=existing_binding.display_name,
                )
            else:
                return self.env._("Did not update product due to importer settings")

        # No existing binding
        binding_values = {"backend_id": backend.id, "external_id": netvisor_key}

        # Search for existing product by default code or exact name
        if values.get("default_code"):
            existing_record = odoo_model.search(
                [
                    "|",
                    ("default_code", "=", values["default_code"]),
                    ("name", "=ilike", values["name"]),
                ]
            )

        if existing_record and len(existing_record) > 1:
            raise ValidationError(
                self.env._(
                    "Found multiple matching records: "
                    "%(records)s with values %(values)s",
                    records=str(existing_record.ids),
                    values=str(values),
                )
            )

        if existing_record:
            # Record was found but doesn't have a binding
            binding_values["odoo_id"] = existing_record.id
            existing_binding = netvisor_model.create(binding_values)

            if existing_binding.backend_id.product_import_update:
                existing_binding.with_context(skip_export=True).write(values)
                return self.env._(
                    "Updated values for product '%(product)s'",
                    product=existing_binding.display_name,
                )
        elif backend.product_import_create:
            # No product found. Create a new product and binding
            existing_record = odoo_model.with_context(skip_export=True).create(values)
            binding_values["odoo_id"] = existing_record.id
            netvisor_model.create(binding_values)

            return self.env._(
                "Created a new product '%(product)s'",
                product=existing_record.display_name,
            )
        else:
            return self.env._(
                "Did not create or update product due to importer settings"
            )

    @mapping
    def name(self, record):
        res = {"name": record.get("ProductBaseInformation", {}).get("Name")}

        return res

    @mapping
    def description_sale(self, record):
        res = {
            "description_sale": record.get("ProductBaseInformation", {}).get(
                "Description"
            )
        }

        return res

    @mapping
    def default_code(self, record):
        res = {
            "default_code": record.get("ProductBaseInformation", {}).get("ProductCode")
        }

        return res

    @mapping
    def weight(self, record):
        res = {
            "weight": record.get("ProductBaseInformation", {})
            .get("UnitWeight")
            .replace(",", ".")
        }

        return res

    @mapping
    def sale_ok(self, record):
        res = {
            "sale_ok": record.get("ProductBaseInformation", {}).get("IsSalesProduct")
        }

        return res

    @mapping
    def standard_price(self, record):
        standard_price = record.get("ProductBaseInformation", {}).get("PurchasePrice")

        if standard_price:
            res = {"standard_price": float(standard_price.replace(",", "."))}

        return res

    @mapping
    def active(self, record):
        res = {"active": record.get("ProductBaseInformation", {}).get("IsActive")}

        return res

    @mapping
    def lst_price(self, record):
        lst_price = (
            record.get("ProductBaseInformation", {}).get("UnitPrice").get("#text")
        )
        if lst_price:
            lst_price = float(lst_price.replace(",", "."))

        res = {"lst_price": lst_price}

        return res

    @mapping
    def categ_id(self, record):
        category_name = record.get("ProductBaseInformation", {}).get("ProductGroup")

        if not category_name:
            return

        product_category = self.env["product.category"]
        category_id = product_category.search([("name", "=ilike", category_name)])

        if not category_id:
            # Create a new category
            category_id = product_category.create({"name": category_name})

        return {"categ_id": category_id.id}

    @mapping
    def uom_id(self, record):
        uom_name = record.get("ProductBaseInformation", {}).get("Unit")

        if not uom_name:
            return

        res = {}

        # The search could also try to search units with language (Finnish) in context,
        # for better results
        uom_id = self.env["uom.uom"].search([("name", "=ilike", uom_name)])

        if uom_id:
            res["uom_id"] = uom_id.id

        return res

    @mapping
    def taxes_id(self, record):
        tax = record.get("ProductBookKeepingDetails", {}).get("DefaultVatPercent")

        if not tax:
            return

        res = {}

        # TODO: This can be inaccurate when multiple taxes have same amount
        tax_id = self.env["account.tax"].search(
            [
                ("type_tax_use", "in", ["sale", "none"]),
                ("amount", "=", tax),
                ("amount_type", "=", "percent"),
                ("price_include", "=", False),
            ],
            limit=1,
        )

        if tax_id:
            res["taxes_id"] = tax_id

        return res

    @mapping
    def property_account_income_id(self, record):
        account_number = record.get("ProductBookKeepingDetails", {}).get(
            "DefaultDomesticAccountNumber"
        )

        if not account_number:
            return

        res = {}

        # Account codes are company dependent
        account_id = (
            self.env["account.account"]
            .with_company(self.backend_record.company_id)
            .search([("code", "=", account_number)], limit=1)
        )

        if account_id:
            res["property_account_income_id"] = account_id.id

        return res
