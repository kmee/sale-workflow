An installment plan can charge interest in two ways. The payment provider (or
the card issuer) can charge it on top of what the customer owes, and the sales
order is not concerned. Or the company itself can charge it, as the price of
selling in installments: then the interest is revenue of the company and has to
be on the sales order and on the invoice.

This module handles the second case. When the customer pays a sales order and
picks an option whose interest is charged by the company, a surcharge line is
added to the order before the payment is created, and the payment is made for
the new total.

The line uses the surcharge product of the installment plan: its income account
is where the interest is posted, and its taxes apply to the line.
