- The order total changes on the server when the payer confirms, after the
  payment form was rendered. Providers whose inline form is initialised with
  the amount on the client side (card widgets hosted by the provider) need
  their own glue to refresh it.
- The flow through the eCommerce checkout shares the code path tested with the
  order portal but has no test of its own, as `website_sale` is not a
  dependency.
- The selector label shows the interest of the plan. Taxes set on the surcharge
  product are added on top of it.
- The salesperson cannot yet choose the installments on the quotation in the
  backend.
- Fiscal localizations may need to fold the line into a field of the fiscal
  document instead of keeping it as a product line.
