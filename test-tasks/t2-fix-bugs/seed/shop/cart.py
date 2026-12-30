class Cart:
    def __init__(self):
        self.items = {}

    def add(self, name, price, quantity=1):
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self.items[name] = {"price": price, "quantity": quantity}

    def remove(self, name):
        del self.items[name]

    def subtotal(self):
        return sum(item["price"] * item["quantity"] for item in self.items.values())
