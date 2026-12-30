from lxml import etree

from .common import NetvisorCommon


class TestExportCustomer(NetvisorCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # The partner exported to the Netvisor test environment to get the
        # expected XML and the responses in tests/fixtures
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Testi & Ääkkönen Oy",
                "is_company": True,
                "ref": "NVTEST-001",
                "company_registry": "1234569-8",
                "street": "Testikatu 1 A 2",
                "street2": "PL 123",
                "zip": "00100",
                "city": "Helsinki",
                "country_id": cls.env.ref("base.fi").id,
                "phone": "+358 40 1234567",
                "email": "info@example.com",
                "email_invoicing_address": "invoices@example.com",
                "website": "https://www.example.com",
                "edicode": "003712345698",
                "einvoice_operator_id": cls.env.ref(
                    "l10n_fi_edicode.operator_einvoice_003723327487"
                ).id,
                "customer_invoice_transmit_method_id": cls.env.ref(
                    "account_invoice_transmit_method.mail"
                ).id,
                "comment": "<p>Test note</p>",
            }
        )

    def _get_partner_bindings(self):
        return self.env["netvisor.partner"].search([("odoo_id", "=", self.partner.id)])

    def test_export_new_customer_sends_expected_xml_and_creates_binding(self):
        self.netvisor_responses = {
            ("GET", "customerlist.nv?keyword=NVTEST-001"): (
                "customerlist_empty_response.xml"
            ),
            ("POST", "customer.nv?method=add"): "customer_add_response.xml",
        }

        self.partner.action_netvisor_export_record(company_id=self.company.id)

        self.assertEqual(
            self.get_requested_endpoints(),
            [
                ("GET", "customerlist.nv?keyword=NVTEST-001"),
                ("POST", "customer.nv?method=add"),
            ],
        )
        self.assertNetvisorXml(self.netvisor_requests[1][2], "customer_request.xml")
        self.assertRecordValues(
            self._get_partner_bindings(),
            [{"backend_id": self.backend.id, "external_id": 6}],
        )

    def test_export_customers_of_two_companies_go_to_own_backends(self):
        other_company = self.env["res.company"].create(
            {"name": "Other Netvisor Test Company", "company_registry": "1234569-8"}
        )
        other_backend = self.backend.copy({"company_id": other_company.id})
        other_partner = self.env["res.partner"].create(
            {
                "name": "Other company customer",
                "ref": "NVTEST-002",
                "company_id": other_company.id,
            }
        )
        self.partner.company_id = self.company
        self.netvisor_responses = {
            ("GET", "customerlist.nv?keyword=NVTEST-001"): (
                "customerlist_empty_response.xml"
            ),
            ("GET", "customerlist.nv?keyword=NVTEST-002"): (
                "customerlist_empty_response.xml"
            ),
            ("POST", "customer.nv?method=add"): "customer_add_response.xml",
        }

        (other_partner | self.partner).action_netvisor_export_record()

        self.assertEqual(other_partner.netvisor_bind_ids.backend_id, other_backend)
        self.assertEqual(self.partner.netvisor_bind_ids.backend_id, self.backend)

    def test_export_from_other_active_company_reads_backend_company_values(self):
        # The transmit method is company-dependent. "post" in the backend's
        # company means that no invoicing email is sent to Netvisor.
        self.partner.customer_invoice_transmit_method_id = self.env.ref(
            "account_invoice_transmit_method.post"
        )
        self.netvisor_responses = {
            ("GET", "customerlist.nv?keyword=NVTEST-001"): (
                "customerlist_empty_response.xml"
            ),
            ("POST", "customer.nv?method=add"): "customer_add_response.xml",
        }
        main_company = self.env.ref("base.main_company")
        partner = self.partner.with_context(
            allowed_company_ids=[main_company.id, self.company.id]
        )

        partner.action_netvisor_export_record(company_id=self.company.id)

        sent_xml = etree.fromstring(self.netvisor_requests[1][2].strip().encode())
        self.assertEqual(sent_xml.findtext(".//emailinvoicingaddress"), "")

    def test_export_bound_customer_sends_edit_to_bound_id(self):
        self.env["netvisor.partner"].create(
            {
                "backend_id": self.backend.id,
                "odoo_id": self.partner.id,
                "external_id": 5,
            }
        )
        self.netvisor_responses = {
            ("POST", "customer.nv?method=edit&id=5"): "edit_response.xml",
        }

        self.partner.action_netvisor_export_record(company_id=self.company.id)

        self.assertEqual(
            self.get_requested_endpoints(),
            [("POST", "customer.nv?method=edit&id=5")],
        )
        self.assertNetvisorXml(self.netvisor_requests[0][2], "customer_request.xml")
        self.assertRecordValues(
            self._get_partner_bindings(),
            [{"backend_id": self.backend.id, "external_id": 5}],
        )
