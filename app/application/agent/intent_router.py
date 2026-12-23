"""Deterministic bilingual routing to a narrow set of typed tools."""

import re
from dataclasses import dataclass
from enum import StrEnum


class Intent(StrEnum):
    MENU_KNOWLEDGE = "menu_knowledge"
    EXACT_MENU = "exact_menu_lookup"
    ORDER_STATUS = "order_status"
    RESERVATION_LOOKUP = "reservation_lookup"
    AVAILABILITY = "reservation_availability"
    RESERVATION_CREATE = "reservation_create_proposal"
    RESERVATION_CANCEL = "reservation_cancel_proposal"
    HANDOFF = "human_handoff"
    GREETING = "greeting"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class RoutedIntent:
    intent: Intent
    tool_names: tuple[str, ...] = ()


class IntentRouter:
    _order_code = re.compile(r"\bORD-[A-Z0-9-]+\b", re.IGNORECASE)
    _reservation_code = re.compile(r"\bRSV-[A-Z0-9-]+\b", re.IGNORECASE)

    def route(self, message: str) -> RoutedIntent:
        text = message.casefold()
        if re.fullmatch(r"\s*(hi|hello|hey|नमस्ते|नमस्कार|हाय)[!.\s]*", text):
            return RoutedIntent(Intent.GREETING)
        if any(
            word in text
            for word in ("human", "person", "staff", "agent", "कर्मचारी", "इंसान", "व्यक्ति")
        ):
            return RoutedIntent(Intent.HANDOFF, ("request_human_handoff",))
        if any(
            word in text
            for word in (
                "cancel reservation",
                "cancel booking",
                "cancel my booking",
                "cancel reservation please",
                "रद्द",
                "कैंसल",
            )
        ):
            return RoutedIntent(Intent.RESERVATION_CANCEL, ("propose_reservation_cancellation",))
        if self._order_code.search(message) or any(
            word in text for word in ("order status", "track my order", "ऑर्डर की स्थिति", "मेरा ऑर्डर")
        ):
            return RoutedIntent(Intent.ORDER_STATUS, ("get_order_status",))
        if self._reservation_code.search(message) or any(
            word in text
            for word in ("my reservation", "reservation status", "मेरी बुकिंग", "आरक्षण की स्थिति")
        ):
            return RoutedIntent(Intent.RESERVATION_LOOKUP, ("get_reservation",))
        if any(
            word in text
            for word in ("reserve", "reservation", "book a table", "booking", "बुक", "आरक्षण")
        ):
            return RoutedIntent(Intent.RESERVATION_CREATE, ("propose_reservation",))
        if any(
            word in text
            for word in ("available", "availability", "table for", "खाली टेबल", "उपलब्धता")
        ):
            return RoutedIntent(Intent.AVAILABILITY, ("check_reservation_availability",))
        if any(
            word in text
            for word in (
                "bowl",
                "curry",
                "salad",
                "samosa",
                "kulfi",
                "chai",
                "soda",
                "paneer",
                "chickpea",
                "peanut",
                "dal",
                "tofu",
                "price of",
                "cost of",
                "contains",
                "contain",
                "milk",
                "wheat",
                "peanuts",
                "soy",
                "sku",
                "price",
                "menu item",
                "dish",
                "menu",
                "vegetarian",
                "vegan",
                "कीमत",
                "मेन्यू",
                "मेनू",
                "डिश",
                "शाकाहारी",
            )
        ):
            return RoutedIntent(
                Intent.EXACT_MENU,
                ("search_menu", "get_menu_item_details"),
            )
        if any(
            word in text
            for word in (
                "allergy",
                "allergen",
                "opening",
                "hours",
                "policy",
                "ingredients",
                "delivery",
                "एलर्जी",
                "समय",
                "नीति",
                "सामग्री",
                "डिलीवरी",
                "खुलने",
            )
        ):
            return RoutedIntent(Intent.MENU_KNOWLEDGE)
        return RoutedIntent(Intent.UNSUPPORTED)
