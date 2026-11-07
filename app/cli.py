import argparse
import asyncio
import json
import os
from pathlib import Path
from dotenv import load_dotenv
from playwright.async_api import async_playwright

from app.engine import run_current_page
from app.models import UserProfile
from app.site_config import load_site_config, validate_workday_url
from app.workday_experience import run_experience_stage

async def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Human-reviewed Workday form assistant")
    parser.add_argument("--url", required=True, help="Full Workday application URL")
    parser.add_argument("--profile", default="profiles/default.json")
    parser.add_argument("--config", default="sites/workday.yaml")
    parser.add_argument("--no-ai", action="store_true")
    args = parser.parse_args()

    validate_workday_url(args.url)
    config = load_site_config(args.config)

    raw_profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    profile = UserProfile.model_validate(raw_profile)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context()
        page = await context.new_page()
        page.set_default_timeout(8000)

        print(f"Opening {args.url}")
        await page.goto(args.url, wait_until="domcontentloaded")
        print("\nIf sign-in, MFA, or a consent prompt is required, complete it manually.")
        print("The tool will inspect the current page after you press Enter.")
        await asyncio.to_thread(input, "Press Enter when the application form is visible... ")

        report = await run_current_page(
            page=page,
            profile=profile,
            config=config,
            use_ai=not args.no_ai,
        )

        print("\n===== REVIEW REPORT =====")
        print(json.dumps(report, indent=2, ensure_ascii=False))
        print("\n===== STAGE 1 COMPLETE =====")

        print(
            "Review the Personal Information page in Chromium."
        )

        answer = await asyncio.to_thread(
            input,
            "\nWhen ready, manually navigate to My Experience "
            "in the browser and press Enter. Type 'skip' to finish: "
        )

        if answer.strip().lower() != "skip":

            print("\n===== STAGE 2: MY EXPERIENCE =====")

            experience_report = await run_experience_stage(
                page=page,
                profile=profile,
                config=config
            )

            print(json.dumps(
                experience_report,
                indent=2,
                ensure_ascii=False
            ))

            await page.screenshot(
                path="artifacts/workday-experience-review.png",
                full_page=True
            )

        print("\nReview the application in Chromium.")
        print("No application submission has been performed.")

        await asyncio.to_thread(
            input,
            "Press Enter to close the browser..."
        )

        await context.close()
        await browser.close()
        print("\nThe browser will remain open. Review the form in Chromium.")
        print("This tool will NOT submit, save, or advance the application.")
        await asyncio.to_thread(input, "Press Enter here to close the browser... ")

        await context.close()
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
