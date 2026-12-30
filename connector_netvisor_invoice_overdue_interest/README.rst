.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

====================================
Netvisor connector: Overdue interest
====================================

* Sends the overdue interest (from ``account_invoice_overdue_interest``) to
  Netvisor:

  * customers: as the payment interest (``paymentinterest``)
  * sales invoices: as the overdue rate (``overrideRateOfOverdue``)
  * purchase invoices: as the overdue fine (``overdueFinePercent``)

Configuration
=============
* Installed automatically when both ``connector_netvisor`` and
  ``account_invoice_overdue_interest`` are installed.

Usage
=====
* Set the overdue interest on the company, the customer or the invoice before
  sending it to Netvisor.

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
