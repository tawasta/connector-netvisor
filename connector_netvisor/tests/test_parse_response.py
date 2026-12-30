from odoo.addons.queue_job.exception import RetryableJobError

from .common import NetvisorCommon


class TestParseResponse(NetvisorCommon):
    def test_empty_list_returns_empty_list(self):
        self.netvisor_responses = {
            ("GET", "customerlist.nv"): "customerlist_empty_response.xml",
        }

        customers = self.backend._api_request_get("customerlist.nv")

        self.assertEqual(customers, [])

    def test_server_error_without_xml_raises_retryable_error(self):
        # Netvisor may have handled the request: the job retries, and an
        # invoice stays marked as sent
        self.netvisor_responses = {
            ("GET", "customerlist.nv"): (503, None),
        }

        with self.assertRaisesRegex(RetryableJobError, r"\(503\)"):
            self.backend._api_request_get("customerlist.nv")

    def test_success_without_xml_raises_retryable_error(self):
        # The request may have been handled, but the answer can't be read
        self.netvisor_responses = {
            ("GET", "customerlist.nv"): (200, None),
        }

        with self.assertRaises(RetryableJobError):
            self.backend._api_request_get("customerlist.nv")
