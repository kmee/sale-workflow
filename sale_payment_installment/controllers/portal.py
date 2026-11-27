# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import _
from odoo.exceptions import ValidationError
from odoo.http import request

from odoo.addons.payment_installment.controllers import (
    portal as installment_portal,
)


class PaymentPortal(installment_portal.PaymentPortal):
    def _create_transaction(
        self, *args, installments=None, custom_create_values=None, **kwargs
    ):
        """Add the surcharge of the chosen installments to the order being paid.

        The portal of the sales order and the eCommerce checkout both end up
        here with the order in the create values. When the order is paid in
        full, its surcharge line is set according to the chosen option and the
        transaction is created for the resulting total.
        """
        order_sudo = self._get_installment_sale_order(custom_create_values)
        if not order_sudo or not order_sudo._can_take_installment_surcharge(
            kwargs.get("amount")
        ):
            return super()._create_transaction(
                *args,
                installments=installments,
                custom_create_values=custom_create_values,
                **kwargs,
            )

        installments = int(installments or 1)
        installment_values = {}
        plan_line = request.env["payment.installment.plan.line"]
        surcharge = 0.0
        if installments > 1:
            if kwargs.get("is_validation") or kwargs.get("flow") == "token":
                raise ValidationError(
                    _("A saved payment method is charged in a single installment.")
                )
            installment_values = request.env[
                "payment.transaction"
            ]._get_checked_installment_values(
                request.env["payment.provider"].sudo().browse(kwargs.get("provider_id")),
                request.env["payment.method"]
                .sudo()
                .browse(kwargs.get("payment_method_id")),
                order_sudo._get_installment_base_amount(),
                order_sudo.currency_id,
                installments,
                allow_surcharge=True,
            )
            if installment_values["installment_interest_charged_by"] == "merchant":
                plan_line = plan_line.sudo().browse(
                    installment_values["installment_plan_line_id"]
                )
                surcharge = installment_values["installment_interest_amount"]

        order_sudo._set_installment_surcharge(plan_line, surcharge)
        kwargs["amount"] = order_sudo.amount_total
        if surcharge:
            # With taxes on the surcharge product, the order total is what counts.
            installment_values["amount_charged"] = order_sudo.amount_total
        return super()._create_transaction(
            *args,
            installments=None,  # Already checked, on the order without surcharge.
            custom_create_values={
                **(custom_create_values or {}),
                **installment_values,
            },
            **kwargs,
        )

    @staticmethod
    def _get_installment_sale_order(custom_create_values):
        """Return the single sales order the transaction is created for, if any."""
        commands = (custom_create_values or {}).get("sale_order_ids") or []
        order_ids = [
            order_id
            for command in commands
            if command[0] == 6
            for order_id in command[2]
        ]
        if len(order_ids) != 1:
            return request.env["sale.order"]
        return request.env["sale.order"].sudo().browse(order_ids).exists()
