import unittest

from shop.cart import Cart
from shop.pricing import apply_discount
from shop.report import receipt


class ShopTests(unittest.TestCase):
    def test_add_twice_adds_quantity(self):
        cart = Cart()
        cart.add("pen", 2.0)
        cart.add("pen", 2.0, 3)
        self.assertEqual(cart.items["pen"]["quantity"], 4)
        self.assertEqual(cart.subtotal(), 8.0)

    def test_remove_unknown_raises(self):
        with self.assertRaises(KeyError):
            Cart().remove("ghost")

    def test_save10(self):
        self.assertEqual(apply_discount(50, "SAVE10"), 45.0)

    def test_bulk20_at_exactly_100(self):
        self.assertEqual(apply_discount(100, "BULK20"), 80.0)

    def test_bulk20_below_100(self):
        self.assertEqual(apply_discount(99.99, "BULK20"), 99.99)

    def test_receipt_sorted_ignoring_case(self):
        cart = Cart()
        cart.add("banana", 1.0)
        cart.add("Apple", 2.0)
        self.assertEqual(receipt(cart).splitlines()[0], "Apple x 1 = 2.00")
        self.assertEqual(receipt(cart).splitlines()[1], "banana x 1 = 1.00")

    def test_receipt_discount_applied_once(self):
        cart = Cart()
        cart.add("book", 50.0)
        self.assertEqual(receipt(cart, "SAVE10").splitlines()[-1], "TOTAL = 45.00")


if __name__ == "__main__":
    unittest.main()
