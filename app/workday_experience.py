from playwright.async_api import Page


async def get_field(row, label):
    """
    Find a field inside one repeating row.
    """
    locator = row.get_by_label(label, exact=True)

    if await locator.count() == 1:
        return locator

    # Workday frequently uses custom comboboxes.
    locator = row.get_by_role(
        "combobox",
        name=label,
        exact=True
    )

    if await locator.count() == 1:
        return locator

    return None


async def fill_control(page, row, label, value):
    """
    Fill one field in a repeating row.
    """

    locator = await get_field(row, label)

    if locator is None:
        return "field_not_found"

    tag = await locator.evaluate(
        "(el) => el.tagName.toLowerCase()"
    )

    input_type = await locator.get_attribute("type") or ""

    # Native HTML dropdown
    if tag == "select":
        try:
            await locator.select_option(label=str(value))
            return "filled"
        except Exception:
            return "option_not_found"

    # Workday custom dropdown
    if tag != "select" and (
        input_type == "combobox"
        or await locator.get_attribute("role") == "combobox"
    ):
        await locator.click()

        option = page.get_by_role(
            "option",
            name=str(value),
            exact=True
        )

        if await option.count() == 1:
            await option.click()
            return "filled"

        return "option_not_found"

    # Checkbox
    if input_type == "checkbox":
        if bool(value):
            await locator.check()
        else:
            await locator.uncheck()

        return "filled"

    # Date controls require a dedicated format adapter.
    if input_type == "date":
        if len(str(value)) == 7:
            return "manual_review_date_format"

    # Ordinary text inputs and textareas
    if tag in ("input", "textarea"):
        await locator.fill(str(value))
        return "filled"

    return "manual_review_control"


async def fill_repeating_group(
    page: Page,
    records: list,
    group_config: dict,
    group_name: str
):
    """
    Fill a repeating Workday section.

    Adds rows when there are fewer rows than profile records.
    Never deletes existing rows.
    """

    if not records:
        return {
            "group": group_name,
            "status": "no_records",
            "records": []
        }

    section = page.locator(
        group_config["section_selector"]
    )

    if await section.count() != 1:
        raise ValueError(
            f"{group_name}: section selector must match exactly once"
        )

    rows = section.locator(
        group_config["row_selector"]
    )

    add_button_name = group_config["add_button_name"]

    # Add rows until there is one row per profile record.
    while await rows.count() < len(records):

        add_button = section.get_by_role(
            "button",
            name=add_button_name,
            exact=True
        )

        if await add_button.count() != 1:
            raise ValueError(
                f"{group_name}: Add Another button not found uniquely"
            )

        previous_count = await rows.count()

        await add_button.click()

        await page.wait_for_function(
            """({selector, previousCount}) =>
                document.querySelectorAll(selector).length > previousCount
            """,
            arg={
                "selector": group_config["section_selector"]
                + " "
                + group_config["row_selector"],
                "previousCount": previous_count
            },
            timeout=10000
        )

    results = []

    for index, record in enumerate(records):

        row = rows.nth(index)

        await row.wait_for(state="visible")

        record_result = {}

        for profile_key, label in group_config["fields"].items():

            value = getattr(record, profile_key, None)

            if value is None or value == "":
                continue

            status = await fill_control(
                page,
                row,
                label,
                value
            )

            record_result[profile_key] = status

        results.append({
            "record": index + 1,
            "fields": record_result
        })

    return {
        "group": group_name,
        "status": "processed",
        "expected_records": len(records),
        "existing_rows": await rows.count(),
        "records": results
    }


async def run_experience_stage(
    page: Page,
    profile,
    config: dict
):
    """
    Process Workday My Experience sections.
    """

    group_configs = config.get(
        "experience_groups",
        {}
    )

    results = []

    groups = {
        "work_experience": profile.work_experience,
        "education": profile.education,
        "languages": profile.languages
    }

    for group_name, records in groups.items():

        if group_name not in group_configs:
            results.append({
                "group": group_name,
                "status": "configuration_missing"
            })
            continue

        result = await fill_repeating_group(
            page=page,
            records=records,
            group_config=group_configs[group_name],
            group_name=group_name
        )

        results.append(result)

    return {
        "stage": "my_experience",
        "status": "awaiting_review",
        "groups": results,
        "submission": "manual_only"
    }