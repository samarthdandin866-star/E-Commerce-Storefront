# Campus Cart — E-Commerce Storefront

## Problem and objective
Provide a small online catalogue where customers can browse products, manage a cart and place a simulated order without needing a real payment service.

## Features
- Nine seeded fictional sample products, categories, keyword search and visible inventory.
- Shopping cart isolated by a randomly generated browser-session cookie.
- Increase/decrease quantities and remove products.
- Stock validation and totals calculated on the server.
- Checkout with fictional name/email/address and an order confirmation.
- Transactional inventory reduction and immutable order-item price snapshots.
- View previous demo orders associated with the session.

## Setup
Python 3.10+; no packages to install. Run `python server.py` or double-click `run.bat`. Open **http://127.0.0.1:8002**.

## Architecture
Browser → Python HTTP server → SQLite. Data is validated server-side. Money is represented as integer paise to avoid floating-point rounding errors in totals. On checkout, BEGIN IMMEDIATE acquires a write lock, checks current stock, creates an order and price snapshots, reduces inventory and clears the cart in one transaction.

Tables: products, carts (session + product_id composite PK), orders, order_items, settings.

## Demonstration
1. Open Shop and search for stationery.
2. Add two Notebook sets and one Gel pen pack to the cart.
3. Open Cart and show the calculated ₹627.00 total (prices are sample values).
4. Update quantities or remove an item; show recalculation.
5. Place a demo order using a fictional name, email and address.
6. Open Orders and show the itemized order, then return to Shop and verify lower stock.

## Tests
Run `python -m unittest test_app -v`. Seven integration tests cover search, cart updates, checkout, stock, validation and session isolation.

## Limitations
No real payments, delivery, tax calculation, registered customer accounts or admin inventory page. It is a simulated educational store, not a live shop. Use fictional data only.
