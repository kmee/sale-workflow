# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "Sale Payment Installments",
    "summary": "Add the installment interest charged by the company to the order",
    "version": "18.0.1.0.0",
    "category": "Sales/Sales",
    "author": "KMEE, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/account-payment",
    "license": "AGPL-3",
    "maintainers": ["mileo"],
    "depends": ["sale", "payment_installment"],
    "data": [
        "data/product_data.xml",
        "views/payment_installment_plan_views.xml",
    ],
    "installable": True,
}
