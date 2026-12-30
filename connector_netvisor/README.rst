.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

==================
Netvisor connector
==================

Integration between Odoo and Netvisor

Odoo Configuration
==================

**IMPORTANT!**
Never user more than one (1) worker for root.netvisor.export_invoice channel.
This may cause Netvisor to assign the same invoice number to multiple invoices.
You can set multiple workers for other channels e.g.:

.. code-block:: ini

    [queue_job]
    channels = root:4,root.netvisor:4,root.netvisor.export_invoice:1


After installing the module, create a Netvisor Backend-record for each company.

If you want to use dimensions, go to Settings and enable "Netvisor dimensions".

Netvisor Configuration
======================
In Netvisor, go to Settings -> API -> API identifiers
Create new API identifier for Odoo and give it the following rights in API resource access rights:

- customerlist.nv
- getcustomer.nv
- customer.nv
- salesinvoicelist.nv
- getorder.nv
- getsalesinvoice.nv
- salesinvoice.nv
- updatesalesinvoicestatus.nv
- matchcreditnote.nv
- productlist.nv
- getproduct.nv
- product.nv
- purchaseinvoicelist.nv
- getpurchaseinvoice.nv
- purchaseinvoice.nv
- getvendor.nv
- vendor.nv
- dimensionlist.nv
- dimensionitem.nv


Features
========
- Importing/exporting products
- Importing/exporting customers
- Exporting (sending) sale invoices to Netvisor
- Exporting (sending) sale credit notes to Netvisor
- Using accounting suggestions in sale invoices
- Fetching payment status for sale invoices
- Importing dimensions
- Using dimensions in sale invoices
- Importing purchase invoices from Netvisor
- Exporting purchase invoice status to Netvisor

The invoice description (``account_invoice_description``) is sent to Netvisor
only when ``connector_netvisor_invoice_description`` is installed.

The overdue interest (``account_invoice_overdue_interest``) is sent to Netvisor
only when ``connector_netvisor_invoice_overdue_interest`` is installed.

The partner name extension (``res_partner_name_extension``) is exported to and
imported from Netvisor only when ``connector_netvisor_partner_name_extension``
is installed.

Tests
=====
The tests replace the Netvisor API with a fake one: no request leaves Odoo.

The expected XML and the API responses in ``tests/fixtures`` come from real
exports of the same dummy records to the Netvisor test environment, not from
the current templates. Elements filled by the optional
``connector_netvisor_*`` modules are not compared.

Bug Tracker
===========

Bugs are tracked on `GitLab Issues <https://gitlab.com/tawasta/odoo/connector-netvisor/issues>`_.
In case of trouble, please check there if your issue has already been reported.

Do not contact contributors directly about support or help with technical issues.

Credits
=======

Contributors
------------

* Jarmo Kortetjärvi <jarmo.kortetjarvi@futural.fi>

Maintainer
----------

.. image:: https://futural.fi/templates/tawastrap/images/logo.png
   :alt: Futural Oy
   :target: https://futural.fi/

This module is maintained by Futural Oy
