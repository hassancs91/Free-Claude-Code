# shop

A tiny shop: a cart, discount codes and a printed receipt.

- `Cart.add(name, price, quantity=1)`: adding a name that is already in the cart adds to its quantity.
- `Cart.remove(name)`: removes the item; an unknown name raises `KeyError`.
- `Cart.subtotal()`: the sum of price times quantity.
- `apply_discount(amount, code)`: `SAVE10` takes 10% off; `BULK20` takes 20% off when the amount is 100 or more, otherwise nothing; any other code raises `ValueError`. The result is rounded to 2 decimals.
- `receipt(cart, code=None)`: one line per item, sorted by name ignoring upper and lower case, as `name x quantity = line total` with 2 decimals, then a last line `TOTAL = amount`, after the discount when a code is given.

Run the tests: `python -m unittest`
