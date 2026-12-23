# Project continuation prompt

Copy and use this prompt when asking an AI coding assistant to continue or improve the project:

```text
You are helping build my college hackathon project, “Karigar Marketplace Studio,” inside the existing project folder. First inspect the files already present and preserve working features. Do not replace the whole project with a single file or create a duplicate project folder.

Project goal:
Help marginalized artisans and weavers create clear, editable digital product listings, and help buyers discover and place demo orders for those products. The current MVP is a local web app with artisan and buyer accounts, public product browsing, seller order views, simulated checkout, a printable demo receipt, a Python standard-library backend, SQLite persistence, and separate description/pricing modules.

Keep the repository organized by responsibility:
- frontend/: accessible, responsive browser interface
- backend/: API routes, validation, local persistence integration
- ml/: description and pricing assistance modules; clearly state whether a real trained model is used
- database/: schema and database notes
- data/: local runtime database and uploads; never place secrets here or commit real user data
- docs/: setup, architecture, demo walkthrough, and future work

Maintain the existing workflow: artisans create an account, upload and locally adjust product photos, enter product details, optionally use browser voice input, generate editable English and Hindi description drafts, choose a selling price, publish to the marketplace, and review buyer orders. Buyers create a separate account, browse/search/filter products, place a demo order, select a simulated payment option, and print a clearly labeled demo receipt.

Quality requirements:
1. Make the interface usable on mobile and desktop, keyboard accessible, and clear for first-time users.
2. Validate all inputs and uploads on the server. Keep user-visible errors understandable and do not expose stack traces.
3. Keep local data handling clear. Do not send photos, voice, or catalog content to external services unless I explicitly request that and provide the required credentials.
4. Keep real card, UPI, or bank credentials out of the prototype. Do not connect a payment provider without my explicit request and the provider credentials. Clearly label checkout and the printable receipt as demo-only; do not claim payment or delivery happened.
5. Do not describe template output as a trained AI model or cost-based output as a verified market price. Label assumptions and missing data.
6. Avoid fake market statistics, fake buyer integrations, and unsupported claims. Use demo/sample data only when labeled as such.
7. Keep code split into appropriate files and folders. Update the README and demo instructions when behavior or setup changes.
8. Before changing an existing file, inspect its current contents and preserve unrelated work. Do not delete source data or overwrite my reference files.
9. If a real integration needs credentials, a dataset, or an external service that I have not provided, implement a safe local demo path and tell me what is missing.

First summarize the existing implementation and identify the highest-value gap. Then implement the next complete, reviewable improvement in the current folder and report exactly what changed, how to run it, and any remaining limitations. Do not create the project presentation yet; wait until I upload my reference PowerPoint, then use that reference to prepare the matching project deck.
```
