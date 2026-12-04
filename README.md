# open-backlink-checker

[![SpecStream DA](https://api.specstream.ai/v1/badge/authority?domain=github.com)](https://specstream.ai/tools/backlink-checker?domain=github.com)
[![SpecStream DA](https://api.specstream.ai/v1/badge/authority?domain=stripe.com)](https://specstream.ai/tools/backlink-checker?domain=stripe.com)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Bulk Domain Authority, backlinks, anchor texts and live authority badges from your terminal. One Python file and one Node.js file, zero dependencies, powered by the [SpecStream Link Graph API](https://specstream.ai/backlinks-api), which scores **223.9 million domains** from SpecStream's own web index.

Try it in two seconds with no key and no sign up:

```bash
pipx install open-backlink-checker        # or: pip install open-backlink-checker
open-backlink-checker authority github.com stripe.com notion.so --offline-sample

npx @specstream/open-backlink-checker authority github.com stripe.com --offline-sample
```

PyPI: [open-backlink-checker](https://pypi.org/project/open-backlink-checker/). npm: [@specstream/open-backlink-checker](https://www.npmjs.com/package/@specstream/open-backlink-checker). From a clone, `python3 check_authority.py` and `node check-authority.mjs` take the same commands.

```
domain                               DA         rank  source
github.com                         84.7          #19  offline-sample
stripe.com                         71.0         #265  offline-sample
notion.so                          68.6         #422  offline-sample
```

`--offline-sample` reads the bundled `sample_top_500.csv`: the top 500 domains of the open [open-web-authority-10k](https://github.com/Specstreamai/open-web-authority-10k) dataset (CC BY 4.0). Every other domain, plus backlinks, anchors and site profiles, comes live from the API.

## Add a live Domain Authority badge to your README

```markdown
[![SpecStream DA](https://api.specstream.ai/v1/badge/authority?domain=YOURDOMAIN.com)](https://specstream.ai/tools/backlink-checker?domain=YOURDOMAIN.com)
```

The badge is free, needs no key and updates itself. Generate it for any domain:

```bash
open-backlink-checker badge yourdomain.com                 # Markdown
open-backlink-checker badge yourdomain.com --format html   # HTML
open-backlink-checker badge yourdomain.com --format rst    # reStructuredText
```

## Live API in one minute

1. Sign up at [specstream.ai/workspace](https://specstream.ai/workspace): **$2 of free credit, no card**. That is 4,000 authority calls.
2. `export SPECSTREAM_API_KEY=sk_...`
3. Run:

```bash
open-backlink-checker authority stripe.com notion.so linear.app
open-backlink-checker backlinks stripe.com --limit 20
open-backlink-checker anchors stripe.com
open-backlink-checker site-intel stripe.com
open-backlink-checker bulk --csv domains.csv --out report.csv
```

Node.js 18+ has the same commands:

```bash
npx @specstream/open-backlink-checker authority stripe.com notion.so
npx @specstream/open-backlink-checker badge stripe.com --format html
```

`bulk` reads the `domain`, `url`, `website` or `site` column of any CSV (or the first column), cleans `https://www.` and paths, removes duplicates, and sends 100 domains per call. The report has `domain, known, domain_authority, global_rank, referring_domains, source`. Add `--offline-sample` to run it on the bundled top 500 with no key.

## Endpoints

| Command | Endpoint | Price |
|---|---|---|
| `authority` | `GET /v1/authority?domains=stripe.com,notion.so` | $0.50 per 1,000 calls (1 to 10 domains), $2 per 1,000 calls (11 to 100) |
| `backlinks` | `GET /v1/backlinks?target=stripe.com&limit=50` | $4 per 1,000 calls |
| `anchors` | `GET /v1/anchors?target=stripe.com&limit=50` | $3 per 1,000 calls |
| `site-intel` | `GET /v1/site-intel?domain=stripe.com` | $10 per 1,000 calls |
| `badge` | `GET /v1/badge/authority?domain=stripe.com` | Free, no key |

Base URL `https://api.specstream.ai`, header `Authorization: Bearer $SPECSTREAM_API_KEY`. Full reference: [specstream.ai/backlinks-api](https://specstream.ai/backlinks-api).

## Price next to the usual backlink APIs

| | API access | Price | Least you pay |
|---|---|---|---|
| **SpecStream** | Pay per call, every plan | $0.50 per 1,000 authority calls, $4 per 1,000 backlink calls | **$2 free credit, no card** |
| Ahrefs | API on the Enterprise plan | $1,499 a month, billed yearly | $17,988 a year |
| Semrush | SEO API units on Business | $499.92 a month billed yearly, or $599 monthly | $5,999 a year |
| DataForSEO | Backlinks API, pay as you go | From $0.02 per request plus a charge per row | $50 minimum top up |

No seats and no monthly fee. A call the index does not answer is free.

## More

* Check any domain in the browser: [specstream.ai/tools/backlink-checker](https://specstream.ai/tools/backlink-checker)
* API page and docs: [specstream.ai/backlinks-api](https://specstream.ai/backlinks-api)
* Search API, with a drop in for Google Custom Search: [specstream.ai/search-api](https://specstream.ai/search-api)
* Pricing: [specstream.ai/pricing](https://specstream.ai/pricing)
* Open dataset, 10,000 domains, CC BY 4.0: [GitHub](https://github.com/Specstreamai/open-web-authority-10k), [Hugging Face](https://huggingface.co/datasets/SpecStreamAI/open-web-authority-10k), [Kaggle](https://www.kaggle.com/datasets/specstream/open-web-authority-10k)

## Free tools and the MCP server

In the browser, no signup:

* [Domain profile, stripe.com](https://specstream.ai/data/domain/stripe.com): the public page for one domain, with its authority, referring domains, rank and top backlinks.
* [DORA subprocessor check](https://specstream.ai/tools/dora-subprocessor-check): a SaaS vendor's subprocessors with their LEIs, as Register of Information rows.
* [Google CSE migrator](https://specstream.ai/tools/google-cse-migrator): run a Custom Search query on the drop in endpoint in the browser.
* [Token tax calculator](https://specstream.ai/tools/token-tax-calculator): how many tokens a search reply puts in front of your model, and what that costs. Measured script and results: [web-search-api-benchmarks/token-tax](https://github.com/Specstreamai/web-search-api-benchmarks/tree/main/token-tax).

For agents:

* MCP server: `https://api.specstream.ai/mcp` (Streamable HTTP, Bearer key or OAuth) gives an agent the same calls. Setup for each client: [specstream.ai/docs/mcp](https://specstream.ai/docs/mcp).

## Tests

```bash
python3 -m unittest -v
```

## Related data and plans

* Link graph on the same key: [Backlinks API](https://specstream.ai/backlinks-api)
* Open samples with DOIs: [Open Web Authority 100K](https://zenodo.org/records/24798026) and [Open Web Authority 10K](https://zenodo.org/records/24770306)
* API reference, quickstarts and the MCP server: [specstream.ai/docs](https://specstream.ai/docs)
* Every request ready to run in Postman: [SpecStream API collection](https://www.postman.com/specstream-9463290/specstream/collection/b1o0cmn/specstream-api)
* Ready datasets searched in plain words: [dataset finder](https://specstream.ai/tools/dataset-finder)
* Current offers: [specstream.ai/deals](https://specstream.ai/deals)
* Monthly plans: Starter $49, Growth $199 and Scale $499, each fee paid back as API credit; Enterprise from $2,500 a month. Every new account starts with $2 of credit, no card: [specstream.ai/pricing](https://specstream.ai/pricing)

## License

MIT. The bundled sample is from open-web-authority-10k by SpecStream, CC BY 4.0.
