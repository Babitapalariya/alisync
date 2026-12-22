"""Record authorized customer-data responses before returning them."""
from fastapi import HTTPException
from .models import CustomerDataAccessLog


def record_access(db, shop, action, resource_ids, commit=True):
    actor = db.info.get("user_id")
    if actor != shop.user_id:
        raise HTTPException(403, "Customer data access requires the store owner's account")
    db.add(CustomerDataAccessLog(
        shop_id=shop.id, actor_user_id=actor,
        shopify_user_id=db.info.get("shopify_user_id"),
        action=action, resource_ids=[int(value) for value in resource_ids],
    ))
    if commit:
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise HTTPException(503, "Customer data access could not be recorded. Please retry.") from None
