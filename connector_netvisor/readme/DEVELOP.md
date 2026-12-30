## Tests

The tests replace the Netvisor API with a fake one: no request leaves Odoo.

The expected XML and the API responses in `tests/fixtures` come from real
exports of the same dummy records to the Netvisor test environment, not from
the current templates. Elements filled by the optional `connector_netvisor_*`
modules are not compared.
