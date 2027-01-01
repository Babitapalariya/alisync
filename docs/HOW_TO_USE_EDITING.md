# Editing the How to Use section

Edit **frontend/how-to-use.html** for all guide text, steps, links and screenshot markup. This is the source of truth for the guide. Search for a visible heading, `tutorial-shopify`, or an individual step ID such as `guide-step-shopify-03`.

1. Edit the relevant text or markup in `frontend/how-to-use.html`.
2. Run `node frontend/build_how_to.cjs` from the repository root.
3. Refresh the app to review the change, then deploy the generated `frontend/index.html` through the existing deployment process.

For an offline review copy, run `node frontend/build_guide_preview.cjs` after building. Open `docs/review/how-to-use-preview.html` in a browser. This copy embeds images and runs only guide interactions, with no account/API calls. Deployment and Shopify resubmission remain paused until owner review for this update.

When running `node server.js` from `frontend`, the server reads the HTML template on each request: edit it and refresh without rebuilding. Open `http://localhost:3002/` for the app or `http://localhost:3002/how-to-use.html` for the styled standalone guide. For single-file deployments, run the build command above.

The HTML file is a section template bundled into the app at build time for single-file deployments. It uses the app's shared styles and navigation. Keep existing IDs, classes and event handlers when editing text, as these connect search, section navigation, the checklist and screenshot enlargement.

Styles remain in `frontend/how-to-use.css` and the shared styles in `frontend/index.html`. Guide behavior remains in `frontend/how-to-use.js`. The build embeds the guide CSS, JavaScript and screenshots into `index.html`, preserving single-file deployment without additional requests or routes.

## Screenshots

Use paths such as `src="guide-images/current/order-review.png"` in the HTML. Keep images in `frontend/guide-images`. The build embeds the original bytes. Edit alt text and captions alongside each step. Supported formats are PNG, JPEG and WebP. Current screenshots are labelled fictional examples captured from real UI renderers using `python frontend/capture_guide.py`; they must never be described as successful live API transactions. Capture provenance is in `guide-images/current/manifest.json`.

## Previous JSON source

Additional current screenshots cover sign-in, Shopify/AliExpress connection, standalone store selection, Awaiting Stock, Sync Old Products and Notifications/preferences. Capture selected views with `python frontend/capture_guide.py shopify-connect aliexpress-connect quick-start store-manager pending-stock old-products notifications notification-preferences`; omit names to recapture all views. These fixtures never authenticate, query APIs, or submit actions.

Existing screenshots are also reused where they match the documented controls: plans, imported products, product editing, variant mapping, markup, variant locks and supplier remapping. Their captions identify them as reference captures rather than fictional/live-current results. Review images for private information and outdated flows before adding them; legacy app-key/secret connection screenshots are not included. The Profit Reports section reuses the current Orders toolbar image to locate its export action.

`frontend/how-to-use.json` now contains only the reviewed section index. Stale legacy tutorial prose was removed. The build does not generate HTML from JSON. Make content changes in `frontend/how-to-use.html` and update the index when changing sections.

## Verification

Run `python frontend/test_how_to.py` to check all 21 section links, search/no-results, expand/collapse, checklist and screenshot dialogs in Chrome at 1440, 1024 and 390 pixel widths. These local guide tests do not establish fresh Shopify reviewer session success. Record live acceptance separately using `SHOPIFY_REVIEWER_INSTRUCTIONS_PRIVATE.md`. Findings and limits are in `HOW_TO_USE_AUDIT.md`.
