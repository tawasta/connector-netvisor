from odoo import Command

from odoo.addons.queue_job.tests.common import trap_jobs

from .common import NetvisorCommon


class TestExportProduct(NetvisorCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env["account.tax.group"].create(
            {
                "name": "VAT",
                "company_id": cls.company.id,
                "country_id": cls.env.ref("base.fi").id,
            }
        )
        sales_tax = cls.env["account.tax"].create(
            {
                "name": "25.5 %",
                "amount": 25.5,
                "type_tax_use": "sale",
                "company_id": cls.company.id,
            }
        )
        income_account = cls.env["account.account"].create(
            {"code": "3000", "name": "Sales", "account_type": "income"}
        )
        # The product exported to the Netvisor test environment to get the
        # expected XML and the responses in tests/fixtures
        cls.product = cls.env["product.product"].create(
            {
                "name": "Öljyämpäri",
                "default_code": "NVTEST-P001",
                "categ_id": cls.env["product.category"].create({"name": "Goods"}).id,
                "description_sale": "Sales description & <test>",
                "list_price": 12.5,
                "uom_id": cls.env.ref("uom.product_uom_unit").id,
                "standard_price": 7.25,
                "sale_ok": True,
                "barcode": "2001234567893",
                "taxes_id": [Command.set(sales_tax.ids)],
                "property_account_income_id": income_account.id,
                "weight": 1.5,
            }
        )

    def _get_product_bindings(self):
        return self.env["netvisor.product"].search([("odoo_id", "=", self.product.id)])

    def test_export_new_product_sends_expected_xml_and_creates_binding(self):
        self.netvisor_responses = {
            ("POST", "product.nv?method=add"): "product_add_response.xml",
        }

        self.product.action_netvisor_export_record(
            use_queue=False, company_id=self.company.id
        )

        self.assertEqual(
            self.get_requested_endpoints(), [("POST", "product.nv?method=add")]
        )
        self.assertNetvisorXml(self.netvisor_requests[0][2], "product_request.xml")
        self.assertRecordValues(
            self._get_product_bindings(),
            [{"backend_id": self.backend.id, "external_id": 9}],
        )

    def test_export_from_other_active_company_sends_backend_company_values(self):
        self.netvisor_responses = {
            ("POST", "product.nv?method=add"): "product_add_response.xml",
        }
        main_company = self.env.ref("base.main_company")
        product = self.product.with_context(
            allowed_company_ids=[main_company.id, self.company.id]
        )

        product.action_netvisor_export_record(
            use_queue=False, company_id=self.company.id
        )

        self.assertNetvisorXml(self.netvisor_requests[0][2], "product_request.xml")

    def test_export_products_of_two_companies_go_to_own_backends(self):
        other_company = self.env["res.company"].create(
            {"name": "Other Netvisor Test Company", "company_registry": "1234569-8"}
        )
        other_backend = self.backend.copy({"company_id": other_company.id})
        other_product = self.env["product.product"].create(
            {"name": "Other company product", "company_id": other_company.id}
        )
        self.product.company_id = self.company
        self.netvisor_responses = {
            ("POST", "product.nv?method=add"): "product_add_response.xml",
        }

        (other_product | self.product).action_netvisor_export_record(use_queue=False)

        self.assertEqual(other_product.netvisor_bind_ids.backend_id, other_backend)
        self.assertEqual(self.product.netvisor_bind_ids.backend_id, self.backend)

    def test_export_all_products_exports_backend_company_and_shared_products(self):
        other_company = self.env["res.company"].create(
            {"name": "Other Netvisor Test Company", "company_registry": "1234569-8"}
        )
        self.backend.copy({"company_id": other_company.id})
        other_product = self.env["product.product"].create(
            {"name": "Other company product", "company_id": other_company.id}
        )
        self.netvisor_responses = {
            ("POST", "product.nv?method=add"): "product_add_response.xml",
        }

        with trap_jobs() as trap:
            self.backend.action_export_products()
            # The first job queues one export job per product
            trap.perform_enqueued_jobs()
            trap.perform_enqueued_jobs()

        self.assertEqual(self.product.netvisor_bind_ids.backend_id, self.backend)
        self.assertFalse(other_product.netvisor_bind_ids)

    def test_export_bound_product_sends_edit_to_bound_id(self):
        self.env["netvisor.product"].create(
            {
                "backend_id": self.backend.id,
                "odoo_id": self.product.id,
                "external_id": 9,
            }
        )
        self.netvisor_responses = {
            ("POST", "product.nv?method=edit&id=9"): "edit_response.xml",
        }

        self.product.action_netvisor_export_record(
            use_queue=False, company_id=self.company.id
        )

        self.assertEqual(
            self.get_requested_endpoints(), [("POST", "product.nv?method=edit&id=9")]
        )
        self.assertNetvisorXml(self.netvisor_requests[0][2], "product_request.xml")
        self.assertRecordValues(
            self._get_product_bindings(),
            [{"backend_id": self.backend.id, "external_id": 9}],
        )
