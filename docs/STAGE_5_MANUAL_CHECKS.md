# Stage 5 — manual acceptance checklist

Use this checklist before marking Stage 5 fully verified. Automated tests and a desktop screenshot do not replace checks with a real browser, assistive technology, and a physical mobile device.

## Test setup

- [ ] Record the test date, browser and version, operating system, device model (if physical), and the commit being tested.
- [ ] Use a dedicated test account and fictional project content. Do not capture real farmer names, contact details, passwords, or private records in screenshots.
- [ ] Start with a clean browser session, then repeat key checks with an existing signed-in session.
- [ ] Record each result as **Pass**, **Fail**, or **Not tested**. Include the page, steps, expected result, actual result, and a redacted screenshot or short recording for failures.

## Mobile and reflow

Test at 320px, 360px, 390px, and 768px viewport widths, then repeat on at least one physical phone.

- [ ] Home, Discover, sign-in, registration, accessibility settings and How to use pages reflow without horizontal page scrolling.
- [ ] Sign in and open My dashboard; project names and long user-entered text wrap without covering controls.
- [ ] Open a project and visit its assessment, checklist, weather and progress pages.
- [ ] Complete a native assessment form, add a checklist item, complete it, and record an observation.
- [ ] Confirm buttons, radio controls, checkboxes, selects and navigation remain visible and usable with touch.
- [ ] Open and close the mobile navigation repeatedly; confirm its expanded state matches what is visible.
- [ ] Repeat the most important flows at 200% and 400% browser zoom. Content and controls must remain available without overlapping or being clipped.

## Keyboard and screen-reader access

- [ ] Complete the public journey using only the keyboard: Tab, Shift+Tab, Enter, Space and Escape.
- [ ] Confirm the skip link is visible on focus and moves focus to the main content.
- [ ] Confirm focus indicators remain visible in light and dark themes.
- [ ] Open and close the navigation with the keyboard; focus returns to the menu button after Escape.
- [ ] Navigate weather tables and other horizontally scrollable regions without losing keyboard focus.
- [ ] Submit an invalid form and confirm the error is announced and focus moves to a useful error heading or message.
- [ ] Confirm every input has an understandable accessible name and associated help/error text.
- [ ] Check headings, landmarks, labels, status messages, table headers and control states with a screen reader.
- [ ] Test at least one supported screen reader/browser combination on desktop and one screen-reader combination on a physical phone. Record the exact combinations used.
- [ ] Check contrast in both themes and confirm reduced-motion preferences are respected.

## Slow-connection and low-data behavior

- [ ] Use browser network throttling (for example, Slow 3G) and reload the home page in Standard mode.
- [ ] Save Low-data mode, reload, and confirm the page remains understandable and navigation/forms remain usable.
- [ ] In Low-data mode, confirm the homepage illustration and general app enhancement script are not requested.
- [ ] Confirm essential content and native form submissions still work when JavaScript is disabled.
- [ ] Confirm no weather request occurs merely by opening an assessment or project page; weather is requested only after the user explicitly asks to check it.
- [ ] Record transferred bytes and request counts for the same page in Standard and Low-data modes. Do not claim a specific saving until measured.
- [ ] Repeat after a throttled request fails or times out; confirm the user can retry and that saved project content is not silently lost.

## Print and Save as PDF

- [ ] Open a saved assessment with a weather snapshot and use Print Preview / Save as PDF.
- [ ] Confirm the project title, assessment content, weather source, retrieval time, status and forecast limitations are readable.
- [ ] Confirm wide tables fit the printed page or are legible across pages.
- [ ] Confirm navigation, buttons and form controls do not obscure the report.
- [ ] Check long project names, long paragraphs and page breaks for clipping or unreadable splits.
- [ ] Test both light and dark display themes; printed output should remain legible.
- [ ] Check whether collapsed details sections are omitted; expand any required sections before printing and record that limitation.

## Sign-off record

| Area | Result | Evidence / issue reference |
| --- | --- | --- |
| Mobile and reflow | Not tested | |
| Keyboard | Not tested | |
| Screen reader | Not tested | |
| Contrast and reduced motion | Not tested | |
| Slow connection and low-data | Not tested | |
| Print / Save as PDF | Not tested | |

Do not change a result to Pass based only on an automated test. If any required area is not tested or has an unresolved failure, Stage 5 remains pending sign-off.
