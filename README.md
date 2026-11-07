# Workday Form Assistant (MVP)

A local, human-in-the-loop form-filling prototype for Workday career sites hosted on `*.myworkdayjobs.com`.

It uses:
- Python + Playwright (Chromium)
- YAML website rules
- a local Ollama model for ambiguous field mapping
- JSON profile data
- a review-only workflow: **the program never submits the application**

## Important limitations

Workday career sites are customized by each employer and may change frequently. This starter fills standard visible text/email/telephone/URL/number inputs, textareas and native HTML selects. Radio buttons, checkboxes, Workday's custom dropdowns, autocomplete widgets, file uploads, date pickers, rich-text controls and multi-step navigation are left for manual review in this MVP. CAPTCHA and MFA must be completed manually.

The tool deliberately does not click Next, Save, Submit, Apply, or other workflow buttons. It fills the current page only and leaves the browser open.

Use this only with websites you are authorized to access. Do not automate around CAPTCHA, MFA, access controls, or website restrictions.

## 1. Requirements

- Python 3.11+
- Ollama installed and running locally
- A model pulled in Ollama (default: `qwen3:8b`)

Install Ollama model:

```bash
ollama pull qwen3:8b
ollama serve
```

## 2. Install

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
playwright install chromium
```

Copy `.env.example` to `.env` and adjust the Ollama model if needed.

## 3. Configure your profile

Edit `profiles/default.json`. Use only information you are comfortable storing locally.
Do not put passwords, government identifiers, banking data, or other secrets in this profile.

## 4. Run

Pass the actual Workday job application URL (not just the employer's landing page):

```ps1
python -m app.cli `
  --url "https://blackline.wd108.myworkdayjobs.com/en-US/BlackLineCareers/job/Krakow/Software-Engineer_002045/apply/applyManually?source=LinkedIn" `
  --profile profiles/default.json `
  --config sites/workday.yaml
```

The URL must use HTTPS and a `myworkdayjobs.com` hostname. You may need to sign in yourself in the opened browser.

The program will:
1. open the page,
2. inspect visible form controls,
3. match known fields using configured rules,
4. ask Ollama to suggest mappings for remaining fields,
5. validate the mapping and fill supported controls,
6. print a review report and leave Chromium open.

Press Enter in the terminal when you have finished reviewing to close the browser. The application is not submitted.

To disable AI fallback:

```bash
python -m app.cli --url "https://..." --no-ai
```

## 5. Website-specific rules

Edit `sites/workday.yaml`. The `rules` section maps field-label/attribute patterns to profile keys. Keep employer-specific overrides in separate YAML files rather than modifying the engine.

## 6. Safety model

- AI only proposes a `profile_key`; it cannot issue browser actions.
- Proposed keys must exist in the loaded profile.
- Low-confidence or ambiguous suggestions are skipped.
- A field must be uniquely located before it is filled.
- The program never clicks buttons or submits forms.
- Values are not sent to Ollama; only field metadata and available profile key names are sent.
- Screenshots are saved locally in `artifacts/` for debugging. They may contain personal information; protect or delete them appropriately.

## 7. Known next steps

1. Add employer-specific selectors after inspecting each employer's actual form.
2. Add a manual mapping confirmation UI.
3. Implement Workday custom comboboxes with dedicated, tested adapters.
4. Add secure profile storage and a local GUI.
5. Add controlled multi-step navigation, with user confirmation before each transition.

## References

- Playwright locators: https://playwright.dev/python/docs/locators
- Ollama structured outputs: https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx
