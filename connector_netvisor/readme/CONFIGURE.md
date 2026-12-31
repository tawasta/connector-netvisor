
## Netvisor configuration

### Creating API keys
1. Go to https://login.netvisor.fi/ and login
2. From top-left (your company name) go to `API identifiers` (`Ohjelmistorajapintatunnukset`)
3. Click `Create new API identifier` (`Luo uusi rajapintatunnus`)
4. Please note the `User ID` (`Käyttäjätunniste`) and `Key` (`Avain`) generated. You will need them later. 

If you are working with an Odoo integrator, just provide the credentials to them and go on with your day. They'll know what to do :D

### API resource access rights
1. Click `API resource access rights` (`Rajapintaresurssien käyttöoikeudet`)
2. Allow the necessary permissions

Depending on what you want to do with the integration, you might want to alter the access rights.

**If you are happy with the default permissions, you can skip to [Odoo configuration](#odoo-configuration).**

(*TODO: instructions for using a Finished integration "Futural Odoo"*)

#### Access rights: Customers
For managing customers

```
- customerlist.nv
- getcustomer.nv
- customer.nv
```

#### Access rights: Sale orders and invoices
For creating and reading sale orders and invoices

```
- salesinvoicelist.nv
- getorder.nv
- getsalesinvoice.nv
- salesinvoice.nv
- updatesalesinvoicestatus.nv
- matchcreditnote.nv
```

#### Access rights: Product
For managing products

```
- productlist.nv
- getproduct.nv
- product.nv
```

#### Access rights: Purchase orders and invoices
For creating and reading purchase orders and invoices

```
- purchaseinvoicelist.nv
- getpurchaseinvoice.nv
- purchaseinvoice.nv
```

#### Access rights: Vendors
For managing vendors

```
- getvendor.nv
- vendor.nv
```

#### Access rights: Cost objects
For using dimensioning

```
- dimensionlist.nv
- dimensionitem.nv
```

## Odoo configuration

### Server / instance configuration

The connector requires queue jobs for asynchronous tasks.
Please see https://github.com/OCA/queue/tree/19.0/queue_job for more information,
if job queue isn't familiar for you.

**IMPORTANT!** Never use more than one (1) worker for
root.netvisor.export_invoice channel. As Netvisor doesn't check for overlapping invoice numbers, sending multiple invoices at the same tame may cause Netvisor to assign the same invoice number to multiple invoices. You can set multiple workers for
other channels e.g.:

```ini
[queue_job]
channels = root:4,root.netvisor:4,root.netvisor.export_invoice:1
```

### Integration configuration

Please check that your company has business code (y-tunnus) set. If not, you will get an error when testing the connection.

1. Install the module `Netvisor connector` from Apps
2. Create a Netvisor Backend for each of your companies from *Connectors \> Netvisor \> Netvisor Backend*
    ![](../static/description/odoo_netvisor_backend.png)
3. Fill the required fields
    **Partner ID:** your Netvisor partner ID
    **Partner Key:** your Netvisor partner Key
    **Customer ID** the User ID from [Creating API keys](#creating-api-keys) section
    **Customer Key** the Key from [Creating API keys](#creating-api-keys) section
4. Click `Test authentication`

![](../static/description/odoo_netvisor_backend_test.png)

If something is wrong, you should get an error message telling what. 
If you get a success message, you are good to go!

### Integration behaviour configuration

As you might have noticed in the previous step, the **Netvisor Backend** you created has a lots of settings below the credentials.

They are categorized by the function: *Sale invoices*, *Purchase invoices*, *Payments*, *Customers*, *Suppliers*, *Products*, *Dimensions*. Feel free to check them out and read field-spesific help texts to tweak how the integration should work for you.

![](../static/description/odoo_netvisor_backend_settings.png)

### Schedulers configuration

In the top of the **Netvisor Backend** you can see **Schedulers**-button.
By clicking that you can see what scheduled actions the integration does, when, and how often. You can configure them to your liking (or disable some, if you wish).

![](../static/description/odoo_netvisor_backend_schedulers.png)