# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import models


class PaymentProvider(models.Model):
    _inherit = "payment.provider"

    def _get_payment_form_installment_options(
        self, amount, currency, payment_method, **kwargs
    ):
        """Offer the options with a surcharge when a sales order is paid in full.

        The options are computed on the order without the surcharge of a
        previous choice.
        """
        order = (
            self.env["sale.order"].sudo().browse(kwargs.get("sale_order_id")).exists()
        )
        if not order or not order._can_take_installment_surcharge(amount):
            return super()._get_payment_form_installment_options(
                amount, currency, payment_method, **kwargs
            )
        return self._get_installment_options(
            order._get_installment_base_amount(),
            currency,
            payment_method,
            allow_surcharge=True,
        )
