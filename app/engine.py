import re
from pathlib import Path
from playwright.async_api import Page
from app.dom_inspector import inspect_fields
from app.ai_resolver import resolve_with_ollama

def normalize_identifier(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def match_authoritative_identifier(
    field: dict,
    authoritative_identifiers: dict
) -> str | None:

    identifiers = [
        field.get("field_id", ""),
        field.get("name", ""),
        field.get("id", ""),
        *field.get("labels", []),
    ]

    normalized_fields = [
        normalize_identifier(value)
        for value in identifiers
        if value
    ]

    matches = []

    for profile_key, keyword in authoritative_identifiers.items():
        normalized_keyword = normalize_identifier(keyword)

        if any(
            normalized_keyword in value
            for value in normalized_fields
        ):
            matches.append(profile_key)

    if len(matches) == 1:
        return matches[0]

    if len(matches) > 1:
        print(
            f"Ambiguous authoritative identifiers for "
            f"{field.get('field_id')}: {matches}"
        )

    return None


def normalized_text(field: dict) -> str:
    parts = (
        field.get("labels", [])
        # + [field.get("placeholder", ""), field.get("aria_label", ""),
        #    field.get("name", ""), field.get("id", ""),
        #    field.get("autocomplete", "")]
        + [field.get('field_id',"").split("--")[-1]]
    )
    return " ".join(str(x) for x in parts if x).lower().strip()


def matches_rule(field: dict, keywords: list[str]) -> bool:
    identifiers = [
        field.get("field_id", ""),
        field.get("name", ""),
        field.get("id", ""),
        *field.get("labels", []),
    ]

    normalized = {
        re.sub(r"[^a-z0-9]", "", value.lower())
        for value in identifiers
    }

    return any(
        re.sub(r"[^a-z0-9]", "", keyword.lower()) in normalized
        for keyword in keywords
    )

def rule_mappings(fields: list[dict], rules: list[dict], config) -> dict[str, str]:
    mapped = {}

    for field in fields:
        matches = []

        authoritative = match_authoritative_identifier(
        field,
        config.get("field_matching", {}).get(
            "authoritative_identifiers", {}
        )
        )

        if authoritative:
            matches = [authoritative]
        else:
            haystack = normalized_text(field)
            for rule in rules:
                
                if any(pattern.lower() in haystack for pattern in rule.get("patterns", [])):
                    matches.append(rule["profile_key"])
            # Never choose when rules disagree.
            print(matches)
            # if "email" in matches:
            #     # mapped[field["field_id"]] = matches[index of element containg email]
        if len(set(matches)) == 1:
            mapped[field["field_id"]] = matches[0]
        if len(matches) > 1:
            print(f"Ambiguous field mapping: {field['field_id']} -> {matches}")
            continue
    return mapped


def is_excluded_field(field: dict, excluded_keywords: list[str]) -> bool:
    searchable_text = " ".join([
        field.get("field_id", ""),
        field.get("name", ""),
        field.get("id", ""),
        *field.get("labels", []),
        field.get("placeholder", ""),
        field.get("aria_label", ""),
    ]).lower()

    return any(
        keyword.lower() in searchable_text
        for keyword in excluded_keywords
    )

async def locate_field(page: Page, field: dict):
    # Prefer a unique id-based selector captured from the live DOM.
    if field.get("selector"):
        locator = page.locator(field["selector"])
        if await locator.count() == 1:
            return locator

    # Accessible label is often more robust than generated CSS selectors.
    for label in field.get("labels", []):
        locator = page.get_by_label(label, exact=True)
        if await locator.count() == 1:
            return locator

    # Use tag-specific index as a conservative fallback.
    tag = field.get("tag")
    if tag in {"input", "textarea", "select"}:
        locator = page.locator(tag).nth(await page.locator(tag).count() - 1) if False else None
        # Index is global across the inspected selector list, so do not guess here.
    return None


async def fill_one(page: Page, field: dict, value):
    locator = await locate_field(page, field)
    if locator is None:
        return "skipped_no_unique_locator"

    tag = field.get("tag")
    typ = field.get("type", "")
    if typ in {"hidden", "submit", "button", "reset", "file", "password"}:
        return "skipped_unsupported_or_sensitive"

    if tag == "select":
        options = field.get("options", [])
        desired = str(value).strip().casefold()
        exact = [o for o in options if o["label"].strip().casefold() == desired]
        if len(exact) == 1:
            await locator.select_option(value=exact[0]["value"])
            return "filled"
        return "skipped_option_not_found"

    if typ in {"checkbox", "radio"}:
        # Radio groups and checkboxes need explicit semantic rules to avoid
        # selecting the wrong option. Leave them for manual review in MVP.
        return "manual_review_control"

    if tag == "textarea" or typ in {
        "text", "email", "tel", "url", "search", "number"
    }:
        await locator.fill(str(value))
        return "filled"

    return "manual_review_control"


async def run_current_page(page: Page, profile, config: dict, use_ai: bool = True) -> dict:
    fields = await inspect_fields(page)
    excluded_keywords = config.get(
        "field_matching", {}
    ).get("excluded_keywords", [])

    fields = [
        field for field in fields
        if not is_excluded_field(field, excluded_keywords)
    ]

    print(fields)
    rules = config.get("rules", [])
    mappings = rule_mappings(fields, rules, config)

    unresolved = [f for f in fields if f["field_id"] not in mappings]
    ai_results = {}
    ai_error = None

    if use_ai and config.get("settings", {}).get("use_ai_fallback", True) and unresolved:
        try:
            profile_data = profile.model_dump()

            scalar_profile_keys = [
                key
                for key, value in profile_data.items()
                if not isinstance(value, (list, dict))
            ]

            response = await resolve_with_ollama(
                unresolved,
                scalar_profile_keys
)
            threshold = float(config.get("settings", {}).get("ai_confidence_threshold", 0.90))
            allowed = set(profile.model_fields.keys())
            for item in response.mappings:
                if (
                    item.profile_key in allowed
                    and item.confidence >= threshold
                    and item.field_id in {f["field_id"] for f in unresolved}
                ):
                    ai_results[item.field_id] = item.profile_key
        except Exception as exc:
            ai_error = f"{type(exc).__name__}: {exc}"

    mappings.update(ai_results)
    results = []
    for field in fields:
        key = mappings.get(field["field_id"])
        if not key:
            results.append({
                "field_id": field["field_id"],
                "label": field.get("labels") or field.get("aria_label") or field.get("placeholder"),
                "status": "manual_review_unmapped",
            })
            continue

        value = getattr(profile, key, None)
        if value is None or str(value).strip() == "":
            results.append({
                "field_id": field["field_id"],
                "profile_key": key,
                "status": "missing_profile_value",
            })
            continue

        try:
            status = await fill_one(page, field, value)
        except Exception as exc:
            status = f"error: {type(exc).__name__}: {exc}"

        results.append({
            "field_id": field["field_id"],
            "profile_key": key,
            "status": status,
        })

    Path("artifacts").mkdir(exist_ok=True)
    screenshot_path = "artifacts/workday-review.png"
    await page.screenshot(path=screenshot_path, full_page=True)

    return {
        "status": "awaiting_review",
        "detected_fields": len(fields),
        "mapped_fields": len(mappings),
        "results": results,
        "ai_error": ai_error,
        "screenshot": screenshot_path,
        "submission": "manual_only",
        "note": "Review the browser. No workflow buttons were clicked.",
    }
