---
name: shipping-calculator
description: Calculate the shipping cost and delivery time of an order. Use when a customer asks how much shipping costs or when an order will arrive.
---
# Shipping calculator

1. You need the order total. If the customer didn't give it, ask for it.
2. Call the calculate_shipping tool. Set express to true only if the customer asks for express.
3. Repeat the tool's answer in one or two sentences.
4. If the order is just under $40, mention that orders over $40 ship free.

The full rate table is in rates.md, if a customer asks about countries or islands.
