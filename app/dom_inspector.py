from playwright.async_api import Page


INSPECT_JS = r'''
() => {
  const selectors = [
    'input:not([type="hidden"])',
    'textarea',
    'select',
    '[role="combobox"]',
    '[role="radio"]',
    '[role="checkbox"]',
    'button[aria-haspopup="listbox"]'
  ];
  const nodes = Array.from(document.querySelectorAll(selectors.join(',')));
  return nodes.map((el, index) => {
    const id = el.id || '';
    const labels = [];
    if (el.labels) {
      for (const label of el.labels) labels.push(label.innerText || label.textContent || '');
    }
    const labelledBy = el.getAttribute('aria-labelledby');
    if (labelledBy) {
      for (const idRef of labelledBy.split(/\\s+/)) {
        const node = document.getElementById(idRef);
        if (node) labels.push(node.innerText || node.textContent || '');
      }
    }
    const parentLabel = el.closest('label');
    if (parentLabel) labels.push(parentLabel.innerText || parentLabel.textContent || '');
    const visible = !!(el.getClientRects().length);
    const type = (el.getAttribute('type') || el.tagName.toLowerCase()).toLowerCase();
    return {
      field_id: id || `field_${index}`,
      tag: el.tagName.toLowerCase(),
      type,
      name: el.getAttribute('name') || '',
      id,
      labels: [...new Set(labels.map(x => x.trim()).filter(Boolean))],
      placeholder: el.getAttribute('placeholder') || '',
      aria_label: el.getAttribute('aria-label') || '',
      autocomplete: el.getAttribute('autocomplete') || '',
      required: !!el.required || el.getAttribute('aria-required') === 'true',
      visible,
      disabled: !!el.disabled,
      selector: id ? `#${CSS.escape(id)}` : null,
      index,
      options: el.tagName.toLowerCase() === 'select'
        ? Array.from(el.options).map(o => ({label: o.textContent.trim(), value: o.value}))
        : []
    };
  }).filter(x => x.visible && !x.disabled);
}
'''


async def inspect_fields(page: Page) -> list[dict]:
    return await page.evaluate(INSPECT_JS)
