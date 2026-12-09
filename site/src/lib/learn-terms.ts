// First-use jargon marking for Learn pages (the design plan's section 6, chunk 2 of the build order):
// inside any [data-learn-terms] container, the first use of each glossary term on the page becomes a
// button with a dotted underline; tapping it opens the existing bottom sheet with the plain meaning,
// a Go deeper link to the term's level (when it has one) and a Glossary link to the term's anchor.
// Marking is Learn-only for now; the app-wide rollout is a later chunk in the plan.

import { LEGACY_IDS } from './glossary';
import { entryById, findFirstUses, glossaryEntries, type GlossaryEntry, type TextSegment } from './term-matcher';
import { openSheet } from './sheet';

const SKIP = new Set(['A', 'BUTTON', 'SCRIPT', 'STYLE', 'TEXTAREA', 'SELECT']);

export function sheetHtml(entry: GlossaryEntry): string {
  let html = `<p>${entry.plain}</p>`;
  if (entry.level !== undefined) {
    const [track, slug] = entry.level.split('/');
    html += `<p><a class="lnk" href="/receipts/app/learn/${track}/${slug}">Go deeper: ${entry.level} →</a></p>`;
  }
  html += `<p><a class="lnk" href="/receipts/app/learn/glossary#term-${entry.id}">Glossary →</a></p>`;
  return html;
}

// A marker remembers which terms a page has already used, so each term is marked once per page,
// at its first use in reading order. Pure, so the rule is testable without a DOM.
export function createMarker(preUsed: string[] = []): { mark: (text: string) => TextSegment[] } {
  const used = new Set<string>(preUsed);
  return {
    mark(text: string): TextSegment[] {
      const remaining = glossaryEntries.filter((entry) => !used.has(entry.id));
      const matches = findFirstUses(text, remaining);
      const segments: TextSegment[] = [];
      let at = 0;
      for (const match of matches) {
        if (match.index > at) segments.push({ text: text.slice(at, match.index) });
        segments.push({ text: match.shown, entry: match.entry });
        at = match.index + match.length;
        used.add(match.entry.id);
      }
      if (at < text.length) segments.push({ text: text.slice(at) });
      return segments;
    },
  };
}

function textNodes(root: HTMLElement): Text[] {
  const walker = root.ownerDocument.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      let parent = node.parentElement;
      while (parent !== null && parent !== root) {
        if (SKIP.has(parent.tagName)) return NodeFilter.FILTER_REJECT;
        parent = parent.parentElement;
      }
      return node.textContent !== null && node.textContent.trim() !== '' ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP;
    },
  });
  const nodes: Text[] = [];
  let node = walker.nextNode();
  while (node !== null) {
    nodes.push(node as Text);
    node = walker.nextNode();
  }
  return nodes;
}

// Terms the older withTerms pass already linked on this page count as used: the rollout must not
// mark a term twice on one screen.
export function legacyUsedIds(root: HTMLElement): string[] {
  const ids = new Set<string>();
  for (const el of root.querySelectorAll<HTMLElement>('[data-term]')) {
    const id = LEGACY_IDS[el.dataset.term ?? ''];
    if (id !== undefined) ids.add(id);
  }
  return [...ids];
}

// Marks each term's first use across the container, in reading order, with a shared marker so
// re-runs after the page renders more content keep the once-per-screen rule.
export function markLearnTerms(root: HTMLElement, marker: { mark: (text: string) => TextSegment[] } = createMarker(legacyUsedIds(root))): number {
  let marked = 0;
  for (const node of textNodes(root)) {
    const segments = marker.mark(node.textContent ?? '');
    if (segments.every((segment) => segment.entry === undefined)) continue;
    const fragment = node.ownerDocument.createDocumentFragment();
    for (const segment of segments) {
      if (segment.entry === undefined) {
        fragment.append(node.ownerDocument.createTextNode(segment.text));
      } else {
        const button = node.ownerDocument.createElement('button');
        button.type = 'button';
        button.className = 'jargon';
        button.dataset.entry = segment.entry.id;
        button.setAttribute('aria-label', `Explain ${segment.entry.term}`);
        button.textContent = segment.text;
        fragment.append(button);
        marked += 1;
      }
    }
    node.replaceWith(fragment);
  }
  return marked;
}

let clickWired = false;

export function initLearnTerms(doc: Document = document): void {
  for (const root of doc.querySelectorAll<HTMLElement>('[data-learn-terms]')) {
    const marker = createMarker(legacyUsedIds(root));
    markLearnTerms(root, marker);
    // Screens that render their content after load (votes, evidence, explore) get re-marked as
    // their content arrives; the shared marker keeps it to first use per screen.
    let marking = false;
    const observer = new MutationObserver(() => {
      if (marking) return;
      marking = true;
      markLearnTerms(root, marker);
      marking = false;
    });
    observer.observe(root, { childList: true, subtree: true });
  }
  if (clickWired) return;
  clickWired = true;
  doc.addEventListener('click', (event) => {
    const button = (event.target as HTMLElement).closest<HTMLElement>('[data-entry]');
    if (button === null) return;
    const entry = entryById(button.dataset.entry ?? '');
    if (entry !== null) openSheet(entry.term, sheetHtml(entry), doc);
  });
}
