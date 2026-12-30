from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    """
    Jobs can't commit by default anymore, but the invoice export needs to.
    The job function is noupdate data, so existing databases don't get the new value
    """
    env = api.Environment(cr, SUPERUSER_ID, {})
    job_function = env.ref(
        "connector_netvisor.job_function_netvisor_export_invoice",
        raise_if_not_found=False,
    )
    if job_function:
        job_function.allow_commit = True
