import logging

from odoo import fields
from odoo.exceptions import ValidationError

from odoo.addons.component.core import Component

_logger = logging.getLogger(__name__)


class NetvisorInvoiceExportMapper(Component):
    _name = "netvisor.invoice.export.mapper"
    _description = "Netvisor Invoice Export Mapper"
    _inherit = "base.export.mapper"
    _usage = "export.mapper"
    _apply_on = ["netvisor.invoice"]

    # TODO: Add helper functions to reduce complexity
    # flake8: noqa: C901
    def export_invoice(self, backend, record):
        """
        Export invoice from Odoo to Netvisor
        :param backend: Netvisor backend record
        :param record: Account move record
        :return:
        """
        self._validate(record)

        if not record.netvisor_send:
            return self.env._("Netvisor sending is disabled for this invoice")

        if record.amount_total_signed == 0:
            return self.env._("Zero sum invoice. Skip sending")

        # Force record company for property fields
        company_id = False
        if record.company_id:
            company_id = record.company_id.id
            record = record.with_company(company_id)

        # Send/update partner information to Netvisor before sending
        record.partner_id.action_netvisor_export_record(
            use_queue=False, company_id=company_id
        )
        if (
            record.partner_shipping_id
            and record.partner_id != record.partner_shipping_id
        ):
            record.partner_shipping_id.action_netvisor_export_record(
                use_queue=False, company_id=company_id
            )

        # Send/update product information to Netvisor before sending
        for line in record.invoice_line_ids:
            # Require products for sale invoices
            if record.is_sale_document() and not line.product_id:
                raise ValidationError(
                    self.env._(
                        "Using product in invoice lines is mandatory! "
                        "Please add a product to all invoice lines"
                    )
                )

            line.product_id.action_netvisor_export_record(
                use_queue=False, company_id=record.company_id.id
            )

        # Set correct states
        if record.reversed_entry_id and backend.auto_open_refunds:
            # Mark the to-be-created refund as open immediately
            record.netvisor_status = "open"
        elif record.state == "draft":
            record.netvisor_status = "unsent"
        elif record.state == "cancel":
            record.netvisor_status = "rejected"

        # Create a dict for dimensions items
        # Syntax {analytic_account_id: (analytic_plan_name, analytic_account_name)}
        analytic_accounts = self.env["account.analytic.account"].search([])
        dimensions = dict(
            [(r.id, (r.root_plan_id.name, r.name)) for r in analytic_accounts]
        )
        for line in record.invoice_line_ids:
            msg = self.env._(
                "Only 100% analytic distribution is supported by Netvisor!"
            )
            if line.analytic_distribution:
                for ad in line.analytic_distribution.values():
                    if ad != 100.0:
                        raise ValidationError(msg)

        update_allowed = False
        if record.is_sale_document():
            template = "connector_netvisor.netvisor_salesinvoice"
            endpoint = "salesinvoice.nv"
            update_allowed = backend.customer_invoice_allow_updating
        elif record.is_purchase_document():
            template = "connector_netvisor.netvisor_purchaseinvoice"
            endpoint = "purchaseinvoice.nv"
            update_allowed = backend.purchase_invoice_allow_updating
        else:
            template = False
            raise ValidationError(
                self.env._("Only customer and supplier invoices are supported")
            )

        qweb = self.env["ir.qweb"].with_context(
            inherit_branding=False,
            inherit_branding_auto=False,
        )

        xml_string = qweb._render(
            template,
            {"invoice": record, "backend": backend, "dimensions": dimensions},
        )

        binding_model = self.env["netvisor.invoice"]
        _logger.debug(f"Using XML string {xml_string}")

        binding = binding_model.search(
            [("odoo_id", "=", record.id), ("backend_id", "=", backend.id)]
        )

        if binding and not update_allowed:
            _logger.info(
                self.env._(
                    "Updating invoices is disabled. Not sending '%(invoice)s'.",
                    invoice=record.name,
                )
            )
            return self.env._("Updating invoices to Netvisor is not allowed")

        if binding:
            # Update invoice
            if record.is_sale_document():
                endpoint = f"{endpoint}?method=edit&id={binding.external_id}"
            elif record.is_purchase_document():
                # If posting date is in the past,
                # set it as the first date of this month
                first_day = fields.Date.today().replace(day=1)
                if record.date < first_day:
                    # The date of a posted move is readonly by default
                    record.with_context(skip_readonly_check=True).date = first_day

                endpoint = "purchaseinvoicepostingdata.nv"
                template = "connector_netvisor.netvisor_purchaseinvoicepostingdata"

                # Account codes are company dependent
                invoice = binding.with_company(record.company_id)
                xml_string = qweb._render(
                    template,
                    {"invoice": invoice, "backend": backend, "dimensions": dimensions},
                )
                _logger.info(
                    f"Sending purchase invoice posting data for '{record.name}'"
                )

            backend._api_request_post(endpoint, xml_string)

            msg = self.env._("Updated invoice '%(invoice)s'", invoice=record.name)
        else:
            endpoint = f"{endpoint}?method=add"

            if record.netvisor_sent:
                msg = self.env._(
                    "It seems like this invoice was already sent to Netvisor "
                    "on '%(date)s'. Please contact support to proceed",
                    date=record.netvisor_sent,
                )
                raise ValidationError(msg)

            # Set invoice as sent and commit that
            # to prevent a situation where we manage to send an invoice
            # to Netvisor, but don't receive a reply
            # (due to a timeout or something like that)
            record.netvisor_sent = fields.Datetime.now()
            self.env.cr.commit()  # pylint: disable=invalid-commit

            try:
                res = backend._api_request_post(endpoint, xml_string)
            except ValidationError:
                # Reset the sent state on actual error
                record.netvisor_sent = False
                self.env.cr.commit()  # pylint: disable=invalid-commit
                raise

            if res:
                # Create a binding between Odoo invoice and Netvisor invoice
                binding = binding_model.create(
                    {
                        "backend_id": backend.id,
                        "external_id": res.get("InsertedDataIdentifier"),
                        "odoo_id": record.id,
                    }
                )

                msg = self.env._(
                    "Exported invoice '%(invoice)s' to Netvisor",
                    invoice=record.display_name,
                )
                record.message_post(body=msg)
            else:
                raise ValidationError(
                    self.env._(
                        "Something went wrong when exporting invoice. "
                        "Please see log for more details"
                    )
                )

        # Save sent XML for debugging purposes
        record_name = (record.name or "/").replace("/", "_")
        xml_name = f"{record_name}_netvisor_salesinvoice.xml"
        xml_string = "<?xml version='1.0' encoding='UTF-8'?>" + xml_string
        self.env["ir.attachment"].create(
            {
                "name": xml_name,
                "raw": xml_string,
                "res_model": "account.move",
                "res_id": record.id,
                "mimetype": "application/xml",
            }
        )

        # Update Odoo invoice information
        job_desc = self.env._(
            "Import invoice details for %(invoice)s", invoice=binding.odoo_id.name
        )
        binding.with_delay(description=job_desc).netvisor_import_status(binding.odoo_id)

        if binding.reversed_entry_id:
            # Match credit note to the original invoice
            job_desc = self.env._(
                "Mark invoice %(invoice)s as reversed",
                invoice=binding.reversed_entry_id.name,
            )

            binding.with_delay(description=job_desc).netvisor_match_credit_note()

        return msg

    def _validate(self, record):
        for line in record.invoice_line_ids:
            if line.display_type in ["line_section", "line_subsection", "line_note"]:
                continue

            # Check if there are multiple taxes per line
            taxes = line.tax_ids
            if len(taxes) > 1:
                raise ValidationError(
                    self.env._(
                        "Please define only one tax for invoice line '%(line)s'",
                        line=line.name,
                    )
                )
            elif len(taxes) < 1:
                raise ValidationError(
                    self.env._(
                        "Please define one tax for invoice line '%(line)s'",
                        line=line.name,
                    )
                )

            tax = taxes[0]

            if tax.netvisor_code == "-":
                err = self.env._(
                    "The tax '%(tax)s' is misconfigured. "
                    "Please configure 'Netvisor VAT code' for that",
                    tax=tax.name,
                )
                raise ValidationError(err)

    def export_status_to_netvisor(self, record, netvisor_status=None):
        """
        Export invoice status to Netvisor
        :param record: Invoice record
        :param netvisor_status: Optional Netvisor forced status to export
        """
        # TODO: This is very messy, implement more sane logic

        forced_status = False
        if netvisor_status is not None:
            forced_status = netvisor_status

        if record.payment_state in ["paid", "reversed"] and not forced_status:
            netvisor_status = "paid"
        elif (
            netvisor_status == "unsent"
            and record.is_move_sent
            and record.payment_state != "paid"
            and not forced_status
        ):
            netvisor_status = "open"

        if netvisor_status in ["unsent", "rejected", "dueforpayment"]:
            _logger.info(f"Skipping export of unsupported status '{netvisor_status}'")
            return

        _logger.debug(f"Export '{record.name}' status as '{netvisor_status}'")

        values = {}
        for binding in record.netvisor_bind_ids:
            endpoint = (
                f"updatesalesinvoicestatus.nv?netvisorkey={binding.external_id}"
                f"&status={netvisor_status}"
            )
            binding.backend_id._api_request_post(endpoint, values)

        record.netvisor_status = netvisor_status
        msg = f"Set invoice as '{netvisor_status}' in Netvisor"
        record.message_post(body=msg)
        return msg

    def match_payment(self, record):
        """
        Match a payment in Netvisor to this invoice
        """
        res = None

        backend = record.backend_id
        endpoint = "matchpayment.nv"

        qweb = self.env["ir.qweb"].with_context(
            inherit_branding=False,
            inherit_branding_auto=False,
        )

        for payment in record.odoo_id.reconciled_payment_ids:
            if not payment.netvisor_bind_ids:
                continue
            payment_binding = payment.netvisor_bind_ids[0]

            xml_string = qweb._render(
                "connector_netvisor.netvisor_matchpayment",
                {
                    "payment": payment_binding,
                    "invoice": record,
                },
            )

            res = backend._api_request_post(endpoint, xml_string)

        return res

    def match_credit_note(self, binding):
        """Match credit note"""
        res = None

        reversed_entry = binding.reversed_entry_id
        qweb = self.env["ir.qweb"].with_context(
            inherit_branding=False,
            inherit_branding_auto=False,
        )

        if reversed_entry and reversed_entry.netvisor_bind_ids:
            if len(reversed_entry.netvisor_bind_ids) > 1:
                raise ValidationError(
                    self.env._("Multiple bindings for one invoice is not supported.")
                )
            reversed_binding = reversed_entry.netvisor_bind_ids[0]
            backend = binding.backend_id
            endpoint = "matchcreditnote.nv"

            xml_string = qweb._render(
                "connector_netvisor.netvisor_matchcreditnote",
                {"invoice": binding, "reverse": reversed_binding},
            )

            try:
                res = backend._api_request_post(endpoint, xml_string)
            except ValidationError as e:
                # TODO: Handle specific errors more gracefully
                if "INVALID_DATA" in str(e):
                    _logger.warning(e)
                    # TODO: put "mark as paid" logic behind a setting,
                    # if it's necessary at all
                    return self.env._("The invoice doesn't have a voucher in Netvisor")

                    # A credit note without a voucher cannot be allocated
                    # Just mark the invoice as paid
                    # reversed_entry.netvisor_status = "paid"
                    # binding.netvisor_export_status(reversed_entry
                else:
                    _logger.error(e)
                    raise

        else:
            res = self.env._("No refunded invoice to match")

        return res
