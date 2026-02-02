## 2026-02-02 - [Table Sorting Accessibility]
**Learning:** Custom interactive elements like sortable table headers need explicit `role="button"`, `tabindex="0"`, and `keydown` event listeners for 'Enter' and 'Space' keys to be accessible to keyboard users. Using `aria-sort` is also essential for communicating the sort state to screen readers.
**Action:** Always include these attributes and listeners when implementing client-side table sorting. Use ▲ (U+25B2) for ascending and ▼ (U+25BC) for descending as per the project's UX standards.
