# E-Commerce Storefront — Campus Cart

**Introduction:** This is a simulated online store where users can search a product catalogue, add items to a cart, update quantities, and place an order. SQLite stores the products, carts, orders and order items. The checkout calculates totals on the backend and reduces stock.

**Problem:** Online stores need accurate stock and consistent order totals while customers update carts.

**Architecture:** Browser catalogue and cart → Python HTTP routes → SQLite database.

**Main algorithm:** Each item subtotal = unit price × quantity; order total = sum of subtotals. Checkout validates stock, creates the order, records item prices, reduces stock and clears the cart inside a transaction. Session cookies isolate one browser's cart from another.

**Demo:** Search products, add two notebook sets and one pen pack, show the total of ₹627.00 for these sample prices, place a fictional demo order and show stock decreases.

**Viva questions**
- How do you calculate the total? Sum price × quantity for every cart item on the server.
- Why store money in integer paise? It avoids fractional rounding issues.
- How is a cart separated between users? A random session cookie identifies the cart.
- How is stock validated? The database is checked before adding items and again before checkout.
- Why save order item prices separately? Historical orders must keep the price at the time of purchase.
- Does it collect real payment? No. The order flow is simulated; there is no payment gateway.
