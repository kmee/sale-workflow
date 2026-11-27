The customer opens the sales order on the portal (or reaches the payment step
of the eCommerce checkout), picks the payment method and the number of
installments, and pays.

- With an option charged by the company, the order gets a line such as
  *Installment Surcharge (12x)* and its total grows by the interest. The
  transaction is created for that total.
- With any other option, the order is left alone.
- Choosing again replaces the line: the interest is always computed on the
  order without the surcharge.

The options charged by the company are only offered when the whole order is
being paid. A down payment or a partial payment keeps the other options.
