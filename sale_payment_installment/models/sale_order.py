# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    installment_surcharge_amount = fields.Monetary(
        compute="_compute_installment_surcharge_amount",
        help="Interest charged by the company for the installments chosen at "
        "payment, taxes included.",
    )

    @api.depends("order_line.is_installment_surcharge", "order_line.price_total")
    def _compute_installment_surcharge_amount(self):
        for order in self:
            order.installment_surcharge_amount = sum(
                order._get_installment_surcharge_lines().mapped("price_total")
            )

    def _get_installment_surcharge_lines(self):
        self.ensure_one()
        return self.order_line.filtered("is_installment_surcharge")

    def _get_installment_base_amount(self):
        """Return the total the installment options are computed on.

        It is the total of the order without the surcharge of a previous choice,
        so that choosing again never charges interest on interest.
        """
        self.ensure_one()
        return self.amount_total - self.installment_surcharge_amount

    def _can_take_installment_surcharge(self, amount=None):
        """Whether the order can still get, change or lose its surcharge line.

        :param float amount: The amount being paid, if known. The surcharge is
            computed on the whole order: a partial payment cannot take it.
        """
        self.ensure_one()
        if self.state not in ("draft", "sent") or self.locked:
            return False
        if not self.currency_id.is_zero(self.amount_paid):
            return False
        return amount is None or not self.currency_id.compare_amounts(
            amount, self.amount_total
        )

    def _set_installment_surcharge(self, plan_line, amount):
        """Make the surcharge line of the order match the chosen installments.

        :param payment.installment.plan.line plan_line: The option chosen, empty
            when the payment has no surcharge.
        :param float amount: The surcharge, zero to remove the line.
        :return: The surcharge line, if any.
        :rtype: sale.order.line
        """
        self.ensure_one()
        lines = self._get_installment_surcharge_lines()
        if self.currency_id.is_zero(amount or 0.0):
            lines.unlink()
            return self.env["sale.order.line"]
        values = self._prepare_installment_surcharge_line_vals(plan_line, amount)
        if len(lines) == 1:
            lines.write(values)
            return lines
        lines.unlink()
        return self.env["sale.order.line"].create(values)

    def _prepare_installment_surcharge_line_vals(self, plan_line, amount):
        self.ensure_one()
        product = plan_line.plan_id.surcharge_product_id
        if not product:
            raise UserError(
                _(
                    "Set a surcharge product on the installment plan %(plan)s.",
                    plan=plan_line.plan_id.display_name,
                )
            )
        product = product.with_context(lang=self.partner_id.lang)
        taxes = product.taxes_id._filter_taxes_by_company(self.company_id)
        if self.fiscal_position_id:
            taxes = self.fiscal_position_id.map_tax(taxes)
        values = {
            "order_id": self.id,
            "product_id": product.id,
            "name": _(
                "%(product)s (%(count)sx)",
                product=product.display_name,
                count=plan_line.installments,
            ),
            "product_uom_qty": 1,
            "product_uom": product.uom_id.id,
            "price_unit": amount,
            "discount": 0.0,
            "tax_id": [fields.Command.set(taxes.ids)],
            "is_installment_surcharge": True,
        }
        other_lines = self.order_line.filtered(
            lambda line: not line.is_installment_surcharge
        )
        if other_lines:
            values["sequence"] = max(other_lines.mapped("sequence")) + 1
        return values
