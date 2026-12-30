19.0.1.1.0 (2026-12-30)

- Move optional fields/functionalities to bridge modules:
  `connector_netvisor_invoice_description`,
  `connector_netvisor_invoice_overdue_interest` and
  `connector_netvisor_partner_name_extension`
- Export customers and products with the values of the backend's company
- Export all products: only the backend company's own and shared products
- Use each record's own company when exporting or importing several records
- Read access to Netvisor dimensions for internal users
- Smarter API response handling
- API errors are detected from the HTTP status code. A Netvisor server error
  or an unreadable answer is retried as a job, and an invoice stays marked as
  sent; an empty list is returned as an empty list
- Tests for customer and product export, and for parsing API responses

19.0.1.0.1 (2026-12-22)

- Force export of invoice status
- Match existing invoice payments

19.0.1.0.0 (2026-12-15)

Migration to 19.0
