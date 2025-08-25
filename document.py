# 1. request.json → request.get_json() or {}

data = request.get_json() or {}

# Reason:
# request.json fails if the client sends invalid or no JSON (NoneType error). Using get_json() is safer, and or {} ensures we always have a dictionary instead of crashing.
# -----------------------------------------------------------------------

# 2. Input validation for required fields

required_fields = ['name', 'sku', 'price']
missing = [f for f in required_fields if f not in data]
if missing:
    return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

# Reason:
# Without validation, if the client forgets to send sku or price, the code will break at runtime. Adding validation ensures the API fails gracefully and gives a clear error message.
# --------------------------------------------------------------------------
  
# 3. Store price as Decimal instead of float
from decimal import Decimal
price = Decimal(str(data['price']))

# Reason:
# Floats cause rounding errors (e.g., 19.99 may become 19.989999). Since price is financial data, exact precision is required, so Decimal (or SQL NUMERIC) is the correct type.
# --------------------------------------------------------------------------

# 4. Positive price check
if price < 0:
    return jsonify({"error": "Price must be positive"}), 400

# Reason:
# Negative product prices don’t make sense in business logic. This validation prevents invalid financial data from entering the system.
# ---------------------------------------------------------------------------

# 5. SKU uniqueness check

try:
    db.session.flush()  # check DB constraints before full commit
except IntegrityError:
    db.session.rollback()
    return jsonify({"error": "SKU must be unique"}), 400

# Reason:
# Business rule: SKUs must be unique across the platform. Without this, duplicate SKUs could cause inventory mismatches. flush() lets us catch the DB constraint violation early and handle it gracefully.

# ---------------------------------------------------------------------------
# 6. Use one commit instead of multiple
db.session.add(product)
db.session.flush()
# add inventory if provided
db.session.commit()

# Reason:
# The original code used two commits (for product and inventory). If the second commit failed, you’d have a product without inventory (inconsistent data). Using a single commit ensures atomicity (either everything succeeds or everything rolls back).
# ---------------------------------------------------------------------------

# 7. Make initial inventory optional

if 'warehouse_id' in data and 'initial_quantity' in data:
    inventory = Inventory(
        product_id=product.id,
        warehouse_id=data['warehouse_id'],
        quantity=data['initial_quantity']
    )
    db.session.add(inventory)

# Reason:
# Not every product has stock at creation time. By making inventory optional, we support both “create product only” and “create product with stock” flows.
# ---------------------------------------------------------------------------

# 8. Error handling for commit

try:
    db.session.commit()
except Exception as e:
    db.session.rollback()
    return jsonify({"error": str(e)}), 500

# Reason:
# Without error handling, if the DB commit fails (e.g., invalid warehouse ID), the API crashes. Wrapping commit in a try/except ensures DB rollback (safe state) and a clear error response.
# ---------------------------------------------------------------------------
# 9. Remove direct product-warehouse binding
# Change:
# Removed warehouse_id field from the Product model creation.
# Reason:
# Products can exist in multiple warehouses. Binding a product to only one warehouse in Product breaks this rule. Instead, the relationship is correctly handled in the Inventory table.
