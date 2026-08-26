# PILLAR: Decision
#
# Universal product scoring engine — turns product + requirements into a
# score and a plain-language BUY / CONSIDER / AVOID verdict.
# Works for ANY product (electronics, furniture, doors, clothing, groceries,
# vehicles, appliances, etc.) — nothing here is tied to one product type.
#
# This is a transparent, rule-based decision layer today. If you later want
# it to *learn* from what users actually click on or buy (rather than a
# fixed formula), this is the natural place to swap in Azure Personalizer:
# feed it the same (requirements, product) context plus a list of
# candidates, let it rank them, and send back a reward signal after the
# user acts on the result.

PURPOSE_REASONS = {
    "personal-use": ("Good fit for everyday personal use", 12),
    "gift": ("Suitable as a gift", 10),
    "work-professional": ("Suitable for work or professional use", 15),
    "business-commercial": ("Suitable for business or commercial use", 15),
    "study-education": ("Useful for study or educational purposes", 12),
    "home-living": ("Suitable for home and everyday living", 12),
    "health-fitness": ("Supports health and fitness goals", 12),
    "hobby-recreational": ("Good match for a hobby or recreational use", 10),
    "creative-content": ("Suitable for creative or content-creation work", 12),
    "travel-outdoor": ("Practical for travel or outdoor use", 12),
    "gaming": ("Suitable for gaming", 15),
    "investment-resale": ("Reasonable choice if buying to resell or invest", 8),
    "safety-security": ("Suitable for safety or security needs", 15),
    "renovation-construction": ("Suitable for renovation or construction projects", 15),
}

CONDITION_ADJUSTMENTS = {
    "new": (5, "Brand new condition"),
    "refurbished": (0, "Refurbished — verify warranty coverage"),
    "used-good": (-5, "Used but in good condition — inspect carefully"),
    "used-fair": (-15, "Used in fair condition — expect wear and lower resale value"),
}


def calculate_score(requirements, product):
    """
    requirements: dict with keys budget (int), purpose (str), condition (str, optional)
    product: dict with keys name, brand, category, price, confidence (all product-agnostic)
    """
    score = 50
    reasons = []

    budget = requirements.get("budget", 0)
    product_price = product.get("price", 0)

    if budget and product_price:
        if product_price <= budget:
            headroom = (budget - product_price) / budget
            bonus = 20 if headroom >= 0.15 else 15
            score += bonus
            reasons.append("Fits your budget")
        else:
            overage = (product_price - budget) / budget
            penalty = 25 if overage > 0.25 else 10
            score -= penalty
            reasons.append("Exceeds your budget")

    purpose = requirements.get("purpose", "").strip().lower()
    if purpose in PURPOSE_REASONS:
        reason, points = PURPOSE_REASONS[purpose]
        score += points
        reasons.append(reason)

    condition = requirements.get("condition", "").strip().lower()
    if condition in CONDITION_ADJUSTMENTS:
        points, reason = CONDITION_ADJUSTMENTS[condition]
        score += points
        reasons.append(reason)

    category = str(product.get("category", "")).lower()
    purpose_label = purpose.replace("-", " ")
    if purpose_label and category and any(word in category for word in purpose_label.split()):
        score += 5
        reasons.append("Product category aligns with your stated purpose")

    score = max(0, min(score, 100))

    if score >= 80:
        decision = "BUY"
        headline = "Yes — you can buy this"
    elif score >= 60:
        decision = "CONSIDER"
        headline = "Maybe — weigh the trade-offs"
    else:
        decision = "AVOID"
        headline = "No — hold off on this one"

    return {
        "score": score,
        "decision": decision,
        "headline": headline,
        "reasons": reasons,
    }
