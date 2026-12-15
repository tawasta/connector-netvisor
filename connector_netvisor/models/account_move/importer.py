import logging

from odoo.exceptions import ValidationError

from odoo.addons.component.core import Component
from odoo.addons.connector.components.mapper import mapping

_logger = logging.getLogger(__name__)


class NetvisorInvoiceImportMapper(Component):
    _name = "netvisor.invoice.import.mapper"
    _description = "Netvisor Invoice Import Mapper"
    _usage = "import.mapper"
    _inherit = "base.import.mapper"
    _apply_on = ["netvisor.invoice"]

    def import_status_from_netvisor(self, record):
        """
        Update invoice status
        :param netvisor_key: Netvisor external id
        :return:
        """

        binding = record.netvisor_bind_ids.filtered(
            lambda r: r.backend_id.company_id == record.company_id
        )

        if not binding:
            raise ValidationError(
                self.env._("Please send the invoice to Netvisor first")
            )

        if record.is_sale_document():
            endpoint = f"getsalesinvoice.nv?netvisorkey={binding.external_id}"
        elif record.is_purchase_document():
            endpoint = f"getpurchaseinvoice.nv?netvisorkey={binding.external_id}"
        else:
            # No other invoice types are supported
            raise ValidationError(
                self.env._("Only customer and supplier invoices are supported")
            )

        invoice = binding.backend_id._api_request_get(endpoint)

        if not invoice:
            return self.env._("Invoice not found from Netvisor")

        res = ""

        # If invoice number doesn't match, update it
        invoice_number = invoice.get("SalesInvoiceNumber") or invoice.get(
            "PurchaseInvoiceNumber"
        )
        if invoice_number and record.name != invoice_number:
            res += (
                self.env._(
                    "Updated invoice number to %(number)s", number=invoice_number
                )
                + "\n"
            )
            record.name = invoice_number

        # If payment reference doesn't match, update it
        payment_reference = invoice.get("SalesInvoiceReferencenumber") or invoice.get(
            "PurchaseInvoiceReferencenumber"
        )
        if payment_reference and record.payment_reference != payment_reference:
            res += (
                self.env._(
                    "Updated payment reference to %(reference)s",
                    reference=payment_reference,
                )
                + "\n"
            )
            record.payment_reference = payment_reference

        # If invoice date doesn't match, update it
        invoice_status = invoice.get("InvoiceStatus")
        if isinstance(invoice_status, dict):
            # Sales invoice returns a dict
            invoice_status = invoice_status.get("#text")

        if invoice_status:
            invoice_status = invoice_status.lower().replace(" ", "")

        if record.netvisor_status != invoice_status:
            res += (
                self.env._(
                    "Updated Netvisor status from '%(old_status)s' to '%(new_status)s'",
                    old_status=record.netvisor_status,
                    new_status=invoice_status,
                )
                + "\n"
            )
            binding.action_update_invoice_status(invoice_status)

        if not res:
            res = self.env._("Invoice details are up to date. Nothing to do")

        return res

    def import_purchase_invoice(self, backend, netvisor_key, update=False):
        """
        Import or update a purchase invoice from Netvisor.
        :param backend: Netvisor backend record
        :param record: Purchase invoice record
        :return:
        """
        netvisor_model = self.env["netvisor.invoice"]

        endpoint = f"getpurchaseinvoice.nv?netvisorkey={netvisor_key}"
        raw_response = backend._api_request_get(endpoint)
        attachments = raw_response.get("Attachments", {}).get("Attachment", {})
        if isinstance(attachments, dict) and attachments:
            # Always put lines in a list
            attachments = [attachments]

        values = self.map_record(raw_response).values()
        values["company_id"] = backend.company_id.id
        _logger.debug(values)
        netvisor_key = raw_response.get("PurchaseInvoiceNetvisorKey")

        # Search for existing binding
        existing_binding = netvisor_model.search(
            [
                ("external_id", "=", netvisor_key),
                ("backend_id", "=", backend.id),
            ],
            limit=1,
        )

        if existing_binding and not update:
            # Updating purchase invoices is not implemented
            return self.env._("Purchase invoice already imported. Nothing to do")

        account_move = self.env["account.move"]

        if not update:
            # Create a new invoice
            invoice_line_ids = values.pop("invoice_line_ids")
            invoice = account_move.create(values)
            invoice.write({"invoice_line_ids": invoice_line_ids})

            # Import attachments
            for attachment in attachments:
                values = dict(
                    datas=attachment.get("AttachmentBase64Data"),
                    name=attachment.get("FileName", "n/a"),
                    store_fname=attachment.get("FileName", "n/a"),
                    type="binary",
                    res_model="account.move",
                    res_id=invoice.id,
                    mimetype=attachment.get("ContentType", "Unknown"),
                    description=attachment.get("Comment"),
                )

                self.env["ir.attachment"].create(values)
                values.pop("datas")
                _logger.debug(f"Created attachment with values {values}")

            # Create a binding
            binding_values = {
                "backend_id": backend.id,
                "external_id": netvisor_key,
                "odoo_id": invoice.id,
                "netvisor_raw_content": raw_response,
            }

            netvisor_model.create(binding_values)
            msg = self.env._(
                "Updated invoice with Odoo ID '%(invoice_id)s'", invoice_id=invoice.id
            )
        else:
            # Update the invoice information
            existing_binding.netvisor_raw_content += "\n" + str(raw_response)
            invoice = existing_binding.odoo_id
            invoice.invoice_line_ids = False
            invoice.write(values)
            invoice.message_post(body=self.env._("Updated values from Netvisor"))
            msg = self.env._(
                "Updated invoice with Odoo ID '%(invoice_id)s'", invoice_id=invoice.id
            )

        return msg

    # Netvisor, Odoo
    direct = [
        ("PurchaseInvoiceNumber", "name"),
        ("PurchaseInvoiceReferencenumber", "payment_reference"),
        ("PurchaseInvoiceOurReference", "ref"),
        # TODO: PurchaseInvoiceYourReference
        # TODO: PurchaseInvoiceAgreementIdentifier
        ("PurchaseInvoiceDescription", "narration"),
    ]

    @mapping
    def invoice_date(self, record):
        purchase_value_date = record.get("PurchaseInvoiceValueDate", False)
        value_date = purchase_value_date and purchase_value_date.get("#text", False)
        invoice_date = record.get("PurchaseInvoiceDate").get("#text")

        res = {
            # Value date isn't always set
            "date": value_date or invoice_date,
            "invoice_date": invoice_date,
        }

        return res

    @mapping
    def invoice_date_due(self, record):
        date = record.get("PurchaseInvoiceDueDate").get("#text")

        res = {"invoice_date_due": date}

        return res

    @mapping
    def partner_id(self, record):
        code = record.get("VendorCode")
        name = record.get("VendorName")
        company_registry = record.get("VendorOrganizationIdentifier")

        res_partner = self.env["res.partner"]
        partner_id = False

        # 1. Try to find partner by ref
        if not partner_id and code:
            partner_id = res_partner.search(
                [("ref", "=", code)],
                limit=1,
            )

        # 2. Try to find partner by company registry
        if not partner_id and company_registry:
            partner_id = res_partner.search(
                [("company_registry", "=", company_registry)],
                limit=1,
            )

        # 3. Try to find partner by vat code
        if not partner_id and company_registry:
            partner_id = res_partner.search(
                [("vat", "=", company_registry)],
                limit=1,
            )

        # 4. Try to find partner by exact name
        if not partner_id and name:
            # Try to find partner by exact name
            partner_ids = res_partner.search(
                [("name", "=ilike", name)],
            )
            if len(partner_ids) == 1:
                # Only use exact match
                partner_id = partner_ids

        # 5. Create a new partner
        if not partner_id:
            # Only use an exact match, otherwise create a new partner

            vendor_country_id = False
            if record.get("VendorCountry"):
                vendor_country = self.env["res.country"].search(
                    [("name", "=ilike", record["VendorCountry"])], limit=1
                )
                if vendor_country:
                    vendor_country_id = vendor_country.id

            partner_id = res_partner.create(
                {
                    "name": name,
                    "company_registry": company_registry,
                    "is_company": company_registry is not False,
                    "ref": code,
                    "street": record.get("VendorAddressline"),
                    "zip": record.get("VendorPostnumber"),
                    "city": record.get("VendorTown"),
                    "country_id": vendor_country_id,
                }
            )

        res = {"partner_id": partner_id.id}
        return res

    @mapping
    def move_type(self, record):
        if record.get("InvoiceNetvisorKey"):
            # Sale invoice
            move_type = "out_invoice"
        elif record.get("PurchaseInvoiceNetvisorKey"):
            # Purchase invoice
            move_type = "in_invoice"

        return {"move_type": move_type}

    @mapping
    def invoice_line_ids(self, record):
        invoice_line_ids = list()

        invoice_lines_list = record.get("InvoiceLines")

        move_type = self.move_type(record).get("move_type", False)
        if invoice_lines_list.get("InvoiceLine"):
            # Sale invoice
            invoice_lines = invoice_lines_list.get("InvoiceLine")
        elif invoice_lines_list.get("PurchaseInvoiceLine"):
            # Purchase invoice
            invoice_lines = invoice_lines_list.get("PurchaseInvoiceLine")

        if isinstance(invoice_lines, dict):
            # Always put lines in a list
            invoice_lines = [invoice_lines]

        for line in invoice_lines:
            invoice_line_ids.append(
                (0, False, self.get_invoice_line(record, line, move_type))
            )

        res = {"invoice_line_ids": invoice_line_ids}

        return res

    # noinspection PyPep8Naming
    def get_invoice_line(self, record, line, move_type):
        # TODO: an option to auto-create new products by code or name
        # TODO: break this method into smaller methods

        product_name = line.get("ProductName", "")
        product_code = line.get("ProductCode", "")
        line_values = {}

        # region Line quantity
        # TODO: Should there be some logic between ordered amount and delivered amount?
        delivered = line.get("DeliveredAmount") or 0
        delivered = self._str_to_float(delivered)

        if delivered == 0:
            ordered = line.get("OrderedAmount") or 0
            ordered = self._str_to_float(ordered)

        quantity = delivered or ordered or 1

        # In Odoo the invoice type dictates the sign, not the sign on the qty
        qty_factor = -1 if "refund" in move_type else 1
        # endregion

        # region Unit price
        # Untaxed amount
        line_sum = line.get("LineNetSum", 0)
        line_sum = self._str_to_float(line_sum)

        discount = line.get("DiscountPercentage", 0)
        discount = self._str_to_float(discount)

        price_unit = line_sum / quantity
        if discount:
            # In Netvisor, the discount is included in unit price
            price_unit = price_unit / (1 - discount / 100)

        # endregion

        # region VAT
        vat_percent = line.get("VatPercent", 0)
        vat_code = line.get("VatCode")
        vat_percent = self._str_to_float(vat_percent)

        if vat_percent:
            AccountTax = self.env["account.tax"].sudo()

            tax_scope = "purchase" if move_type == "in_invoice" else "sale"

            tax_vals = {
                "amount": vat_percent,
                "type_tax_use": tax_scope,
                "price_include": False,
            }

            if vat_code:
                tax_vals["netvisor_code"] = vat_code

            _logger.debug(f"Using tax values {tax_vals}")
            tax = AccountTax.search([(k, "=", v) for k, v in tax_vals.items()], limit=1)

            if not tax:
                # Tax not found in Odoo, create one
                # "price_include" is computed, only the override can be set
                tax_vals.pop("price_include")
                tax_vals["price_include_override"] = "tax_excluded"
                tax_vals["name"] = f"{vat_percent} %"
                tax = AccountTax.create(tax_vals)

            line_values["tax_ids"] = [(4, tax.id)]
        # endregion

        line_values.update(
            {
                "netvisor_key": line.get("NetvisorKey"),
                "name": line.get("Description", ""),
                "discount": discount,
                "price_unit": price_unit,
                "purchase_price": self._str_to_float(line.get("PurchasePrice", 0)),
                "quantity": quantity * qty_factor,
            }
        )

        if line.get("Unit", False):
            uom = self.env["uom.uom"]
            unit = uom.search([("name", "=ilike", line.get("Unit"))], limit=1)

            if unit:
                line_values["product_uom_id"] = unit.id

        product_id = self.env["product.product"].search(
            [
                "|",
                ("name", "=", product_name),
                ("default_code", "=", product_code),
            ]
        )

        if len(product_id) == 1:
            line_values["product_id"] = product_id.id
        else:
            if product_code:
                line_values["name"] = f"[{product_code}] {product_name}"
            elif product_name:
                line_values["name"] = product_name
            else:
                line_values["name"] = line.get("Description")

        return line_values

    def _str_to_float(self, string_value):
        res = string_value
        if isinstance(string_value, str):
            res = float(string_value.replace(",", "."))

        return res
