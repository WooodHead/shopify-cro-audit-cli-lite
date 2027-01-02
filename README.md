# Shopify & E-Commerce CRO Audit CLI (Lite)

Two zero-dependency **Python 3** command-line tools (stdlib only — no `pip install` needed) plus a 20-check starter CSV covering core storefront CRO readiness and A/B test revenue-lift sizing.

- **Storefront CRO HTML Auditor** (`cli/cro_store_audit.py`): checks viewport meta, single `<h1>`, Add-to-Cart CTA, search field, `Product`/`Offer`/review JSON-LD, shipping & return policies, payment trust signals, image `alt`, hero `fetchpriority="high"`, and script bloat count.
- **A/B Sample Size & Revenue Lift Calculator** (`cli/ab_sample_calc.py`): two-sided z-approximation sizing sessions per variant, estimated runtime days, and monthly/annual revenue lift.
- **20-Check Starter CSV** (`sample/free-20-cro-checks.csv`): 20 high-impact checks sampled across all 9 funnel tracks.

## Quick Start

Requires Python 3.9+ with zero third-party packages.

```bash
# Audit a live storefront or local HTML fixture
python3 cli/cro_store_audit.py --url https://yourstore.com --out report.md
python3 cli/cro_store_audit.py --html-file cli/fixtures/sample-pdp-good.html

# Size an A/B test and estimate monthly revenue lift
python3 cli/ab_sample_calc.py --baseline-cvr 2.1 --mde-rel 15 --daily-sessions 1500 --aov 68

# Run unit tests
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s cli/tests -v
```

## Live Remote MCP & Web Audit Desk

Connect Shopify CRO checks directly inside Claude Code / Cursor without installing anything locally:

- **Free Remote MCP Server (no API key)**: https://mcp.windtask.com/ (`https://mcp.windtask.com/mcp`)
- **Automated SaaS Audit & Teardown Desk (TeardownDesk)**: https://audit.windtask.com/?utm_source=github&utm_medium=readme&utm_campaign=shopify_cro_cli_lite (custom `$20` competitor pack / `$100` full teardown)
- **Full Technical SEO & Email Audit Pack ($29 instant ZIP)**: https://audit.windtask.com/email-deliverability
- **MarketScope Remote MCP (2 free calls/day, no key · $19 pack / $19/mo)**: https://marketscope.windseed.app/#pricing — query 475k+ digital products across 52 stores (incl. Shopify apps/themes), 31.6k SaaS pricing pages, and 8M+ app store records.
- **Bulk Data APIs on Apify Store**: https://apify.com/windseed/digital-products-marketplace-intel · **Niche Database ($9)**: https://windseed.app/niche-database

## Partner Tools

Disclosure: links below are partner links that help fund this free open-source tool at no extra cost to you.

- [Firecrawl](https://windseed.app/go/firecrawl?surface=github&placement=readme) — turn storefront pages and sitemaps into clean Markdown/JSON for CRO and AI workflows.
- [Flare](https://windseed.app/go/flare?surface=github&placement=readme) — lightweight error tracking and alerting for shipping e-commerce and SaaS apps.
- [Mailcoach](https://windseed.app/go/mailcoach?surface=github&placement=readme) — affordable email newsletters, drips, and post-purchase campaigns.

> Informational optimization reference tooling only. Stage all theme and checkout changes before publishing live.

## License

MIT License — see [LICENSE](LICENSE).
