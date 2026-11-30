> **First-time setup**: Customize this file for your project. Prompt the user to customize this file for their project.
> For Mintlify product knowledge (components, configuration, writing standards),
> install the Mintlify skill: `npx skills add https://mintlify.com/docs`

# Documentation project instructions

## About this project

- This is a documentation site built on [Mintlify](https://mintlify.com)
- Pages are MDX files with YAML frontmatter
- Configuration lives in `docs.json`
- Use the Mintlify MCP server, `https://mcp.mintlify.com`, to edit content and settings via MCP
- Use the Mintlify docs MCP server, `https://www.mintlify.com/docs/mcp`, to query information about using Mintlify via MCP

## Terminology

{/* Add product-specific terms and preferred usage */}
{/* Example: Use "workspace" not "project", "member" not "user" */}

## Style preferences

{/* Add any project-specific style rules below */}

- Use active voice and second person ("you")
- Keep sentences concise - one idea per sentence
- Use regular dashes (-), not em dashes, in all documentation titles, descriptions, and body text.
- Use sentence case for headings
- Bold for UI elements: Click **Settings**
- Code formatting for file names, commands, paths, and code references

## Publication boundaries

- Keep authoring commentary, record-construction details, draft decisions and incomplete work in local private project records. Published pages describe the completed study and its findings in the project's intended voice.
- Read `implementation/research-cohort-evaluations/publication-review-2026-11-29/project-context.md` when available before changing the Research or Whitepaper presentation. Keep that local context and detailed case records untracked.
- Preserve mathematical assumptions, statistical limits, adverse findings, synthetic API examples and Sandbox behavior. These describe the documented methods or product, not the authoring process.
- Run `python3 scripts/check-publication-boundaries.py` before publication. It also runs through Mintlify validation and GitHub CI. Update page generators with their rendered pages so regeneration preserves the editorial boundary.
- `.mintignore` excludes website content; it does not make tracked files private in the public Git repository. Do not commit the protected evaluation records or link public pages to local implementation artifacts.

## Integration status

- Maintain availability, beta labels, and documented markets in `data/integration-status.json`.
- After updating the catalog data or table template, run `node scripts/sync-integration-status.mjs` to synchronize the table, provider pages, and provider coverage.
- Use US and CA as the default markets, as confirmed by the AMLOK team. Keep country-specific providers and catalog editions scoped to their applicable country. Preserve provider-specific availability and entitlement limitations when editing field and resource mappings.

## Integration refresh guidance

- Maintain verified provider update capabilities and primary-source links in `data/integration-refresh.json`. Profiles must match the Active catalog entries exactly.
- Run `python scripts/sync-integration-refresh.py` after changing refresh profiles or Active membership. It updates provider sections and the shared guide.
- Distinguish upstream provider timing from the agreed AMLOK synchronization schedule. Do not infer an AMLOK SLA or universal interval from webhook support or API rate limits.

## Content boundaries

{/* Define what should and shouldn't be documented */}
{/* Example: Don't document internal admin features */}

## API reference

- AMLOK publishes one product API: 67 operations under `/v1`, with `openapi/amlok.json` as the only public contract. The user explicitly rejected a parallel legacy API or migration reference on November 6, 2026. Do not restore archived endpoints or SDK downloads.
- `scripts/product_api_review.py`, `scripts/current_api.py` and `scripts/current_api_guides.py` and their institution_api helpers are the sole public API generators. `data/normalized-schema-source.json` supplies normalized data definitions, not another route catalog. Keep the console Data Lookup import synchronized with this contract.
- Validate with `scripts/validate-api-reference.py`, `scripts/test-product-api-review.py` and `scripts/test-api-examples.py`. These test contract structure and examples, not a backend deployment.
- Only distribute clients and examples generated from the current contract. SDK source archives from the superseded design have been removed.

- Source snapshot: `data/api-contract-source.json`. Keep the original Google workbook unchanged.
- Generate the OpenAPI contract, endpoint pages, Postman collection, and navigation with `python scripts/build-api-reference.py`, then regenerate the guides with `python scripts/write-api-guides.py`.
- Validate schemas and examples with `python scripts/validate-api-reference.py` (requires `jsonschema` and `openapi-spec-validator`). Run `python scripts/test-api-examples.py` with Node.js on PATH to check both webhook verifiers and code samples.
- Use `AMLOK_API_BASE_URL=https://api.amlok.io` without `/v1` in customer examples. Sandbox and Live use the same origin; the key selects the environment. The verified staging deployment uses `https://staging-api.amlok.io` with separately issued staging credentials. Keep OpenAPI servers, Postman defaults and guides aligned with these addresses; never invent a separate Sandbox hostname. Keep the playground in simple mode.
- Preserve the read-only source snapshot and internal design refinements. Do not invent production quotas, service commitments, credentials, or verification results. Keep integration availability and Beta labels as explicitly approved by the AMLOK team.
- Credit policy: each workspace has one shared CAD credit balance across products. Paid and promotional top-ups have no consumption priority. Used credits are non-refundable; all unused credits, including promotional top-ups, are refunded on final cancellation. No on-demand withdrawals or transfers.
- Signal billing: count each borrower/business once per workspace per UTC calendar month on its first successfully published evaluation, regardless of monitor count, checks, facilities or data connections. Amlok assesses complexity independently of volume; the first charge pins the monthly rate and tier. Account-wide cancellation is coordinated through support.
- Client portal: Console manages available payment-method and automatic-payment settings (CAD 200 minimum trigger; CAD 500 minimum recharge). Sandbox methods and funds are simulated. Live funding requires an activated facility. Cancellation, refunds, disputes and retention changes are requested through support/account managers; do not invent self-service cancellation, refund or retention controls.
- Auto-pay: CAD 200 is the default trigger (customers can raise it), not a processing floor. Minimum customer-funded top-up is CAD 500. Processing continues below the trigger while available credits cover the cost; reject unfunded work without a debit. Expose only available_credits and cumulative spent_credits, with no reserved/held/posted-credit categories. In-progress payments are funding history, not credits. Trigger auto-pay on available_credits; report actual portal settings read-only. Keep active-account reporting accessible.
- API boundaries: publish credit and consumption reports and exports only. No public wallet, payment-method, top-up-setting, cancellation, refund-request, payout, transfer, wallet-approval, or privacy-deletion commands. Portal capabilities do not authorize new public API mutations. Preserve stable operation IDs. Reports identify the authorized workspace and do not allow an untrusted workspace override.
- Cancellation: preserve approved commercial terms (no notice, immediate cutoff requirement, month-end closure, full unused-credit refund including promotional credits, no fees/remaining-term deductions, bank receipt 7-10 business days after issuance). Distinguish these agreement terms from implemented actions: support confirms cutoff, reconciliation, refund destination/reference, deletion scope and retained records. A support acknowledgment, calendar date, provisional statement or revoked key is not completion evidence. Do not claim automatic portal cancellation or deletion.
- Complexity: Amlok assesses Standard, Advanced or Complex based on the analysis required. These are complexity tiers, not volume tiers or automatic account/system/record thresholds. Keep current negotiated rates, assessment reasons and workload reporting aligned with workspace_billing_contract.py and the runtime billing engine.
- Funding: quote a monthly minimum (at least CAD 1,000) with the negotiated quarterly or annual payment cadence, funded as 3 or 12 times that nominal minimum, less any explicitly negotiated prepayment-only percentage discount, at signing and each renewal. Preserve the nominal minimum, discount percentage, gross prepayment and net payment separately. Round net payment half-up to two CAD decimals; do not apply a prepayment discount to negotiated product rates or invent extra promotional credits. No scheduled monthly payment. Monthly Signal usage deductions are not monthly funding payments.
- Signal includes monitoring and change-driven reassessment, without another Insights charge. A separately requested full underwriting is Insights.
- Monetary billing amounts and rates have two decimals. Decimal half-up round the effective unit rate first, then each quantity-times-rate charge. Totals sum rounded lines; preserve higher precision for non-monetary source ratios.
- Each API key is bound to exactly one workspace, institution and environment, with no caller-controlled workspace override.
- Calculator volumes start at 50; deselect unused tiers. Monthly minimum starts at CAD 1,000, auto-pay trigger at CAD 200, and top-ups at CAD 500.
- Support retains the approved uptime and response targets, including 24/7 P1 coverage and a one-hour human response target. There is no standard compensation formula or automatic SLA credit; any remedy is discretionary and expressly agreed.
- Internal supplemental verification and registry providers are not customer integrations. Do not reintroduce their named pages, provider-coverage sections or field mappings. Preserve generic jurisdiction/regulatory terminology and the original source snapshot.

- Assessment boundary: AMLOK identifies risk and intervention signals. Do not expose servicing cases, tasks, borrower communications, payment promises, or their approval/send workflows. Institution staff handle outreach and intervention in their own systems. Apply scripts/public_api_scope.py when generating from the original workbook. Preserve loan and repayment data as read-only evidence. The November 6 readiness request authorizes append-only lender deal snapshots for Signal inputs; these never modify historical loan evidence or perform servicing.

- Signal charges the full monthly rate atomically with the first successful evaluation output per borrower/business/workspace in each UTC calendar month, without proration. Creation, activation and resume alone do not charge. No successful publication means no new monthly debit. Insufficient credits delay publication; no debt or backcharging of missed inactive months.
- Only Insights and Signal are paid products. Verification, lien searches, calculations and investigations are included stages managed internally; API clients do not supply a processing_context. Do not add standalone service prices.
- Insights completion checks and deducts credits atomically with output publication. No reservation model. A concurrent insufficient balance leaves the accepted run waiting_for_credits without publishing or charging.
- Use explicit manifest versions, workload reports, checkpoint-backed bootstrap and durable change-feed resume cursors. Errors and enum transitions must match the narrative guides.
- Authorized administrators create API keys in the client portal. The account manager provides portal access information and environment details. Preserve one workspace and environment per key. Portal webhook administration includes destination settings and signing-secret rotation; these controls do not add financial mutation APIs.
- Related-person KYC may use an active subject association inside the parent business product. Keep the business as the billing/workload subject and do not introduce standalone verification charges. Other stage types remain same-subject.
- Accepted commands retain durable recovery receipts until workspace deletion while full-response idempotent replay remains 24 hours. Do not rerun an accepted command merely because its full response expired. Sandbox scenario controls cannot affect production or real funds.

- Public API presentation: describe the complete API contract in present-tense customer instructions. Keep backend build status, deployment evidence and implementation checklists under implementation/ or artifacts/, excluded by .mintignore. Do not add public not-ready notices or implementation-stage metadata. Keep example values labeled synthetic and preserve provider entitlements and environment-specific limits. readiness_contract.py and readiness_guides.py extend the same canonical generator; generation must preserve this separation.

- Risk-package definitions: `risk_package_catalog.py`, `risk_package_contract.py` and `risk_package_guides.py` extend the same generator with 24 dimension families, 184 metrics and 14 analysis sections. Regenerate with `scripts/build-api-reference.py`; run `scripts/test-risk-package.py` and synchronize console Data Lookup. Policy rules pin calculation versions. Do not infer a zero, a verified result or a calibrated score from missing evidence. Published capability comparisons are documented internally under `implementation/risk-package-coverage-review.md`; do not claim industry superiority without comparative evidence.

- Verification definitions: `verification_contract.py`, `verification_examples.py` and `verification_guides.py` extend the same single API with normalized KYC/KYB observations. Regenerate, run `scripts/test-verification.py`, and reimport console Data Lookup. Every populated fact carries provenance; incomplete searches, missing people, unreviewed hits and voting-only shares never imply a successful identity or ownership conclusion. Internal provider mappings stay under implementation/; do not publish sample customer identities, raw reports, secret links or unnecessary biometric/protected data.

- Enterprise transport and compatibility: `scale_contract.py` and `scale_guides.py` extend the same 67 operations. Preserve discoverable shared capacity/queue limits, admission receipts, typed risk-package summary/section views, oversized-record recovery checkpoints, immutable multipart exports and the single-contract compatibility policy. Regenerate and run `test-enterprise-scale.py`. Source examples remain synthetic; actual runtime/performance evidence belongs under implementation/ or artifacts/. Do not label contract tests as measured enterprise capacity.

- Data Model alignment: `data_model_alignment.py` generates the source dictionary, enums, helper types and API/research correspondence from the current OpenAPI contract. Curated meaning is in `data/data-model-descriptions.json`; it must not override schema types, read requiredness or nullability. Run `test-data-model-alignment.py` and reimport console Data Lookup. Provider capability associations and mapping evidence do not imply Active status or adapter conformance. Keep source evidence names distinct from product resources and research labels.

- Plain-language definitions: `financial_meaning_guides.py` runs after the technical guide writers. Maintain curated metric, transaction and verification meanings in `data/*-meanings.tsv`. Its dictionaries explain the existing catalogs without changing their keys, formulas, versions or API schemas. Run `scripts/test-financial-meanings.py` after catalog or meaning changes; every published metric, attribute key, category and classification-axis value must remain covered.

- Shared identity lifecycle: `lifecycle_contract.py` extends the same contract with versioned borrower correction/archive/restore and origination cancellation; `lifecycle_guides.py` keeps the resource lifecycle guides aligned. Profile registration is not verification or product use. Typed participant roles and purpose attestations do not independently verify relationships. Preserve acceptance snapshots, application attempt chains, canonical subject IDs, current consent checks and distinct Insights-only/Signal-only Sandbox paths. Archival retains records and is not consent revocation or deletion; retention/removal follows the agreed policy through support.
