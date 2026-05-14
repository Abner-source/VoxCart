"""
tools.py
--------
Tool functions for the VoxCart voice agent.

Each function represents one capability the agent can call (a "tool" in
Claude's function-calling terminology).  They are intentionally kept
dependency-free — they only import from store_data.py and the Python
standard library so they are easy to test in isolation.

Return-value conventions
------------------------
• Functions always return a dict with at minimum a "success" key (bool).
• On failure they add an "error" key with a human-readable message.
• This keeps the shape predictable for the LLM later: it can always check
  result["success"] before deciding what to say to the customer.
"""

import store_data  # the single source of truth for all VoxCart data


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _order_summary(order: dict) -> dict:
    """Return a clean, customer-facing summary dict for an order."""
    return {
        "order_id":           order["order_id"],
        "customer_name":      order["customer_name"],
        "customer_email":     order["customer_email"],
        "items":              order["items"],           # list of item dicts
        "total_price":        order["total_price"],
        "status":             order["status"],
        "order_date":         order["order_date"],
        "estimated_delivery": order["estimated_delivery"],
    }


# ---------------------------------------------------------------------------
# 1. lookup_order
# ---------------------------------------------------------------------------

def lookup_order(order_id: str) -> dict:
    """
    Fetch full details for a given order.

    Parameters
    ----------
    order_id : str
        The order identifier, e.g. "ORD-1001".

    Returns
    -------
    dict
        On success → {"success": True, "order": <order summary dict>}
        On failure → {"success": False, "error": <message>}

    Design note
    -----------
    We normalise the input with .strip().upper() so that a caller who
    passes "ord-1001" or " ORD-1001 " still gets a match.  This is
    important for a voice agent where the transcript may have unexpected
    capitalisation.
    """
    normalised = order_id.strip().upper()
    order = store_data.ORDERS.get(normalised)

    if order is None:
        return {
            "success": False,
            "error": f"No order found with ID '{normalised}'. "
                     "Please double-check the order ID and try again.",
        }

    return {
        "success": True,
        "order": _order_summary(order),
    }


# ---------------------------------------------------------------------------
# 2. search_products
# ---------------------------------------------------------------------------

def search_products(query: str) -> dict:
    """
    Search the product catalog by name, category, or description.

    The search splits the query into individual words (tokens) and checks
    whether EVERY token appears somewhere in the combined searchable text
    (name + category + description, all lowercased).

    Why token-based instead of whole-query substring?
    -------------------------------------------------
    Whole-query:  "keyboards" not in "mechanical keyboard" → no match  ← BUG
    Token-based:  "keyboard" (stem of "keyboards") in "mechanical keyboard" → match ✓

    Because we split on whitespace first, "wireless earbuds" becomes two tokens
    ["wireless", "earbuds"] and both must be present — this avoids false positives
    while still catching partial words.

    Parameters
    ----------
    query : str
        A free-text search string, e.g. "wireless" or "keyboards" or "clothing".

    Returns
    -------
    dict
        On success → {"success": True, "results": [<product dicts>], "count": N}
        No results → {"success": True, "results": [], "count": 0,
                      "message": "No products found ..."}
    """
    # Split query into lowercase tokens; filter out empty strings from extra spaces
    tokens = [t for t in query.strip().lower().split() if t] # Case-insensitive and partial token matching

    if not tokens:
        return {
            "success": True,
            "results": [],
            "count": 0,
            "message": "Please provide a search term.",
        }

    matches = []

    for product in store_data.PRODUCTS.values():
        # Build one big lowercase string from all searchable fields.
        # Searching across description too catches things like "noise cancellation"
        # or "waterproof" that might not be in the name or category.
        searchable = " ".join([
            product["name"].lower(),
            product["category"].lower(),
            product["description"].lower(),
        ])

        # ALL tokens must appear somewhere in the searchable text.
        # "keyboards" → token "keyboards"; "keyboard" is a substring of "keyboards"
        # but we check the other way: is the token a substring of the text?
        # e.g. token="keyboard" → "keyboard" in "swiftkey mechanical keyboard (tkl)" → True ✓
        # e.g. token="keyboards" → "keyboards" in "...keyboard..." → False
        # To handle plurals we also check if the token WITHOUT a trailing 's'
        # matches, so "keyboards" → stem "keyboard" is checked as a fallback.
        def token_matches(token: str, text: str) -> bool:
            if token in text:
                return True
            # Simple plural fallback: strip trailing 's' or 'es' and retry
            if token.endswith("es") and len(token) > 3 and token[:-2] in text:
                return True
            if token.endswith("s") and len(token) > 2 and token[:-1] in text:
                return True
            return False

        if all(token_matches(t, searchable) for t in tokens):
            matches.append({
                "id":          product["id"],
                "name":        product["name"],
                "category":    product["category"],
                "price":       product["price"],
                "in_stock":    product["stock"] > 0,
                "stock_count": product["stock"],
                "description": product["description"],
            })

    if not matches:
        return {
            "success": True,
            "results": [],
            "count": 0,
            "message": f"No products found matching '{query}'. "
                       "Try a different keyword or browse by category "
                       "(Electronics, Clothing, Accessories).",
        }

    return {
        "success": True,
        "results": matches,
        "count": len(matches),
    }


# ---------------------------------------------------------------------------
# 3. check_return_policy
# ---------------------------------------------------------------------------

def check_return_policy() -> dict:
    """
    Retrieve the VoxCart return policy text.

    Returns
    -------
    dict
        {"success": True, "policy": <return policy string>}

    Design note
    -----------
    This is the simplest tool — it just fetches a constant.  Wrapping it
    in a dict (rather than returning the string directly) keeps the return
    shape consistent with all other tools, making LLM prompt engineering
    easier later.
    """
    return {
        "success": True,
        "policy": store_data.RETURN_POLICY.strip(),
    }


# ---------------------------------------------------------------------------
# 4. cancel_order
# ---------------------------------------------------------------------------

def cancel_order(order_id: str) -> dict:
    """
    Cancel an order — but only if its current status is "processing".

    Orders that have already been shipped or delivered cannot be cancelled
    through the automated agent; the customer needs to initiate a return
    instead.

    Parameters
    ----------
    order_id : str
        The order identifier to cancel.

    Returns
    -------
    dict
        On success     → {"success": True,  "message": "...", "order_id": ..., "new_status": "cancelled"}
        Not found      → {"success": False, "error": "..."}
        Not cancelable → {"success": False, "error": "...", "current_status": "..."}

    Design note
    -----------
    We mutate store_data.ORDERS in place.  In a real service this would be a
    database write, but for the in-memory prototype this is fine.  The agent
    can confirm the new status from the "new_status" key in the response.
    """
    normalised = order_id.strip().upper()
    order = store_data.ORDERS.get(normalised)

    if order is None:
        return {
            "success": False,
            "error": f"No order found with ID '{normalised}'.",
        }

    current_status = order["status"]

    if current_status != "processing":
        # Map status → friendly explanation for the agent to relay
        reason_map = {
            "shipped":   "It has already been shipped and is on its way to you.",
            "delivered": "It has already been delivered.",
            "cancelled": "It has already been cancelled.",
        }
        reason = reason_map.get(current_status, f"Its current status is '{current_status}'.")
        return {
            "success": False,
            "error": (
                f"Order '{normalised}' cannot be cancelled. {reason} "
                "If you'd like to return a delivered item, please ask about the return policy."
            ),
            "current_status": current_status,
        }

    # Perform the cancellation
    order["status"] = "cancelled"

    return {
        "success": True,
        "message": (
            f"Order '{normalised}' has been successfully cancelled. "
            "A confirmation email will be sent to "
            f"{order['customer_email']} within a few minutes."
        ),
        "order_id":   normalised,
        "new_status": "cancelled",
    }


# ---------------------------------------------------------------------------
# 5. track_shipment
# ---------------------------------------------------------------------------

def track_shipment(order_id: str) -> dict:
    """
    Return shipping status and estimated delivery date for an order.

    Parameters
    ----------
    order_id : str
        The order identifier to track.

    Returns
    -------
    dict
        On success → {"success": True, "order_id": ..., "status": ...,
                      "estimated_delivery": ..., "message": <human-readable summary>}
        On failure → {"success": False, "error": <message>}

    Design note
    -----------
    The "message" field gives the LLM a pre-written, customer-friendly
    sentence it can use verbatim or paraphrase.  This reduces the chance
    of the model hallucinating shipping details.
    """
    normalised = order_id.strip().upper()
    order = store_data.ORDERS.get(normalised)

    if order is None:
        return {
            "success": False,
            "error": f"No order found with ID '{normalised}'.",
        }

    status = order["status"]
    delivery = order["estimated_delivery"]

    # Build a status-specific human-readable message
    message_map = {
        "processing": (
            f"Your order is currently being processed and packaged. "
            f"Estimated delivery: {delivery}."
        ),
        "shipped": (
            f"Great news — your order is on its way! "
            f"Estimated delivery: {delivery}."
        ),
        "delivered": (
            f"Your order was delivered. The estimated delivery date was {delivery}. "
            "If you haven't received it, please contact support."
        ),
        "cancelled": (
            "This order was cancelled and will not be shipped. "
            "If you'd like to place a new order, visit our website or ask me to search for products."
        ),
    }

    message = message_map.get(status, f"Order status: {status}. Estimated delivery: {delivery}.")

    return {
        "success":           True,
        "order_id":          normalised,
        "status":            status,
        "estimated_delivery": delivery,
        "message":           message,
    }


# ---------------------------------------------------------------------------
# Quick smoke-test  (run:  python tools.py)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import json

    def pretty(label: str, result) -> None:
        """Print a labelled, pretty-printed result."""
        print(f"\n{'='*60}")
        print(f"  {label}")
        print(f"{'='*60}")
        print(json.dumps(result, indent=2))

    # 1. lookup_order — existing order
    pretty("lookup_order('ORD-1002')", lookup_order("ORD-1002"))

    # 2. lookup_order — non-existent order
    pretty("lookup_order('ORD-9999')", lookup_order("ORD-9999"))

    # 3. search_products — keyword match
    pretty("search_products('wireless')", search_products("wireless"))

    # 4. search_products — category match
    pretty("search_products('Accessories')", search_products("Accessories"))

    # 5. search_products — no results
    pretty("search_products('robot vacuum')", search_products("robot vacuum"))

    # 6. check_return_policy
    pretty("check_return_policy()", check_return_policy())

    # 7. cancel_order — valid (processing) → should succeed
    pretty("cancel_order('ORD-1003')", cancel_order("ORD-1003"))

    # 8. cancel_order — already shipped → should fail gracefully
    pretty("cancel_order('ORD-1002')", cancel_order("ORD-1002"))

    # 9. cancel_order — already cancelled → should fail gracefully
    pretty("cancel_order('ORD-1004')", cancel_order("ORD-1004"))

    # 10. track_shipment — shipped order
    pretty("track_shipment('ORD-1006')", track_shipment("ORD-1006"))

    # 11. track_shipment — delivered order
    pretty("track_shipment('ORD-1001')", track_shipment("ORD-1001"))

    # 12. track_shipment — processing order
    pretty("track_shipment('ORD-1007')", track_shipment("ORD-1007"))
