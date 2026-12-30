## Odoo

**IMPORTANT!** Never use more than one (1) worker for
root.netvisor.export_invoice channel. This may cause Netvisor to assign the
same invoice number to multiple invoices. You can set multiple workers for
other channels e.g.:

```ini
[queue_job]
channels = root:4,root.netvisor:4,root.netvisor.export_invoice:1
```

After installing the module, create a Netvisor Backend-record for each
company.

If you want to use dimensions, go to Settings and enable "Netvisor
dimensions".

## Netvisor

In Netvisor, go to Settings -> API -> API identifiers. Create new API
identifier for Odoo and give it the following rights in API resource access
rights:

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
