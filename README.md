# KESTREL

Kestrel & Loom’s static studio site for GitHub Pages at [kestrelandloom.com](https://kestrelandloom.com/). The published files live at the repository root. Keep the existing `CNAME` and Pages settings.

## Local review

From this directory, run `python3 -m http.server 3000 --bind 127.0.0.1` and visit [localhost:3000](http://localhost:3000). The site needs no installation, build step, environment variables, or third-party scripts.

Run these checks from the same directory.

```sh
python3 _checks/site.py
node --check studio.js
node --check sculpture.js
node --check policy.js
git diff --check
```

The standard-library suite checks links, fragment targets, assets, pricing, inquiry fields, policy navigation, metadata and static content security policies.

For interaction tests run `python3 _checks/browser.py` with Playwright for Python and Chromium installed. Set `CHROMIUM` to a custom executable if needed. The runner serves this checkout on an ephemeral loopback port. It tests phone, tablet and desktop layouts and a JavaScript-disabled fallback. It captures the draft URL in the test browser and stubs the clipboard. It never sends mail.

The pages restrict active content to local resources with a meta content security policy. Keep scripts and styles in files. Review these directives and the privacy disclosures before adding a form processor, analytics, external fonts or embeds.

## Policy drafts

Keep `privacy.html`, `terms.html` and `confidentiality.html` on the development branch pending approval. The review labels, `noindex` directives and sitemap exclusions are editorial safeguards. Access to the private preview is controlled separately. Do not publish this branch before approval.

The three pages share `policy.css`. Every studio and concept footer uses `footer.css`. The privacy link in the inquiry opens in a new tab to preserve form entries. The GitHub, Google and Stripe notices are external links only. There is no integrated checkout. Recheck the privacy disclosures whenever the inquiry flow, hosting, payments, storage or tracking change.

## Editing the site

- `index.html` contains the homepage, pricing, structured data, and email form. Update the FAQ and budget options when changing starting prices.
- `studio.css` controls layout, motion preferences, and visual styling. `studio.js` handles navigation, preview and pricing switches, scroll reveals, and the inquiry draft.
- `sculpture.js` draws the interactive trefoil. Its AVIF and WebP stills in `assets/art` carry the initial view and fallback. Idle motion uses CSS. WebGL draws on interaction and stops when the view settles.
- The four fictional demos share `demo.css`. The project previews in `assets/projects` are captures of the demo covers, excluding the KESTREL return bar. Desktop crops are 1190 × 690 and phone crops are 390 × 730. Refresh both when a demo changes.
- `portfolio.html` points to the work section. The former backup pages at `indexb*.html` point to the current homepage. The old copies remain in Git history.
- `assets/kestrel.webp` uses the original monogram’s alpha mask. The site uses a locally hosted Latin subset of the Sora variable font with its license in `assets/fonts`. The concept imagery is generated for these fictional businesses.

The small-screen navigation starts with ordinary links. The menu takes over only once its handlers are ready. Without observer APIs, the portfolio, pricing and inquiry remain usable and the sculpture keeps its still image.

## Contact flow

The budget field is optional. Blank budgets are marked “Not specified” in the prepared text. The form prepares an email to `kestrelandloom@gmail.com`. The visitor reviews and sends it in their email client. GitHub Pages stores no submissions. Copy inquiry works without an email handler, with a selectable text fallback if clipboard permission is unavailable. Oversize drafts use the same manual handoff to avoid truncation.

To review, choose a service or a price, check the selection, fill the form, and compare the copied text with the email draft. Check blank and invalid inputs as well. No message needs to be sent during testing. Direct in-page delivery would require a configured form endpoint. Keep any private credentials on the server.

## Browser review

Check desktop, tablet, and phone layouts, both portfolio views, pricing groups, and keyboard navigation. Escape closes the small-screen menu. Drag or use the arrow keys on the sculpture, and press Home to restore the initial angle. Reduced motion starts the sculpture paused. Verify the still image and project links with WebGL disabled.
