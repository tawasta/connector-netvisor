##############################################################################
#
#    Author: Futural Oy
#    Copyright 2021 Futural Oy (https://futural.fi)
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program. If not, see http://www.gnu.org/licenses/agpl.html
#
##############################################################################

{
    "name": "Netvisor connector",
    "summary": "Integration between Odoo and Netvisor",
    "version": "19.0.1.0.0",
    "category": "Invoicing & Payments",
    "website": "https://github.com/tawasta/connector-netvisor",
    "author": "Futural",
    "license": "AGPL-3",
    "application": True,
    "installable": True,
    "external_dependencies": {
        "python": ["cachetools", "httpx", "xmltodict"],
        "bin": [],
    },
    "depends": [
        "account",
        "account_edi",
        "account_invoice_description",
        "account_invoice_margin",
        "account_invoice_overdue_interest",
        "account_invoice_transmit_method",
        "analytic",
        "connector",
        "product",
        "queue_job",
        "sale",
        "res_partner_name_extension",
        "l10n_fi_edicode",
    ],
    "post_init_hook": "init_netvisor_data",
    "data": [
        "data/ir_cron.xml",
        "data/job_channel.xml",
        "data/job_function.xml",
        "data/template_customer.xml",
        "data/template_match_credit_note.xml",
        "data/template_match_payment.xml",
        "data/template_payment.xml",
        "data/template_product.xml",
        "data/template_purchase_invoice.xml",
        "data/template_purchase_invoice_posting_data.xml",
        "data/template_sales_invoice.xml",
        "data/template_sales_payment.xml",
        "security/model_access.xml",
        "views/account_move.xml",
        "views/account_move_search.xml",
        "views/account_move_tree.xml",
        "views/account_tax.xml",
        "views/netvisor_backend_menu.xml",
        "views/netvisor_backend_form.xml",
        "views/netvisor_backend_tree.xml",
        "views/netvisor_invoice.xml",
        "views/partner.xml",
        "views/payment.xml",
        "views/product.xml",
    ],
}
