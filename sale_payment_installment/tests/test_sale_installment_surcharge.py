# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import JsonRpcException, tagged
from odoo.tools import mute_logger

from odoo.addons.account_payment.tests.common import AccountPaymentCommon
from odoo.addons.payment.tests.http_common import PaymentHttpCommon
from odoo.addons.sale.tests.common import SaleCommon


@tagged("post_install", "-at_install")
class TestSaleInstallmentSurcharge(AccountPaymentCommon, SaleCommon, PaymentHttpCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.currency = cls.sale_order.currency_id
        cls.partner = cls.sale_order.partner_invoice_id
        cls.sale_order.order_line[1:].unlink()
        cls.sale_order.order_line.write(
            {"product_uom_qty": 1, "price_unit": 1200.0, "tax_id": [Command.clear()]}
        )
        cls.surcharge_product = cls.env.ref(
            "sale_payment_installment.product_installment_surcharge"
        )
        cls.plan = cls.env["payment.installment.plan"].create(
            {
                "name": "Up to 12x",
                "provider_ids": [Command.set(cls.provider.ids)],
                "payment_method_ids": [Command.set(cls.payment_method.ids)],
                "currency_id": cls.currency.id,
                "line_ids": [
                    Command.create({"installments": 3}),
                    Command.create(
                        {
                            "installments": 6,
                            "interest_rate": 5.0,
                            "interest_bearer": "company",
                        }
                    ),
                    Command.create({"installments": 10, "interest_rate": 8.0}),
                    Command.create(
                        {
                            "installments": 12,
                            "interest_rate": 10.0,
                            "interest_charged_by": "merchant",
                        }
                    ),
                ],
            }
        )

    def _pay(self, amount=None, **extra):
        order = self.sale_order
        route_values = {
            "provider_id": self.provider.id,
            "payment_method_id": self.payment_method_id,
            "token_id": None,
            "amount": order.amount_total if amount is None else amount,
            "flow": "direct",
            "tokenization_requested": False,
            "landing_route": order.get_portal_url(),
            "access_token": order._portal_ensure_token(),
            **extra,
        }
        with mute_logger("odoo.addons.payment.models.payment_transaction"):
            processing_values = self._get_processing_values(
                tx_route=f"/my/orders/{order.id}/transaction", **route_values
            )
        order.invalidate_recordset()
        return self._get_tx(processing_values["reference"])

    def test_default_surcharge_product(self):
        self.assertEqual(self.plan.surcharge_product_id, self.surcharge_product)

    def test_surcharge_options_are_offered_for_the_whole_order(self):
        options = self.provider._get_payment_form_installment_options(
            1200.0, self.currency, self.payment_method, sale_order_id=self.sale_order.id
        )
        self.assertEqual([o["installments"] for o in options], [1, 3, 6, 10, 12])

    def test_surcharge_options_are_not_offered_for_a_partial_payment(self):
        options = self.provider._get_payment_form_installment_options(
            600.0, self.currency, self.payment_method, sale_order_id=self.sale_order.id
        )
        self.assertEqual([o["installments"] for o in options], [1, 3, 6, 10])

    def test_surcharge_options_are_not_offered_without_an_order(self):
        options = self.provider._get_payment_form_installment_options(
            1200.0, self.currency, self.payment_method
        )
        self.assertEqual([o["installments"] for o in options], [1, 3, 6, 10])

    def test_selector_on_the_order_portal_offers_the_surcharge_option(self):
        order = self.sale_order
        order.write({"require_signature": False, "require_payment": True})
        response = self.url_open(order.get_portal_url())
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="o_payment_installments"', response.text)
        self.assertIn('value="12"', response.text)

    def test_paying_with_a_surcharge_adds_the_line_to_the_order(self):
        tx = self._pay(installments=12)
        order = self.sale_order
        line = order._get_installment_surcharge_lines()
        self.assertEqual(len(line), 1)
        self.assertEqual(line.product_id, self.surcharge_product)
        self.assertEqual(line.price_unit, 120.0)
        self.assertIn("12x", line.name)
        self.assertEqual(order.amount_total, 1320.0)
        self.assertEqual(order.installment_surcharge_amount, 120.0)
        self.assertEqual(tx.amount, 1320.0)
        self.assertEqual(tx.installments, 12)
        self.assertEqual(tx.installment_amount, 110.0)
        self.assertEqual(tx.installment_interest_amount, 120.0)
        self.assertEqual(tx.installment_interest_bearer, "customer")
        self.assertEqual(tx.installment_interest_charged_by, "merchant")
        self.assertEqual(tx.amount_charged, 1320.0)

    def test_interest_charged_by_the_provider_leaves_the_order_alone(self):
        tx = self._pay(installments=10)
        order = self.sale_order
        self.assertFalse(order._get_installment_surcharge_lines())
        self.assertEqual(order.amount_total, 1200.0)
        self.assertEqual(tx.amount, 1200.0)
        self.assertEqual(tx.installment_interest_amount, 96.0)
        self.assertEqual(tx.installment_interest_charged_by, "provider")
        self.assertEqual(tx.amount_charged, 1296.0)

    def test_interest_borne_by_the_company_leaves_the_order_alone(self):
        tx = self._pay(installments=6)
        self.assertFalse(self.sale_order._get_installment_surcharge_lines())
        self.assertEqual(tx.amount, 1200.0)
        self.assertEqual(tx.installment_interest_bearer, "company")
        self.assertEqual(tx.amount_charged, 1200.0)

    def test_choosing_again_replaces_the_surcharge(self):
        self._pay(installments=12)
        self.assertEqual(self.sale_order.amount_total, 1320.0)
        # The payer comes back and pays in a single installment instead.
        tx = self._pay()
        self.assertFalse(self.sale_order._get_installment_surcharge_lines())
        self.assertEqual(self.sale_order.amount_total, 1200.0)
        self.assertEqual(tx.amount, 1200.0)
        self.assertEqual(tx.installments, 1)

    def test_choosing_the_surcharge_twice_does_not_compound(self):
        self._pay(installments=12)
        tx = self._pay(installments=12)
        self.assertEqual(len(self.sale_order._get_installment_surcharge_lines()), 1)
        self.assertEqual(self.sale_order.amount_total, 1320.0)
        self.assertEqual(tx.amount, 1320.0)

    @mute_logger("odoo.http")
    def test_partial_payment_cannot_take_the_surcharge(self):
        with self.assertRaises(JsonRpcException):
            self._pay(amount=600.0, installments=12)
        self.assertFalse(self.sale_order._get_installment_surcharge_lines())

    def test_partial_payment_keeps_the_other_options(self):
        tx = self._pay(amount=600.0, installments=3)
        self.assertEqual(tx.amount, 600.0)
        self.assertEqual(tx.installment_amount, 200.0)

    def test_taxes_of_the_surcharge_product_apply_to_the_line(self):
        tax = self.env["account.tax"].create(
            {"name": "Tax 10%", "amount": 10.0, "amount_type": "percent"}
        )
        self.surcharge_product.taxes_id = [Command.set(tax.ids)]
        tx = self._pay(installments=12)
        order = self.sale_order
        self.assertEqual(order._get_installment_surcharge_lines().price_total, 132.0)
        self.assertEqual(order.amount_total, 1332.0)
        self.assertEqual(tx.amount, 1332.0)
        self.assertEqual(tx.amount_charged, 1332.0)

    def test_paid_order_is_confirmed_and_invoices_the_surcharge(self):
        tx = self._pay(installments=12)
        order = self.sale_order
        tx._set_done()
        tx._post_process()
        self.assertEqual(order.state, "sale")
        self.assertFalse(order._can_take_installment_surcharge())
        invoice = order._create_invoices()
        surcharge_line = invoice.invoice_line_ids.filtered(
            lambda line: line.product_id == self.surcharge_product
        )
        self.assertEqual(surcharge_line.price_total, 120.0)
        self.assertEqual(
            surcharge_line.account_id,
            self.surcharge_product.product_tmpl_id.get_product_accounts()["income"],
        )
        self.assertEqual(invoice.amount_total, 1320.0)
