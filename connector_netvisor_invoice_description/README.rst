.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

=======================================
Netvisor connector: Invoice description
=======================================

* Sends the invoice description (from ``account_invoice_description``) to
  Netvisor:

  * sales invoices: as the private comment (``salesInvoicePrivateComment``)
  * purchase invoices: as the invoice comment (``comment``)
  * purchase invoice posting data: as the comment (``comment``)

Configuration
=============
* Installed automatically when both ``connector_netvisor`` and
  ``account_invoice_description`` are installed.

Usage
=====
* Fill in the description on the invoice before sending it to Netvisor.

Known issues / Roadmap
======================
\-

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
