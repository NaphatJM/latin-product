# Cart and simulated checkout

FR-012 demonstrates one checkout across products from several stores. It uses demo fixtures and has no real charge or supplier order.

## Main workflow

A signed-in user adds eligible items to one cart from the planner or shared product list. Review quantities and a combined total from fixture prices. Confirm payment to immediately receive one simulated payment confirmation with the line items and total.

Label the cart and confirmation as demo. The checkout collects no payment credentials or shipping address and calls no payment, supplier or shipping service. A repeat submission for the same checkout attempt returns the same confirmation. A failed attempt leaves the cart available for retry.

## Purchase boundary

For an independent purchase, users follow a product link or contact the seller. That purchase is outside the platform's order and tracking flow. The intended future service would order and track items purchased through the platform. Real checkout, pricing policy, fulfillment, shipping, returns and refunds need a separate decision (OQ-009).

## Acceptance

Verify a cart with products from multiple shops, one immediate demo confirmation, replay behavior, failure recovery and guest sign-in enforcement. Verify direct seller actions create no platform order. See T-14 in [TEST-PLAN.md](../plans/TEST-PLAN.md).
