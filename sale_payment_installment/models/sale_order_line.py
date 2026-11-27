# Copyright 2026 KMEE
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    is_installment_surcharge = fields.Boolean(
        help="The line is the interest charged by the company for the "
        "installments chosen at payment.",
    )

    def _is_not_sellable_line(self):
        return self.is_installment_surcharge or super()._is_not_sellable_line()
