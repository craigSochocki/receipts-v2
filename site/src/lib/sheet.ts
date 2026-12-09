// The bottom sheet (the prototype's #sh): a dialog that slides up with a scrim, closes on the scrim, the Close button or
// Escape, and gives focus back to what opened it. markup() is pure; initSheets() wires the page once.

import { definition } from './glossary';

export function markup(): string {
  return '<div class="sheet-root" id="sheet-root" hidden><div class="scrim" data-sheet-close></div>' +
    '<div class="sheet" role="dialog" aria-modal="true" aria-labelledby="sheet-title"><div class="grab"></div>' +
    '<h2 id="sheet-title"></h2><div id="sheet-body"></div>' +
    '<p><button type="button" class="lnk" data-sheet-close>Close</button></p></div></div>';
}

const OPEN_EVENT = 'sheet:open';

// Any page opens the sheet without holding it: initSheets listens for this event.
export function openSheet(heading: string, html: string, doc: Document = document): void {
  doc.dispatchEvent(new CustomEvent(OPEN_EVENT, { detail: { heading, html } }));
}

export function initSheets(doc: Document = document): { open: (title: string, html: string) => void; close: () => void } {
  const root = doc.getElementById('sheet-root') as HTMLElement;
  const title = doc.getElementById('sheet-title') as HTMLElement;
  const body = doc.getElementById('sheet-body') as HTMLElement;
  let opener: HTMLElement | null = null;

  function close(): void {
    root.hidden = true;
    opener?.focus();
    opener = null;
  }

  function open(heading: string, html: string): void {
    opener = doc.activeElement instanceof HTMLElement ? doc.activeElement : null;
    title.textContent = heading;
    body.innerHTML = html;
    root.hidden = false;
    (root.querySelector('[data-sheet-close].lnk') as HTMLElement).focus();
  }

  doc.addEventListener('click', (event) => {
    const target = event.target as HTMLElement;
    const key = target.closest<HTMLElement>('[data-term]')?.dataset.term;
    if (key !== undefined) {
      const found = definition(key);
      if (found !== null) open(found.title, found.html);
    } else if (target.closest('[data-sheet-close]')) close();
  });
  doc.addEventListener(OPEN_EVENT, (event) => {
    const { heading, html } = (event as CustomEvent<{ heading: string; html: string }>).detail;
    open(heading, html);
  });
  doc.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !root.hidden) close();
  });
  return { open, close };
}
