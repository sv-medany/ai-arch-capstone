"""Made-up shop data for the demo. Commerce Core and the Customer Store would provide it."""
SEGMENTS = {"loyal": 4200, "new": 2600, "at risk": 1900, "all": 14500}                # people who agreed to messages
CATEGORIES = ("electronics", "grocery")
PRODUCTS = [                                                                            # sku, name, category, stock, price, cost, picture
    ("AUD-101", "Wireless headphones", "electronics", 240, 299, 180, "🎧"),
    ("AUD-102", "Studio headphones", "electronics", 60, 899, 610, "🎙️"),
    ("AUD-103", "Sport earbuds", "electronics", 12, 199, 110, "🏃"),
    ("SKU-4471", "Fast charger", "electronics", 500, 89, 40, "🔌"),
    ("COF-201", "Arabic coffee, 1 kg", "grocery", 320, 75, 48, "☕"),
    ("DAT-202", "Ajwa dates, 1 kg", "grocery", 180, 95, 60, "🌴"),
]
STAFF = [                                                                               # id, username, name, role, category, still works here
    ("m1", "noura", "Noura", "category_manager", "electronics", True),
    ("m2", "faisal", "Faisal", "category_manager", "grocery", True),
    ("l1", "layla", "Layla", "marketing_lead", None, True),
    ("m3", "omar", "Omar", "category_manager", "electronics", False),
]
CUSTOMERS = {"c1": ("Sara", "loyal"), "c2": ("Khalid", "new")}
