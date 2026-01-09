from __future__ import annotations

from datetime import datetime, timedelta


def evaluate_return_eligibility(
    *,
    order_status: dict | None,
    items: list[str],
    reason: str,
    window_days: int = 30,
) -> tuple[bool, str, str]:
    """
    MVP policy-driven heuristic:
    - eligible if order exists and processed_at within window_days
    - final sale excluded if any item title contains "final sale"
    """
    if not order_status:
        return False, "order_not_found", "I couldn’t verify the order. Please confirm your order number and email."

    processed_at = order_status.get("processed_at")
    if processed_at:
        try:
            dt = datetime.fromisoformat(processed_at.replace("Z", "+00:00"))
        except Exception:
            dt = None
        if dt is not None:
            if dt < datetime.utcnow().astimezone(dt.tzinfo) - timedelta(days=window_days):
                return False, "outside_window", f"Returns are only available within {window_days} days of purchase."

    combined_items = " ".join(items).lower()
    if "final sale" in combined_items:
        return False, "final_sale", "Final sale items aren’t eligible for returns."

    instructions = (
        "You’re eligible to return this item.\n\n"
        "Next steps:\n"
        "1) Reply with which item(s) you’re returning and the reason.\n"
        "2) We’ll provide return instructions and, if available, a return label.\n"
        "3) After we receive and inspect the return, we’ll issue your refund per policy."
    )
    return True, "eligible", instructions

