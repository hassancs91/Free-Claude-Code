from shop.pricing import apply_discount


def receipt(cart, code=None):
    lines = []
    for name in sorted(cart.items):
        item = cart.items[name]
        line_total = item["price"] * item["quantity"]
        lines.append(f"{name} x {item['quantity']} = {line_total:.2f}")
    total = cart.subtotal()
    if code:
        total = apply_discount(cart.subtotal(), code)
        total = apply_discount(total, code)
    lines.append(f"TOTAL = {total:.2f}")
    return "\n".join(lines)
