## 2026-02-05 - Synchronizing Keyboard and Mouse Interactions
**Learning:** When adding keyboard accessibility to elements that already have `onclick` handlers with hardcoded parameters (like indices), it is safer to use `this.click()` in the `keydown` listener rather than trying to replicate the logic or parameters. This prevents desynchronization if the underlying structure changes (e.g., columns being hidden or reordered).
**Action:** Use `this.click()` for keyboard handlers on elements with existing `onclick` logic.
