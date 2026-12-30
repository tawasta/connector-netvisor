from unittest.mock import patch

import httpx
from lxml import etree

from odoo.tools.misc import file_open

from odoo.addons.component.tests.common import TransactionComponentCase

# Not a real host: a request that escapes the fake API cannot reach Netvisor
NETVISOR_HOST = "https://netvisor.invalid"

FIXTURE_PATH = "connector_netvisor/tests/fixtures/"

# Elements filled only by the optional connector_netvisor_* modules. They may
# be installed in the test database, so the tests of this module skip them.
OPTIONAL_MODULE_XPATHS = (
    # connector_netvisor_invoice_description
    "//salesInvoicePrivateComment",
    "//purchaseInvoice/comment",
    "//purchaseInvoicePostingData/comment",
    # connector_netvisor_invoice_overdue_interest
    "//paymentinterest",
    "//overrideRateOfOverdue",
    "//overdueFinePercent",
    # connector_netvisor_partner_name_extension
    "//nameextension",
    "//invoicingCustomerNameExtension",
)


def _element_to_tuple(element):
    return (
        element.tag,
        dict(element.attrib),
        (element.text or "").strip(),
        [_element_to_tuple(child) for child in element],
    )


def normalize_netvisor_xml(xml_string):
    """Return the XML as nested tuples, without whitespace and optional elements"""
    parser = etree.XMLParser(remove_blank_text=True, remove_comments=True)
    root = etree.fromstring(xml_string.strip().encode(), parser)
    for xpath in OPTIONAL_MODULE_XPATHS:
        for element in root.xpath(xpath):
            element.getparent().remove(element)
    return _element_to_tuple(root)


class NetvisorCommon(TransactionComponentCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env["res.company"].create(
            {
                "name": "Netvisor Test Company",
                "company_registry": "7654321-2",
                "country_id": cls.env.ref("base.fi").id,
            }
        )
        # The test company is the current company, as for a user of the
        # backend's company. Company-dependent values are created for it.
        cls.env = cls.env(
            context=dict(cls.env.context, allowed_company_ids=[cls.company.id])
        )
        cls.company = cls.company.with_env(cls.env)
        cls.backend = cls.env["netvisor.backend"].create(
            {
                "company_id": cls.company.id,
                "environment": "test",
                "host": NETVISOR_HOST,
                "partner": "TEST_PARTNER",
                "partner_key": "TEST_PARTNER_KEY",
                "customer": "TEST_CUSTOMER",
                "customer_key": "TEST_CUSTOMER_KEY",
            }
        )

    def setUp(self):
        super().setUp()
        # (method, endpoint): response fixture, or (status code, fixture or
        # None for an empty body), set by each test
        self.netvisor_responses = {}
        # (method, endpoint, content) of every request made
        self.netvisor_requests = []
        self.startPatcher(patch.object(httpx, "get", side_effect=self._fake_get))
        self.startPatcher(patch.object(httpx, "post", side_effect=self._fake_post))

    @staticmethod
    def read_fixture(name):
        with file_open(FIXTURE_PATH + name, "rb") as fixture:
            return fixture.read().decode("utf-8")

    def _fake_request(self, method, url, content=None):
        endpoint = url.removeprefix(f"{NETVISOR_HOST}/")
        self.netvisor_requests.append((method, endpoint, content))
        response = self.netvisor_responses.get((method, endpoint))
        if not response:
            raise AssertionError(f"Unexpected Netvisor request: {method} {endpoint}")
        if isinstance(response, tuple):
            status_code, fixture = response
        else:
            status_code, fixture = 200, response
        text = self.read_fixture(fixture) if fixture else ""
        return httpx.Response(status_code, text=text)

    def _fake_get(self, url, **kwargs):
        return self._fake_request("GET", url)

    def _fake_post(self, url, content=None, **kwargs):
        return self._fake_request("POST", url, content)

    def get_requested_endpoints(self):
        return [(method, endpoint) for method, endpoint, _ in self.netvisor_requests]

    def assertNetvisorXml(self, sent_xml, expected_fixture):
        self.assertEqual(
            normalize_netvisor_xml(sent_xml),
            normalize_netvisor_xml(self.read_fixture(expected_fixture)),
        )
