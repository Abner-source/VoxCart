"""
store_data.py
-------------
Static in-memory data for VoxCart — a fictional e-commerce shop used as a
portfolio voice-agent project.  No database is used; everything is a plain
Python dict or list so any tool function can read and mutate it directly.

Data model notes
----------------
PRODUCTS  : dict  keyed by product id (str) → product details dict
ORDERS    : dict  keyed by order id   (str) → order details dict
RETURN_POLICY : str  — plain text the agent can read out verbatim
"""

# ---------------------------------------------------------------------------
# PRODUCTS
# ---------------------------------------------------------------------------
# Keyed by product id so a lookup is O(1) (no list scan needed).
# Categories used: "Electronics", "Clothing", "Accessories"
# ---------------------------------------------------------------------------

PRODUCTS = {
    "P001": {
        "id": "P001",
        "name": "NovaBuds Pro Wireless Earbuds",
        "category": "Electronics",
        "price": 79.99,
        "stock": 34,
        "description": (
            "True-wireless earbuds with active noise cancellation, "
            "30-hour total battery life, and IPX5 water resistance. "
            "Includes a compact charging case."
        ),
    },
    "P002": {
        "id": "P002",
        "name": "PixelView 4K Smart Monitor 27\"",
        "category": "Electronics",
        "price": 349.99,
        "stock": 12,
        "description": (
            "27-inch 4K UHD IPS display with 144 Hz refresh rate, "
            "USB-C power delivery (65 W), and built-in speakers. "
            "Compatible with all major streaming platforms."
        ),
    },
    "P003": {
        "id": "P003",
        "name": "ChargePad Duo 15W Wireless Charger",
        "category": "Electronics",
        "price": 34.99,
        "stock": 58,
        "description": (
            "Dual-coil wireless charging pad that simultaneously charges "
            "a phone and earbuds case at up to 15 W. "
            "LED indicator and over-temperature protection included."
        ),
    },
    "P004": {
        "id": "P004",
        "name": "SwiftKey Mechanical Keyboard (TKL)",
        "category": "Electronics",
        "price": 109.99,
        "stock": 21,
        "description": (
            "Tenkeyless mechanical keyboard with tactile brown switches, "
            "per-key RGB backlighting, and detachable USB-C cable. "
            "N-key rollover for gaming and fast typing."
        ),
    },
    "P005": {
        "id": "P005",
        "name": "UrbanFlex Men's Jogger Pants",
        "category": "Clothing",
        "price": 44.99,
        "stock": 80,
        "description": (
            "Slim-tapered jogger pants made from 95% cotton / 5% elastane "
            "blend. Features two zip pockets, an adjustable drawstring, "
            "and a brushed interior for warmth. Available in S–XXL."
        ),
    },
    "P006": {
        "id": "P006",
        "name": "AeroLite Women's Running Jacket",
        "category": "Clothing",
        "price": 89.99,
        "stock": 45,
        "description": (
            "Lightweight wind-resistant running jacket with reflective "
            "strips, a rear ventilation panel, and a packable hood. "
            "DWR-coated fabric repels light rain. Sizes XS–XL."
        ),
    },
    "P007": {
        "id": "P007",
        "name": "ClassicFit Oxford Shirt (White)",
        "category": "Clothing",
        "price": 39.99,
        "stock": 100,
        "description": (
            "100% cotton oxford weave shirt with a button-down collar "
            "and a single chest pocket. Machine washable. "
            "Relaxed fit — great for casual or smart-casual occasions."
        ),
    },
    "P008": {
        "id": "P008",
        "name": "TrailMaster Leather Watch",
        "category": "Accessories",
        "price": 129.99,
        "stock": 18,
        "description": (
            "Minimalist quartz watch with a genuine leather strap, "
            "scratch-resistant sapphire crystal, and 50 m water resistance. "
            "Japanese movement. Comes in a gift box."
        ),
    },
    "P009": {
        "id": "P009",
        "name": "PackLight Slim Wallet (RFID Block)",
        "category": "Accessories",
        "price": 24.99,
        "stock": 74,
        "description": (
            "Ultra-thin bifold wallet crafted from full-grain leather. "
            "RFID-blocking lining protects contactless cards. "
            "Holds up to 8 cards and features a quick-access cash slot."
        ),
    },
    "P010": {
        "id": "P010",
        "name": "SkyWear Polarised Sunglasses",
        "category": "Accessories",
        "price": 59.99,
        "stock": 39,
        "description": (
            "TR-90 lightweight frame with polarised UV400 lenses. "
            "Blocks 100% of UVA/UVB rays. Includes a hard case and "
            "microfibre cleaning cloth. Available in black, tortoise, and navy."
        ),
    },
    "P011": {
        "id": "P011",
        "name": "CityCarry Backpack 20L",
        "category": "Accessories",
        "price": 74.99,
        "stock": 27,
        "description": (
            "Water-resistant 20-litre daypack with a padded 15\" laptop sleeve, "
            "a hidden security pocket, and ergonomic shoulder straps. "
            "TSA-friendly clamshell opening for easy security checks."
        ),
    },
    "P012": {
        "id": "P012",
        "name": "ThermoFlask Insulated Bottle 500 ml",
        "category": "Accessories",
        "price": 29.99,
        "stock": 95,
        "description": (
            "Double-wall vacuum-insulated stainless steel bottle. "
            "Keeps drinks cold 24 h or hot 12 h. BPA-free lid with "
            "a carabiner clip. Dishwasher-safe body."
        ),
    },
}


# ---------------------------------------------------------------------------
# ORDERS
# ---------------------------------------------------------------------------
# Keyed by order_id.
# Statuses: "processing" | "shipped" | "delivered" | "cancelled"
# "items" is a list of dicts with product_id, name, quantity, unit_price.
# ---------------------------------------------------------------------------

ORDERS = {
    "ORD-1001": {
        "order_id": "ORD-1001",
        "customer_name": "Alice Johnson",
        "customer_email": "alice.johnson@email.com",
        "items": [
            {"product_id": "P001", "name": "NovaBuds Pro Wireless Earbuds", "quantity": 1, "unit_price": 79.99},
            {"product_id": "P009", "name": "PackLight Slim Wallet (RFID Block)", "quantity": 1, "unit_price": 24.99},
        ],
        "total_price": 104.98,
        "status": "delivered",
        "order_date": "2026-04-20",
        "estimated_delivery": "2026-04-25",
    },
    "ORD-1002": {
        "order_id": "ORD-1002",
        "customer_name": "Brian Carter",
        "customer_email": "brian.carter@email.com",
        "items": [
            {"product_id": "P002", "name": "PixelView 4K Smart Monitor 27\"", "quantity": 1, "unit_price": 349.99},
        ],
        "total_price": 349.99,
        "status": "shipped",
        "order_date": "2026-05-02",
        "estimated_delivery": "2026-05-08",
    },
    "ORD-1003": {
        "order_id": "ORD-1003",
        "customer_name": "Clara Nguyen",
        "customer_email": "clara.n@email.com",
        "items": [
            {"product_id": "P005", "name": "UrbanFlex Men's Jogger Pants", "quantity": 2, "unit_price": 44.99},
            {"product_id": "P007", "name": "ClassicFit Oxford Shirt (White)", "quantity": 1, "unit_price": 39.99},
        ],
        "total_price": 129.97,
        "status": "processing",
        "order_date": "2026-05-09",
        "estimated_delivery": "2026-05-15",
    },
    "ORD-1004": {
        "order_id": "ORD-1004",
        "customer_name": "David Kim",
        "customer_email": "d.kim@email.com",
        "items": [
            {"product_id": "P004", "name": "SwiftKey Mechanical Keyboard (TKL)", "quantity": 1, "unit_price": 109.99},
            {"product_id": "P003", "name": "ChargePad Duo 15W Wireless Charger", "quantity": 1, "unit_price": 34.99},
        ],
        "total_price": 144.98,
        "status": "cancelled",
        "order_date": "2026-04-28",
        "estimated_delivery": "2026-05-04",
    },
    "ORD-1005": {
        "order_id": "ORD-1005",
        "customer_name": "Eva Martinez",
        "customer_email": "eva.m@email.com",
        "items": [
            {"product_id": "P006", "name": "AeroLite Women's Running Jacket", "quantity": 1, "unit_price": 89.99},
            {"product_id": "P010", "name": "SkyWear Polarised Sunglasses", "quantity": 1, "unit_price": 59.99},
        ],
        "total_price": 149.98,
        "status": "delivered",
        "order_date": "2026-04-15",
        "estimated_delivery": "2026-04-21",
    },
    "ORD-1006": {
        "order_id": "ORD-1006",
        "customer_name": "Frank Lee",
        "customer_email": "frank.lee@email.com",
        "items": [
            {"product_id": "P008", "name": "TrailMaster Leather Watch", "quantity": 1, "unit_price": 129.99},
            {"product_id": "P011", "name": "CityCarry Backpack 20L", "quantity": 1, "unit_price": 74.99},
        ],
        "total_price": 204.98,
        "status": "shipped",
        "order_date": "2026-05-05",
        "estimated_delivery": "2026-05-11",
    },
    "ORD-1007": {
        "order_id": "ORD-1007",
        "customer_name": "Grace Patel",
        "customer_email": "grace.patel@email.com",
        "items": [
            {"product_id": "P012", "name": "ThermoFlask Insulated Bottle 500 ml", "quantity": 3, "unit_price": 29.99},
        ],
        "total_price": 89.97,
        "status": "processing",
        "order_date": "2026-05-10",
        "estimated_delivery": "2026-05-17",
    },
    "ORD-1008": {
        "order_id": "ORD-1008",
        "customer_name": "Henry Walsh",
        "customer_email": "h.walsh@email.com",
        "items": [
            {"product_id": "P001", "name": "NovaBuds Pro Wireless Earbuds", "quantity": 1, "unit_price": 79.99},
            {"product_id": "P004", "name": "SwiftKey Mechanical Keyboard (TKL)", "quantity": 1, "unit_price": 109.99},
            {"product_id": "P009", "name": "PackLight Slim Wallet (RFID Block)", "quantity": 1, "unit_price": 24.99},
        ],
        "total_price": 214.97,
        "status": "delivered",
        "order_date": "2026-04-10",
        "estimated_delivery": "2026-04-16",
    },
}


# ---------------------------------------------------------------------------
# RETURN POLICY
# ---------------------------------------------------------------------------

RETURN_POLICY = """
VoxCart Return Policy
=======================

We want you to love every purchase. If something isn't right, here's how
returns work:

1. Return Window
   • Most items can be returned within 30 days of the delivery date.
   • Electronics must be returned within 15 days and must be in original
     packaging with all accessories included.

2. Condition Requirements
   • Items must be unused, unwashed, and in their original condition with
     tags attached (where applicable).
   • Items showing signs of wear, damage, or modification are not eligible
     for return.

3. Non-Returnable Items
   • Earbuds and in-ear headphones cannot be returned once opened, for
     hygiene reasons.
   • Digital products and gift cards are non-refundable.

4. How to Start a Return
   • Contact VoxCart support at support@voxcart.com or call
     1-800-FAKE-STR (1-800-325-3787).
   • Provide your order ID and the reason for the return.
   • You will receive a prepaid return shipping label within 1 business day.

5. Refunds
   • Once your return is received and inspected (1–3 business days), a
     full refund is issued to your original payment method.
   • Refunds typically appear within 5–7 business days depending on your bank.

6. Exchanges
   • We do not process direct exchanges. Please return the item and place
     a new order for the replacement.

7. Damaged or Incorrect Items
   • If you received a damaged or wrong item, contact us within 48 hours
     of delivery and we will ship a replacement at no cost.
"""
