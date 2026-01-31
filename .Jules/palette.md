## 2025-05-14 - Keyboard Accessibility for Custom Interactive Elements
**Learning:** Custom interactive elements like sortable table headers or action-oriented links (re-styled as buttons) need explicit `role="button"`, `tabindex="0"`, and `keydown` event listeners (Enter/Space) to be fully accessible to keyboard users.
**Action:** Always verify that interactive elements can be focused and triggered without a mouse. Use `role` and `tabindex` on non-button elements if they must remain as such, or better yet, use semantic `<button>` elements.
