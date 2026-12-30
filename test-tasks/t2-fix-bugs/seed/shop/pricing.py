def apply_discount(amount, code):
    if code == "SAVE10":
        return round(amount * 0.9, 2)
    if code == "BULK20":
        if amount > 100:
            return round(amount * 0.8, 2)
        return round(amount, 2)
    raise ValueError(f"unknown code: {code}")
