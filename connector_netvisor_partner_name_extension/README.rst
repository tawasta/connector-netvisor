.. image:: https://img.shields.io/badge/licence-AGPL--3-blue.svg
   :target: http://www.gnu.org/licenses/agpl-3.0-standalone.html
   :alt: License: AGPL-3

==========================================
Netvisor connector: Partner name extension
==========================================

* Exchanges the partner name extension (from ``res_partner_name_extension``)
  with Netvisor:

  * customer export: as the name extension (``nameextension``)
  * sales invoice export: as the customer name extension
    (``invoicingCustomerNameExtension``)
  * customer and vendor import: from the name extension (``NameExtension``)

Configuration
=============
* Installed automatically when both ``connector_netvisor`` and
  ``res_partner_name_extension`` are installed in a new database. In an
  existing database, install it explicitly.

Usage
=====
* Fill in the name extension on the partner.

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
