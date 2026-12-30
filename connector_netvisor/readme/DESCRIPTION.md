Integration between Odoo and Netvisor.

The invoice description (`account_invoice_description`) is sent to Netvisor
only when `connector_netvisor_invoice_description` is installed.

The overdue interest (`account_invoice_overdue_interest`) is sent to Netvisor
only when `connector_netvisor_invoice_overdue_interest` is installed.

The partner name extension (`res_partner_name_extension`) is exported to and
imported from Netvisor only when `connector_netvisor_partner_name_extension`
is installed.
