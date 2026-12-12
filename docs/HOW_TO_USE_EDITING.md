# Editing the How to Use section

Edit **frontend/how-to-use.html** for all guide text, steps, links and screenshot markup. This is the source of truth for the guide. Search for a visible heading, `tutorial-shopify`, or an individual step ID such as `guide-step-shopify-03`.

1. Edit the relevant text or markup in `frontend/how-to-use.html`.
2. Run `node frontend/build_how_to.cjs` from the repository root.
3. Refresh the app to review the change, then deploy the generated `frontend/index.html` through the existing deployment process.

When running `node server.js` from `frontend`, the server reads the HTML template on each request: edit it and refresh without rebuilding. Open `http://localhost:3002/` for the app or `http://localhost:3002/how-to-use.html` for the styled standalone guide. For single-file deployments, run the build command above.

The HTML file is a section template bundled into the app at build time for single-file deployments. It uses the app's shared styles and navigation. Keep existing IDs, classes and event handlers when editing text, as these connect search, section navigation, the checklist and screenshot enlargement.

Styles remain in `frontend/how-to-use.css` and the shared styles in `frontend/index.html`. Guide behavior remains in `frontend/how-to-use.js`. The build embeds the guide CSS, JavaScript and screenshots into `index.html`, preserving single-file deployment without additional requests or routes.

## Screenshots

Use readable paths such as `src="guide-images/create_an_app1.png"` in the HTML. Keep the image files in `frontend/guide-images`. The build embeds the original image bytes. Edit the image's `alt` attribute and its `figcaption` alongside the relevant step. Supported formats are PNG, JPEG and WebP.

## Previous JSON source

`frontend/how-to-use.json` is retained as a legacy reference. The build no longer reads it or regenerates the HTML from it, so your HTML edits will not be overwritten. Make future guide content changes in `frontend/how-to-use.html`.

## Verification

Run `python frontend/test_how_to.py` to check guide navigation, search, expand/collapse, checklist progress and screenshot dialogs in Chrome at desktop and mobile widths.
