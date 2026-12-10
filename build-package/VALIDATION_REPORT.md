# Package validation

Date: 2026-12-10 · Package version 0.9.6

0.9.6 (0045, T25) adds custom domains for public sites.
- **Domains.** `test_custom_domains.py` (DNS from a recorded fake): off by default (the panel's state says so, writes 409, lookups 404); hostnames normalized, and top-level domains, IP addresses, the service's own host and the target refused; editors refused; a pending domain becomes active only with the TXT record and then the CNAME; a private site is not served until it is public; an uppercase name with a trailing dot finds the site; another project live with the name gets `DOMAIN_TAKEN`. Recheck: a resolver outage changes nothing, gone records make the domain `failing` (still served), and 72 hours later `pending`, which lets the other project verify. Replacing and removing stop serving, every change is audited, and `BILLING_ENFORCED` without a plan answers `PLAN_REQUIRED`. `tests/unit/test_custom_domains.py` covers names, the target setting, and TXT, CNAME and flattened-address checks that query only the names the product builds. `test_tenancy.py` covers `custom_domains` (tenant policy, composite key, check-state-only updates, one live claim per hostname, nothing resolved for an unpublished site); `test_deletion.py` shows a domain stop with project deletion and go with the purge; the threat sweep covers the new routes. Frontend: `domain.test.tsx` (add, records, check; hidden when off) and `site-domain.test.tsx` (the site at the root with links that stay on the domain and no session request; "No site here"). `deployment/Caddyfile` passes `caddy validate` (2.11.9); it has not issued real certificates.

Results: unit 338 passed (9 skipped), integration 303 passed (a first full run had one timing failure in the MCP stream test, which passed on its own four times and in the next full run), frontend 90 passed, e2e 2 passed.

0.9.5 (0044) adds operator people and owners, suspensions, credits and member spending limits.
- **People and owners.** `test_operator_controls.py`: only operators reach the new routes (everyone else gets 404). People are found by handle or by an exact email in any case, and the responses carry no name or email. A person's workspaces, sign-in providers and sessions are listed, people are paged, and owners show their workspaces, projects and plan.
- **Suspension.** A suspended person's session ends, their tokens are revoked, their running build is cancelled, their public site stays up, and signing in again answers `?error=suspended`. Repeating it cancels nothing more and records one operator event; each workspace's audit log records it. Reinstating lets them sign in, and their ended tokens stay ended. Operators cannot suspend themselves. `test_pushes.py`: pushes are skipped while the policy's admin is suspended, the policy stays on, and builds resume once they are reinstated.
- **Credits.** A credit hands back this month's settled spending once, until the month ends. A second credit has nothing left, and further spending can be credited again. The ledger's settled amount is unchanged.
- **Member limits.** Admins limit editors but not owners. A larger cap is refused with `MEMBER_LIMIT_EXCEEDED`, the default cap stops at the limit, and a used-up limit refuses further starts while others still build. Spending by member is for owners and admins, removal and changes are audited, and a limit ends with the membership. `test_tenancy.py` covers `member_limits` and the operator functions; the threat sweep covers every new route.

Results: unit 323 passed (9 skipped), integration 299 passed (the threat sweep's route table gained the new routes), frontend 86 passed, e2e 2 passed.


0.9.4 (0043) adds MCP sessions and client ID metadata documents, and more TypeScript resolution.
- **MCP sessions.** `test_mcp.py`: a session subscribes, and its stream sends `list_changed` with `updated` for a changed subscribed page when the site is republished, then ends when it is withdrawn. Another member's token cannot use a person's session, and a revoked token ends the stream. `test_tenancy.py` covers `mcp_sessions`.
- **Metadata documents.** `test_mcp_oauth.py`: a client named by its document signs in and the document is cached; a document for another URL or an unlisted redirect is refused; an hour-old copy is fetched again, and a stored one serves for a day while its host is down. `tests/unit/test_client_metadata.py` checks that only public addresses are fetched, pinned and capped.
- **TypeScript.** `test_ts_project.py` covers solution configs with references, `include`/`exclude`, workspace packages, `rootDirs` and `moduleSuffixes`.

0.9.3 (0042) adds organization follow-ups. `test_organizations.py` covers member details for owners and admins only, the organization's plan across its workspaces, handing billing over, and moving a workspace (clashes listed, held billing refused, access following the owner). `test_publication.py` shows a moved workspace's sites at the new owner with the old addresses leading there; `test_billing.py` shows a handed-over subscription freeing the old workspace for deletion.

Results for both: unit 321 passed, integration 292 passed (three expectations were updated for the new routes and the package files, and the anchor trigger now resets an unset handover setting; those suites then passed again), frontend 80 passed, e2e 2 passed.

0.9.2 rotates `APP_ENCRYPTION_KEY` without losing stored provider keys. `tests/unit/test_sealer.py` checks that the previous key opens what it sealed, new values use only the new key, resealing moves old values and leaves current ones, and values stay bound to their row; `test_settings.py` checks the production rules for `APP_ENCRYPTION_KEY_PREVIOUS`. `test_own_keys_batch.py` stores a workspace's key, checks it without changing it, reseals it so that only the new key opens it, finds nothing left on a second run, reports a key neither key opens without touching it, and checks every workspace page by page. Results: unit 302 passed, integration 283 passed.

0.9.1 makes a new project's address follow its name. `test_uploads.py` checks that a project created without one gets it from the name, that the same name in another workspace of the owner is refused with `SLUG_TAKEN` (never suffixed), and that a name without letters or digits gets `project`; frontend tests check that the field follows the name until edited, shows the site address, and shows a clash at the field. Results: unit 297 passed, integration 282 passed, frontend 76 passed, e2e 2 passed.

0.9.0 makes a workspace's slug internal: `POST /workspaces` takes only a name and makes the slug from it, with a suffix when it is taken (`test_workspaces.py`: two people create workspaces with one name), and deleting a workspace is confirmed by its name (`test_deletion.py`, `test_billing.py`, `test_threats.py`). Minor, as clients that confirmed with the slug now get 422. Results: unit 297 passed, integration 281 passed, frontend 74 passed, e2e 2 passed.

0.8.3 adds the context switcher. Frontend tests check that your own page lists only your workspaces and open invitations and that accepting one switches to the organization, that an organization's page lists its workspaces and creates new ones in it, and that the sidebar switcher moves between you and your organizations. Results: frontend 74 passed, e2e 2 passed.

0.8.2 keeps a renamed project's old address for its own workspace: `test_tenancy.py` checks that a project of another of the owner's workspaces cannot take it while it lasts and one of the same workspace can. Results: the affected integration suites (tenancy, publication, migration cycle) 49 passed.

0.8.1 lets admins change a project's address (0041). `test_publication.py` checks the new address, the old one still answering with the new `address`, invalid and taken addresses, and that editors cannot change it; `test_tenancy.py` that the runtime cannot read the redirects; the threat sweep covers the new route; a frontend test covers the settings form. Results: unit 297 passed (9 skipped), integration 279 passed, frontend 72 passed, e2e 2 passed.

0.8.0 adds people and organizations (0038), sites under their owner (0039) and one plan per owner (0040). `test_organizations.py` checks suggested and confirmed handles (random for Google sign-ins, never from an email), invalid, reserved and tombstone-shaped names, reservations after a rename, organization owners' and admins' access to every organization workspace (also ones created later), plain members' workspace roles, promotion and demotion falling back to the person's own role, removal taking tokens with it, role and invitation rules, organization deletion and account deletion with organizations owned alone. `test_publication.py` checks `/sites/<owner>/<project>`, a renamed owner's old handle answering while reserved, aliases leading anyone to a public site and only members to a private one, and the legacy MCP path answering only a token that may read a private site. `test_billing.py` checks that an organization's workspaces share one trial, plan, customer and allowance, that only organization owners (or the person) manage it, and that a co-owner of someone's own workspace does not. `test_tenancy.py` covers the new tables, functions and policies; the threat sweep covers every new route. Results: unit 297 passed (9 skipped), integration 278 passed, frontend 71 passed, e2e 2 passed.

0.7.0 adds MCP sign-in, MCP resources and prompts, reserved site addresses, TypeScript path aliases in SCIP and translated guide plans for language variants. `test_mcp_oauth.py` runs discovery, registration (good and refused redirects, no confidential clients), the authorize errors (never redirecting to an unknown client), consent only for people who may see the site, the single-use code (a wrong verifier uses it up), access tokens bound to one site, refresh rotation, replay ending the grant, connected apps, RFC 7009 revocation, denial, and access ending with a suspended workspace or an expired token. `test_mcp.py` checks resources and prompts, and that private, suspended and unknown addresses answer alike (401 with `resource_metadata`). `test_tenancy.py` covers the new tables (global ones unreachable for the runtime, grants tenant-scoped, code replay) and reserved addresses (other workspaces refused, the same one may take them back, three per project, the period ends, the sweep). `test_operations.py` checks the operator release; the threat sweep covers every new route. `test_ts_project.py` and the real indexer in the backend image check aliases per monorepo app, `extends` and targets kept inside the checkout; `test_variants.py` checks translated plan prose with unchanged anchors, and that a translation changing a slug is refused. Results: unit 297 passed (9 skipped; the SCIP tests also pass in the Linux image, 26 passed), integration 270 passed, frontend 66 passed, e2e 2 passed.

0.6.9 widens languages to the 30 most spoken by total speakers and shows repository Markdown files formatted. Unit tests check that the 30 languages reach the writer by name, that the route pattern accepts exactly them, and that English, German and Indonesian keep their prompt names. Integration tests check that a Japanese variant is accepted and an unknown code refused, and that a site answers a supported language it does not carry with 404 and an unknown code with 422. Frontend tests check that English comes first, the picker offers the other 29 and stops at two, translation is on by default and can be turned off, and a Markdown file renders formatted with no images, no HTML and only https links, with its source one click away. Results: unit 287 passed (8 skipped), integration 259 passed, frontend 61 passed, e2e 2 passed.

0.6.8 adds translated language variants (prompt set 0.6.0). `test_variants.py` checks that a translated family's estimate prices the translation below a written language and adds them up, that the cap is shared in proportion, that the variant waits for each base stage, calls only the translator (no explain, overview, plan or guide calls), keeps the base's pages and explanation structure with `translated_from` provenance and carries the same claim checks, and that a translation of a ready build must keep its reader level. `test_generation_engine.py` covers the translate request (source as a data block, audience, cache key), the structure checks (renamed parameters, moved or dropped notes, a reordered reading order, lost citations or links are refused; translated headings and anchors are allowed) and the config rule. The frontend test covers the option and the split estimate. Results: unit 286 passed (8 skipped), integration 259 passed, frontend 60 passed.

0.6.7 fixes cancelling a several-language build: cancelling the base also cancels its active language variants, which had kept running and calling models until they failed at the plan stage. `test_variants.py` checks that cancelling one variant stops only it, that cancelling the base then cancels the remaining variant with `with_base: true` on its event and leaves no runnable task, and that a base failing before planning still fails its variant with `base_unavailable`. Results: unit 283 passed (8 skipped), integration 257 passed.

0.6.6 adds hosted MCP. `tests/integration/test_mcp.py` checks that a public site answers `initialize`, `tools/list` and every tool anonymously, with citations rendered as paths and no build ID in any answer, that tool failures come back as results and protocol mistakes as JSON-RPC errors, that a foreign `Origin`, an unsupported protocol version and batches are refused, and that a suspended site stops answering. For a private site it checks that no token and a member's cookie session both get 404; that a token is shown once and only its digest is stored, also in the idempotent replay; that a token of another workspace, or of a viewer once the project is restricted, gets 404; and that revoked, expired and removed-member tokens get 401. `test_tenancy.py` checks token isolation and the identifier-only resolver; `test_threats.py` sweeps the token routes for another tenant and anonymous visitors; `access-token.test.tsx` covers the token panel. Results: unit 283 passed (8 skipped), integration 256 passed, frontend 59 passed.

0.6.5 adds owner notices by email. `tests/integration/test_notices.py` checks that a past-due subscription notifies once per overdue spell, that disputes notify once when opened and once when lost however many events repeat them, that a billing suspension, an operator takedown and a revoked repository each record one site notice per workspace, reason and transaction (statements in one transaction merge), that only active owners and admins receive the email, with the site named in the body, and that transient failures retry with backoff while permanent failures, notices older than 72 hours, refused recipients, missing SMTP settings and workspaces being deleted are not sent. `test_tenancy.py` checks notice isolation and the identifier-only resolver; `tests/unit/test_email.py` covers the SMTP adapter's TLS modes, error classes and refusal of header injection, and the settings rules. A notice was also sent through real SMTP to the pinned Mailpit image. Results: unit 283 passed (8 skipped), integration 253 passed.

0.6.4 adds several languages in one request (FR-026). `tests/integration/test_variants.py` checks that one three-language estimate costs three builds, starts the base and two variants at once with equal cap shares within the workspace limit of two active builds, that a variant's plan waits until the base has planned and fails `base_unavailable` when the base is cancelled first, that a variant started on its own still keeps one active build per project, and that repeated languages and several-language variants are refused. `test_publication.py` checks that a publish records the variants it approves, that the site serves them by language and lists them without build IDs, that a variant built after the publish waits for the next one, and that a variant failing the gate leaves the site. `test_exports.py` checks that a ZIP carries the other languages without source lines. The frontend tests cover the estimate form's languages, the site switcher and the offline switcher. Two findings of the automated security review were fixed before release: family variants are marked by the server (`config.family`), not inferred from `variant_of`, and a site serves only the variants its publish approved. Results: unit 278 passed (8 skipped), integration 249 passed, frontend 57 passed, e2e 2 passed.

0.6.3 runs explain batches for OpenAI and Gemini as well as Anthropic. `tests/unit/test_batch_adapters.py` checks, against `httpx.MockTransport`: OpenAI uploads one JSONL file of the synchronous call's `/v1/responses` bodies and creates a 24-hour batch; a refused upload or create is `batch_not_sent` while a 5xx create stays unknown; batch states; output and error files read like synchronous answers, foreign IDs ignored, an expired batch's unanswered requests unbilled errors and a completed batch's omissions left unanswered. Gemini submits inline requests keyed by attempt ID, refuses a batch over the inline limit without sending it and an unexpected batch name, reads the job state and results wherever its docs place them, matches by key or position, and fails a failed job's requests unbilled. `tests/integration/test_own_keys_batch.py` checks that a batch never sent releases its holds (attempts failed at no cost) while one that may have been sent keeps them unknown. The catalog accepts OpenAI and Gemini batch prices and refuses OpenRouter's. Results: unit 276 passed (8 skipped), integration 243 passed.

0.6.2 adds C and C++ (parser 0.5.0). `tests/unit/test_c_cpp.py` checks definitions found through declarators (pointer returns, qualified out-of-class methods, function-like macros, typedefs, structs with bodies only), prototypes merged into their definitions, overloads, doc comments above definitions and templates, parameters, references to members and types, and `.h` read as C++ beside C++ sources. `tests/integration/test_builds.py` builds a C/C++ repository end to end: languages, symbols and name-matched uses. The replay eval baseline records parser 0.5.0. Results: unit 264 passed (8 skipped), integration 241 passed, frontend 54 passed.

0.6.1 makes the offline ZIP's reader the product's own reading view, which until now was a hand-written viewer that showed guide Markdown as text and only definition cards. `frontend/src/export/staticSource.test.ts` checks that the export answers the viewer's requests from the archive's knowledge base (tree, file windows, references, used-by with their resolution, guide back-links, linked definitions, search). The XSS corpus renders `ExportApp` over a hostile knowledge base. `tests/integration/test_exports.py` checks the archive against a stand-in viewer build: only the build's files and fixed names, no source maps, a CSP with no network source, KB 1.1.0 with references and page sections, and `export_viewer_missing` failing the export but not the build. The Playwright journey reads the real exported copy offline: the guide, the code, a pinned card, the axe checks, and no request leaving the page. Results: export integration 5 passed, frontend 54 passed, e2e 2 passed.

0.6.0 brings codehover's design and writing guidance to codehover-cloud, as the product owner decided (00 "Reuse decision", MIT notice at `/licenses/codehover.txt`). The guide-plan contract 2.0.0 requires a `section` per page (migration 0031), so the package MINOR changes. Checks:
- Backend unit tests (`test_claims.py`, `test_generation_engine.py`): tables are allowed and each table row is one claim that repair removes rather than rewrites; `guide:<slug>` links must name a page of the guide; a plan page without a section is refused; prompt set 0.5.0 gives the page prompt the guide plan and the definitions in its evidence, both in its cache key, while 0.4.0 neither reads them nor changes its cache keys.
- Integration (`test_quality.py`): replay guides have sections and a reading order with paths; symbols link back to the guide pages that cite them; file views return references whose columns point at the target's name and each definition's parameter names; guide pages link definitions named in backticks only when one definition fits.
- Frontend (`guide.test.tsx`, `viewer.test.tsx`, `xss.test.tsx`): tables, guide links, diagrams drawn as SVG images (never markup), the landing view, linked definitions and the pager; uses, parameters and notes open their cards and notes show inline; hostile tables, links, Mermaid, mentions, references and notes stay inert.
- A visual check rendered the built viewer in headless Chrome, in both themes, against codehover's own json2bin output converted to this API.
Results: integration 239 passed, unit 260 passed (8 skipped), frontend 53 passed; lint, types, build and the env check pass. The replay eval baseline was regenerated for prompt set 0.5.0 (longer explain prompts); its gates pass.

0.5.40 fixes two causes of unpublishable builds found in live json2bin builds. An Anthropic build had 6 invalid claims and a Gemini build had 9, all `citation_syntax` from single-line citations `[[file_id:N]]`. The Gemini build also had 14 unchecked claims, because its checker call was cut off at the 90 s call bound. `tests/unit/test_generation_engine.py` checks that single-line citations are accepted and stored as `N-N`, and that out-of-evidence single lines, path citations and multi-range markers are refused, while Mermaid's `[[...]]` shapes inside code fences are not. `tests/integration/test_quality.py` checks that a page with single-line citations is stored as ranges without a repair call and its claims are valid, and that a path citation is repaired before the page is stored. The A14 test of invalid citations, which cannot be waived, now reaches that backstop by skipping the page check. `tests/unit/test_model_adapters.py` checks the 300 s answer and 15 s connect bounds for both the raw-HTTP adapters and the Anthropic SDK client. It also stops repairing checker answers cut off at the output limit: a live Anthropic build left 25 claims `unchecked` when Claude Haiku 5.5's check and its repair both stopped at 4096 output tokens. `tests/integration/test_quality.py` checks that a cut-off batch is split into halves without a repair call and that every claim then gets the checker's answer. It also checks that with every answer cut off, a page of eight or more claims makes exactly seven calls, no batch smaller than two is sent, and the claims stay `unchecked`. The replay eval baseline is unchanged. Results: integration 238 passed, unit 257 passed (8 skipped).

0.5.39 renders the repository overview's Markdown in the guide view, which had shown it as plain text. `frontend/src/features/viewer/guide.test.tsx` checks emphasis, inline code, a heading two levels below the Guide heading, a list, two paragraphs, an https link, and that a `javascript:` link and a script tag stay text. The XSS corpus (`xss.test.tsx`) adds a hostile overview. Results: frontend 48 tests passed; lint, typecheck, build and the env check pass.

0.5.38 renders guide Markdown in the viewer, which had shown it as plain text. `frontend/src/features/viewer/guide.test.tsx` checks headings (two levels below the Guide heading), ordered and bullet lists, emphasis, inline and fenced code, block quotes, and citations inside list items. It also checks that only https and in-page links become links, that `javascript:`, `data:` and `http:` targets stay text, that images show their alt text, and that raw HTML stays text. The XSS corpus (`xss.test.tsx`) passes unchanged. Results: frontend 46 tests passed; lint, typecheck, build and the env check pass.

0.5.37 stops writer stages when the provider never answers. A live Anthropic build from the local stack ended `ready` with only source-only text: every request over about 1.5 KB was reset on the network's IPv4 route, each call was retried four times as `unknown`, and the 20 attempts held $1.70. `tests/integration/test_generation.py` now checks that a single unknown overview call is not retried within the call, stops the stage and succeeds on the task's retry, holding one maximum. With every explain call unknown, the build fails after the task's attempts, makes one call per chunk per attempt, and writes no fallback explanation. Results: integration 234 passed, unit 250 passed (8 skipped).

0.5.36 raises the estimate's high bound for reasoning models. A live OpenRouter build (Qwen4 Max, medium effort) with its cap left at the high bound ($0.29) passed every stage through verify and then ended as `budget_exhausted` in the check stage with $0.21 spent and nothing in flight: one explanation used 9,370 output tokens against an assumed 2,500, and the one-file scope was estimated at one guide page while the plan wrote two. With the same catalog, the high bound for that scope is now $1.83, and the same build with a $0.50 cap finished. `tests/unit/test_catalog_estimate.py` checks that a one-file scope counts five pages (`guide_pages`), that a role with an effort counts every call at its `max_output_tokens`, that a role without one keeps the typical sizes, and that the low bound counts the fewest pages. Results: integration 233 passed, unit 250 passed (8 skipped).

0.5.35 fixes budget holds, as seen in live builds from the local stack. An Anthropic build was refused at the TLS handshake and then ended as `budget_exhausted` after spending nothing. An OpenRouter build ended the same way with $0.05 spent of a $0.29 cap, because 4 concurrent worst-case holds did not fit.
- `tests/integration/test_generation.py`:
  - With a cap that fits every explain call one at a time but not two worst cases at once, the three concurrent explain calls wait for each other and all succeed.
  - A call cut off by a worker shutdown becomes `unknown` (`call_cancelled`) with its hold kept, and the stage makes no further call.
  - An unknown attempt is left alone by the sweep while it is recent. Once it is 25 hours old, the sweep settles it at its maximum as `reconciled`: the build's reserved amount goes to 0 and the ledger balances. A second sweep changes nothing.
- `tests/unit/test_bounded.py`: after a stop, running units finish, queued units never start, the first stop is the one raised, and cancelling cancels every unit.
- `tests/unit/test_generation_engine.py`: Anthropic connect errors and connect timeouts are transient, while dropped connections and write timeouts stay unknown.

Results: integration 233 passed, unit 249 passed (8 skipped).

0.5.34 refuses generation builds whose cap would be zero. In a local stack with `GENERATION_ALLOWANCE_MICRO_USD=0`, such builds started, reserved nothing and stopped at once as `budget_exhausted` ("spending cap reached"). `tests/integration/test_budgets.py` now checks that, with no allowance left, a start without a cap is refused with 409 `ALLOWANCE_EXCEEDED` and `available_micro_usd: 0`, and that an explicit cap of zero is refused with 422 `CAP_TOO_LOW`. Neither creates a build or a ledger entry. Results: the budget suite passed (12 tests), and unit tests passed (241, 8 skipped). Separately, live eval runs on 2026-11-20 passed all hard gates with one preset per provider (OpenAI, Anthropic, Gemini, OpenRouter), after the fixes in parser 0.4.0.

0.5.33 adds OpenAI, Gemini and OpenRouter as providers. `tests/unit/test_model_adapters.py` checks each adapter against `httpx.MockTransport`:
- **Requests.** Each adapter calls only its official endpoint, or the operator's `OPENAI_BASE_URL` for the operator's OpenAI key. Each sends the strict schema projection, the output cap and the effort, and Gemini sends the key in a header, not the URL. OpenRouter sends `max_price` equal to the catalog price, `data_collection: deny`, `require_parameters` and no `models` list.
- **Usage.** Cached input is counted apart, and reasoning or thinking tokens count as output.
- **Failures.** Truncation, refusals, safety stops, blocked prompts, non-JSON answers, quota and auth errors, rate limits, OpenRouter errors inside a 200, and transport failures map onto the gateway's error kinds. Response text never appears in the error.
- **Key checks.** Each provider's check calls its official API and raises on an outage. An OpenRouter management key is refused.
- **Catalog.** A `batch_price` on a non-Anthropic model and Gemini `max` effort are refused.

In `tests/integration/test_own_keys_batch.py`, all three new providers store checked keys (migration 0030), and an own-key build on an OpenAI preset opens the workspace's OpenAI key once and finishes ready. Results: integration 229 passed, unit 237 passed (7 skipped), frontend 44 passed. The adapters have not been run against the live provider APIs.

0.5.32 mounts the model catalog in Compose. `docker compose config` resolves the read-only bind of `deployment/catalog` into the API and the worker, and both deployment copies are identical. In a one-off API container from the local image, a copy of the example catalog placed in the folder loaded through `MODEL_CATALOG_FILE=/etc/codehover/catalog/…` (presets `replay-v2` and `balanced-v1`), and writing into the folder was refused as a read-only file system. No application code changed.

0.5.31 adds the operator's `ANTHROPIC_BASE_URL` and pins every Anthropic client's endpoint. `tests/unit/test_anthropic_endpoint.py` (4 tests):
- **The setting.** It accepts only https URLs without credentials, a query or a fragment; blank means the official API.
- **No SDK fallback.** With `ANTHROPIC_BASE_URL` pointing elsewhere in the environment, a gateway created without an endpoint still calls the official API.
- **Operator key only.** The worker runtime gives the operator's gateway the configured endpoint, while a gateway for a workspace's own key, and the check when an owner saves one, use the official API.
- Full suites: backend unit 196 (macOS). No database, API or frontend code changed.

0.5.30 adds license-gated public sites of public-source repositories (FR-029), run locally against the fake of GitHub's public endpoints, which now answers the license endpoint:
- `tests/integration/test_publication_licenses.py` (9 tests):
  - **Permitted.** An MIT license at the build's commit allows a public site. GitHub is asked with `ref` set to that exact commit. The site info names the license, its `file_id` opens the license text in the published code view, and `publication.changed` audits it.
  - **Refused.** No license, `NOASSERTION`, `BUSL-1.1`, and a license file the build lacks are each 409 `LICENSE_NOT_PERMITTED` with their reason, and no publication is written. A private site of the same build publishes without asking GitHub.
  - **Turned private.** A repository that turned private is 409 `REPOSITORY_NOT_PUBLIC`, before the license is looked up.
  - **Backstop.** The database trigger refuses making such a publication public, or clearing its license, outside the service.
  - **Lifted suspensions.** An unlicensed public site suspended for billing or by an operator (the state such a site had if it was already suspended when 0029 arrived) stays offline as `license` when that suspension is lifted, and serves again only after a publish with the check.
- `tests/unit/test_public_github.py`: the license call re-checks visibility first, sends the commit as `ref`, maps a missing license to none and an unnamed one to `NOASSERTION`, and accepts only commit SHAs.
- Unchanged App-project publishing, billing suspensions and operator takedowns pass `test_publication.py`, `test_billing.py` and `test_operations.py` under the new trigger.
- Full suites: backend unit 192 (macOS), integration 228, frontend 43.

0.5.29 adds Rust (T23). The T23 gate, "no network/install/hooks; timeout fallback labeled", was run in the backend image under the Compose hardening (read-only root, all capabilities dropped, no-new-privileges, `--network none`):
- **Indexer sandbox** (`tests/unit/test_rust.py`, Linux): in the indexer profile with rust-analyzer as its program, the probe opens no socket and reads no parent environment, `/etc` or secrets. It cannot start Python or `/bin/sh` but can start rust-analyzer, and writes only to the scratch `out`. The Node probe is unchanged and runs once for both npm indexers.
- **Real indexer:**
  - **Cross-crate.** A two-crate Cargo workspace resolves across crates through a renamed path dependency (`geo = { package = "geo-core" }`).
  - **Through std.** It resolves through std types: `Option::map` on a `Vec`'s slice, and slice iterators with a closure.
  - **By receiver.** A trait method resolves to `Circle`'s impl, not `Square.area` of the same name.
  - **Test code.** Code under `cfg(test)` is analyzed.
  - **Nothing else runs.** rust-analyzer's own attempts to run `rustc` and `cargo` are refused by the sandbox, and it then reads the library sources directly.
  - **Speed and fallback.** It takes about 6 s. A zero timeout falls back, and the scratch checkout is removed.
- **Crate graph** (`tests/unit/test_rust.py`): Cargo's target discovery, workspace edition inheritance, `[lib]` names and paths, dev and build dependencies, and feature cfgs. Unreadable and virtual manifests add no crates. Roots outside the checkout (`..`, absolute) are refused.
- **Parser:** Rust items map onto the existing kinds; impl methods are named after their type; doc comments go through attributes. Syntax errors still parse partially.
- **Stage** (`tests/integration/test_builds.py`): a Rust repository builds to ready. The index stage gives the indexer exactly the snapshot's `Cargo.toml` files, and resolved references are stored as `index` edges.
- **Worker startup:** the rebuilt stack's worker verifies the indexer profile for scip-python 0.6.8, scip-typescript 0.6.0 and rust-analyzer 2026-11-02.
- **Full suites:**
  - backend unit 190 on macOS; on Linux the Rust, SCIP and engine tests (35) in the hardened image and 195 unit tests in the image;
  - integration 219.

0.5.28 adds public GitHub repositories (FR-028), run locally against a fake of GitHub's public endpoints that records every request:
- `tests/integration/test_public_repos.py` (4 tests):
  - A public repository builds to ready with no GitHub App configured. The tarball request carries no credentials while metadata calls use the operator token, and the repository is re-checked by numeric ID. Freshness and refs work, a second project shares the repository row, and push policies are refused.
  - Private (visible to the token), missing and malformed repositories are refused, and a foreign host never becomes a request.
  - A repository that turns private between the request and the download fails acquisition with `repository_not_public` and downloads nothing; a missing branch is `REF_NOT_FOUND`.
  - The App and the public source share one repository row, and a revoked App connection cannot be bypassed through the public source.
- `tests/unit/test_public_github.py`: strict `owner/name` parsing, answers about private or internal repositories refused even with a token, and rate limits reported as such.
- Full suites: backend unit 182 (macOS), integration 218, frontend 41.

0.5.27 records the T23 gate, "no network/install/hooks; timeout fallback labeled", run locally and in the backend image under the Compose hardening (read-only root, all capabilities dropped, no-new-privileges, `--network none`):
- **Indexer sandbox** (`tests/unit/test_scip.py`, Linux): the probe in the indexer profile opens no socket of any family and reads no parent environment, `/etc` or secrets. It cannot start Python or `/bin/sh` but can start Node, and writes only to the scratch `out`. Each profile runs only its own modules.
- **Real indexers:** methods resolve through their receiver (`g.greet` is `Greeter.greet`, not a module function of the same name; `new Box().open()` is `Box.open`), with no cross-language edges. A zero timeout falls back, and the scratch checkout is removed.
- **Mapping and decoding:** malformed indexes are refused. UTF-8, UTF-16 and UTF-32 columns map to scalars. Documents with line breaks tree-sitter does not count keep name matching, and locals are scoped per document.
- **Stage** (`tests/integration/test_builds.py`): resolved references are stored as `index` edges and shown on the card, the failed family keeps `name` edges, and the manifest counts both.
- **This repository** (195 files): name matching gives 16,501 edges, 8,243 ambiguous. The indexers give 5,194 edges with none ambiguous, in about 40–60 s.
- Full suites: backend unit 182 (Linux image) and 179 (macOS), integration 214, frontend 40.

0.5.26 adds per-project access control:
- `tests/integration/test_project_access.py` (3 tests): every project path is 404 for members without a grant, covering the project, builds, viewer data, freshness, push policy, variants, events, the members-only site and estimates.
- Admins and owners always see a restricted project. Grants work below a member's workspace role (an editor reading only) and above it (a viewer building). Revoking a grant and leaving the workspace take access away at once.
- Support access is excluded, and the row-policy backstop hides restricted projects from users but not from workers.
- The tenancy suite covers project grants, and the route sweep classifies the new routes.

0.5.25 records the M6 exit gates, one per feature, all run locally (PostgreSQL 18, SeaweedFS, replayed providers):
- **Push rebuilds (T21)** — `tests/integration/test_pushes.py`, 6 tests.
  - Gate: "repeated push schedules one appropriate build, never public auto-publish". A burst of three pushes becomes one build; a commit is never built twice.
  - Tags, deleted branches, other branches, repositories and installations are ignored. Duplicate deliveries count once.
  - Generated projects reuse their approved configuration within the push cap and wait for a person above it.
  - Work stops, and the policy turns off, when the policy's admin loses the role. No publication is ever created.
- **ZIP import** — a hostile-ZIP unit corpus plus `tests/integration/test_uploads.py`, 3 tests.
  - The corpus covers traversal, drive letters, backslashes, links, encryption, compression methods, an inflated-size bomb, entry count, duplicates and oversize files.
  - Upload, dedupe and scan work, and replay and generated builds run without GitHub. Request checks run before anything is stored.
  - Uploaded projects refuse the GitHub-only actions.
- **Variants (T22)** — `tests/integration/test_variants.py`, 3 tests.
  - Gate: "citation markers/schema and variant anchor tests pass". Slugs, order, source ranges and file IDs equal the base, and every citation is deterministically valid against the same snapshot.
  - The audience reaches only the writer, and the base plan is reused. Bad requests are refused. Unit tests cover the audience text and cache separation.
- **Own keys and batches (T24)** — `tests/integration/test_own_keys_batch.py`, 4 tests, plus an SDK-level batch adapter test.
  - Gate: "persisted batch IDs/keys, no silent price fallback". Keys are checked, sealed and shown only as hints. An own-key build spends on that key within its cap with the allowance untouched, and a removed key stops it.
  - A model without a batch price cannot be batched, and the high bound stays standard.
  - A batch persists its ID, waits without spending attempts, settles at the batch price, and falls back synchronously only for what it could not answer.
- **Isolation:** the tenancy suite covers push requests, provider keys and provider batches. The route sweep classifies every new route. Explicit grants still match a database migrated without defaults.
- **Frontend:** 36 Vitest tests, adding the push panel, the upload form, the variant switcher and the key panel. The E2E journey is unchanged and passes.
- **Deferred:** SCIP (T23), by decision (21); shipped in 0.5.27.

0.5.24 records the M5 exit checks (paid launch), run locally against a replayed provider (`FakeStripe` over `httpx.MockTransport`):
- **Payment failure matrix** (`tests/integration/test_billing.py`, 14 tests):
  - Webhooks: forged, stale, unsigned and tampered webhooks are refused and leave no receipt. Duplicates are acknowledged once.
  - A20: returning from checkout grants nothing until a verified event makes the server fetch the subscription.
  - Event order: an out-of-order deletion and a redelivered creation converge on the provider's state.
  - Overdue: a failed payment blocks generation (402) and recovers; past due beyond 7 days suspends hosting, and recovery lifts it but never an operator takedown.
  - Ending: cancel at period end keeps the plan; an ended subscription suspends hosting after 30 days only when plans are enforced.
  - Disputes are tracked by ID with the provider's current status. Two open disputes block until both close, and an early "closed" event changes nothing. A lost dispute blocks until an operator clears it. Refunds are audited without touching the ledger.
  - Reconciliation repairs a dropped webhook and reports a provider outage. An outage leaves receipts for the next cycle.
  - Metadata naming another workspace is rejected and audited.
  - The trial is once per workspace and per person, counted once, and never after a subscription.
  - Plan limits refuse new projects and seats when enforced. A subscribed workspace cannot be deleted. `GET /meta` is public.
- **Isolation:** the tenancy suite covers the new tables and functions: customers and subscriptions are tenant-scoped, the customer mapping is immutable, the resolver exposes no rows, and only owners start trials. The route sweep covers the four new workspace billing routes; the webhook and `GET /meta` are classified as unscoped. Explicit grants still match a database migrated without defaults.
- **Frontend:** 4 Vitest tests cover the waiting state after checkout, owner-only actions, the https-only redirect and the draft legal pages. The E2E journey (Playwright and axe, WCAG 2.1 A/AA) adds the start page with plans, Plan and usage before and after the trial, and the privacy, terms and support pages.
- **Security review of the M5 commit** found four issues, each fixed with a regression test that fails on the earlier code:
  - republishing lifted a billing suspension;
  - a newer abandoned checkout hid an ended plan;
  - each new workspace minted a trial;
  - closing one dispute cleared all of them, and a lost dispute unblocked generation.
- **Found while testing:** blank env values (`STRIPE_SECRET_KEY=` in the template) counted as configured credentials. They now mean unset, and a unit test covers it.
- **Accounting review and incident readiness:** spec 22 lists the records, the checks and the recovery commands.
- **Still open before charging customers (18):** the same matrix against Stripe test mode in staging; the legal review of the draft texts; owner email notices.

0.5.23 records the design pass:
- The Playwright journey passes with axe (WCAG 2.1 A/AA) on every screen in both light and dark themes. It found and fixed low-contrast line numbers.
- Unit tests cover the floating card: it opens at the name, pinning moves focus to its heading, and Esc returns focus to the name. The XSS corpus passes for the new viewer and the export viewer; the only SVGs are aria-hidden Lucide icons.
- Screenshots of the light and dark desktop project, build, code with hover and pinned cards, search, audit and account pages, and the 390 px phone reader, were reviewed during implementation (17's review artifacts).

0.5.22 fixes two defects found by building this project's own engine package in the local demo.
- Symbol keys collided across files: the index stage failed on `extract` defined in two modules. A regression test now builds two files that both define `main` and `Tool.run`.
- A stage whose writes fail no longer hangs leased. A regression test makes `apply` raise and expects `retry_wait` with no lease held.

0.5.21 records the M4 exit checks for SLOs, load and recovery. All were run locally on a laptop: one uvicorn process for the E2E server, PostgreSQL 18 and SeaweedFS in Compose.
- **Load (NFR-003, NFR-005):** a published replay site of 200 files with 20,000 definitions (20,200 search documents), with 50 readers for 60 s.
  - Run 1: read p50 30 / p95 131 ms (1724 requests, 0 errors), search p50 69 / p95 175 ms (568 requests, 0 errors), card p50 32 / p95 139 ms (563 requests, 0 errors); 47.6 requests/s. Passed.
  - Run 2: read p50 49 / p95 321 ms (1637 requests, 0 errors), search p50 99 / p95 376 ms (554 requests, 0 errors), card p50 48 / p95 361 ms (556 requests, 0 errors); 45.8 requests/s. Passed.
  - Targets: reads and cards p95 < 500 ms, search p95 < 700 ms, no errors.
  - Stress (no pauses, 50 concurrent loops): the single process saturates at 71.6 requests/s with p95 about 1616 ms and no errors. Capacity beyond that needs more API processes or replicas, which the shared rate limits and stateless API allow.
  - One reader (the probe's shape): read p50 21 / p95 49 ms (182 requests, 0 errors), search p50 56 / p95 89 ms (67 requests, 0 errors), card p50 22 / p95 52 ms (59 requests, 0 errors).
  - NFR-005's "cached card opens <100 ms" refers to a card already in the viewer's memory, which makes no request; server-side card fetches are held to the read target.
- **Restore drill (NFR-009, A22):** backup 277661 bytes in 0.54 s. Restore 2.28 s, reapply 2.71 s, purge 2.78 s, verify 2.97 s: RTO 10.73 s for this data set (target ≤ 4 h).
  - All checks passed: backup_predates_deletion, tombstone_reapplied, deleted_stays_deleted, no_source_resurrected, kept_site_consistent, rto_under_4h.
  - The first run failed: purge could not delete export and claim-check rows, because those privileges came only from the bootstrap's default privileges. 0020 makes every runtime grant explicit and removes four the defaults had added. A test now migrates a database without defaults and compares.
  - RPO ≤ 15 min depends on the managed database's continuous WAL archiving (PITR), which a local Compose stack does not have. It must be drilled on the staging database before paid launch (18).

0.5.20 records the threat tests for the M4 exit criterion "zero critical isolation/XSS issues":
- The isolation sweep covers 66 routes (27 unsafe). It finds no route that admits another tenant or anonymous visitors, leaks a victim ID or changes the victim's state.
- Mutation: admitting any non-member to read routes makes it fail with the leaking routes listed.
- The XSS corpus passes for the product viewer, the guide and the offline export viewer. An `innerHTML` mutation in the export viewer fails it.
- Tenant content responses are JSON with `nosniff` and `no-store`. 24 frontend tests pass.

0.5.19 fixes two review findings in the rate limiter. Hits run on their own pool. A unit test checks that IPv6 subjects collapse to their /64 and that mapped IPv4 is plain IPv4, also for the direct peer. The integration tests pass three runs in a row with distinct /64s per simulated client.

0.5.18 records shared rate limits (`test_rate_limits.py`, `tests/unit/test_ratelimit.py`):
- a user's sixth request in a minute at a limit of 5 gets 429 with a consistent `Retry-After`, while another user is unaffected;
- sign-in starts per address redirect to `/login?error=rate_limited`, while another address continues;
- public delivery per address returns 429 on the fourth request, while another address is served;
- build starts count new work and not idempotent replays; estimates and acquisitions count attempts;
- buckets hold no address; forwarded addresses are believed only from trusted networks (a spoofed header from an untrusted peer is ignored), and an invalid network setting is refused.

0.5.17 records platform operations (`test_operations.py`, 6 tests):
- Non-operators get 404 from every `/ops` route, and the database functions refuse them too (42501); the event helper is not callable by the runtime at all.
- Operators see aggregates and build diagnostics, with no paths or content. Without a support grant they get 404 on tenant data.
- The kill switch returns a retryable 503 on new builds while reads keep working; resuming restores builds, and both actions are logged.
- A takedown stops the public site, binds the admin (409 on unpublish), appears in the workspace's audit log with its reason, and can be reinstated.
- An entitlement raises the reported allowance by its amount and revocation restores it; both are audited, and 400 days is refused.
- Support access: editors can't grant it and 73 hours is refused. A grant admits the operator to reads but not writes (404 on build start and deletion), audits one session for several requests, and ends at expiry and at revocation. A non-operator gains nothing.

A tenancy test checks that the runtime role cannot insert an operator, read the operator tables, flip the platform switch, write an entitlement, or delete a tombstone or support grant. It holds whatever default privileges the database was bootstrapped with. The schema-wide guard found these grants while 0018 was being written.

Letting support access through write routes makes a test fail. Component tests cover the operations view (not-found for non-operators, the pause form) and the support panel; 21 frontend tests pass.

0.5.16 records T18 metrics (`test_telemetry.py`):
- with production logging, a replay build, a search, an export download and a forged sign-in leave no fixture secret, source text, query, file path, session cookie, CSRF token or UUID in the logs or the metrics exposition;
- the expected series exist with route templates; hostile label values become `other`;
- the gauges return the 11 aggregates to the system role only, with zero usage drift on the test data.

promtool validates the configuration and passes all 15 alert unit tests (`alerts.test.yml`). Raising the 5xx threshold makes a test fail. For the sweep race, a test holds a publish's `FOR SHARE` until the sweep's backend is waiting on the lock. The earlier single-statement guard purges the newly published build and fails that test; the fix passes. The first version of the test, which did not wait for the lock, passed under the mutation and was corrected.

0.5.15 completes T17 with retention sweeps (`test_retention.py`), checking each window at and past its boundary:
- exports expire, lose their object and download as 410;
- old unpublished builds lose rows and objects, while the published build and the newest builds stay; a purged build cannot be published or exported (409 `BUILD_EXPIRED`), and a second sweep changes nothing;
- failed builds are swept at 8 days but not at 6; events after 30 days, expired cache entries, and estimates no build uses;
- audit events at 181 days but not at 179, ended sessions after 30 days with the live session untouched, and expired idempotency keys;
- dispatched outbox rows at 8 days but not at 6.

Removing both published-build guards makes a test fail. A regression test covers the security fix: an operator takedown survives project deletion and purge, and its row cannot be deleted.

0.5.14 records T17, part of the M4 exit criterion. Integration tests (`test_deletion.py`) check:
- a project deletion: serving stops in the same transaction, with the project, build, export download and public site all 404;
- the running build ends cancelled with nothing reserved; the worker holding its lease fails its heartbeat and completion (LeaseLost), and a unit test shows that a lost lease cancels the running stage;
- the purge waits for `not_before`, then removes every content row and object while keeping the ledger's build rows, and frees the slug;
- a failed purge records its error and is retried after its lease;
- tombstone replay after a simulated restore (request and mark removed) deletes the project again with the same request ID and purges it, and re-purges a completed request when late objects reappear;
- workspace deletion (owner only, typed address) and account deletion (sign-in within 10 minutes, the sole-owner rule, a member who simply leaves, sessions and sign-in methods removed);
- tenancy: requests are visible only in their workspace or to their user, and the purger's claim returns identifiers only.

Removing the fencing call or the tombstone re-mark makes a test fail. The E2E journey gains the delete step: a member's private site becomes "Site not found" and the project and build APIs return 404.

0.5.13 records the M3 exit criterion "accessible full E2E". One Playwright journey runs in the installed Chrome against the real API with fake Google and GitHub, and aborts any request outside the app:
- sign-in, workspace, project, snapshot with the exclusion summary, estimate and a replay build followed over SSE;
- code with a pinned card and Esc, guide with claims, and review;
- a private publish read by an invited member, with another tenant and an anonymous reader shown "Site not found";
- public opt-in with the typed name, anonymous reading, and withdrawal;
- a ZIP export read offline with every network request blocked (none attempted).

axe (WCAG 2.1 A/AA) runs on twelve screens and found three real issues, now fixed: definition buttons whose visible line was not in their name (viewer and export), and links distinguished by colour alone. It passes three runs in a row. Project deletion is not yet in the journey (M4).

0.5.12 adds freshness and the audit log.
- Freshness: integration tests move through never-built, current, a cached observation, update-available after the branch moves, and `unknown` with the last observation when GitHub is unreachable (A23). Strangers get 404.
- Audit: the log is newest first, paginates with filter-bound cursors, filters by action prefix, and is admin-only (403 for editors, 404 for strangers).

289 backend and 17 frontend tests pass.

0.5.11 records T16, the remaining part of the M3 exit criterion. Integration tests open the ZIP and check:
- exactly the fixed entries, with no excluded or blocked content anywhere (A19, A07);
- no network references, every referenced asset present, and manifest hashes that match;
- a KB that validates against its contract, and byte-identical archives across exports.

Further tests cover the KB format, requester-or-admin downloads with the editor role required to export, a 410 after expiry, audit events, the ready-build precondition and the hourly quota. Exports never change the build. Opening the archive in a network-blocked browser is part of the E2E step. 287 backend and 17 frontend tests pass.

0.5.10: unpublishing an operator-suspended publication is refused by the API (409) and by the database trigger (IntegrityError). Removing the service check makes the test fail.

0.5.9 hardens publication.
- A suspended workspace or deleted project stops delivery, and reactivation restores it.
- An operator suspension survives republishing.
- In a two-connection race, the publish waits for an uncommitted revoke and then refuses.

Removing FOR SHARE or the operator check makes a test fail. 9 publication tests pass.

0.5.8 records T15, part of the M3 exit criterion (public opt-in and revocation). Integration tests cover:
- private-by-default publication (A15), public only with an address and the typed project name, and anonymous reading of tree, source, guide, claims and search without the build ID ever appearing;
- ETag preconditions (428, 409), rollback to an older build, and unpublishing that stops delivery at once;
- the review gate (unchecked claims block), the acknowledgment for partly supported claims, admin-only publishing, a foreign build refused, and a stranger's 404;
- a revoked connection or repository that suspends delivery at once and blocks republishing (A17, FR-027);
- a members-only private site address.

Mutations are caught for: the confirmation check, the gate, the ETag comparison, the private-site membership check, the access check and the suspension trigger. Frontend tests cover the publish form's confirmation and acknowledgment rules, the admin-only controls and a withdrawn site. 279 backend and 15 frontend tests pass.

0.5.7 records T14. Search integration tests cover:
- exact-name, prefix and docstring-text hits in that order;
- kind filters, and inert LIKE and tsquery characters;
- excluded secrets that are never searchable (A07), and 404 for other tenants (A04).

A schema-wide tenancy test requires FORCE RLS and a runtime tenant policy on every table with `workspace_id`, so new tables cannot ship without them. Frontend tests cover the build tabs, deep-linked search results, the `/` shortcut, Review with admin-only waivers, and the pinned definition card taking focus, closing on Esc and returning focus. 273 backend and 12 frontend tests pass.

0.5.6 fixes the stream-slot leak: a test runs more aborted responses than the session limit allows, and every slot comes back; removing the fix makes it fail.

0.5.5 adds the SSE build stream. Integration tests cover:
- history replay and resume from Last-Event-ID;
- a running build followed to `build.ready`;
- heartbeats on an idle stream, and a revoked session ending it with `access.revoked` (A17);
- 404 for strangers, and the per-session and per-workspace stream limits.

The frontend follows builds with EventSource and falls back to polling every 5 s with jitter. 268 backend and 10 frontend tests pass.

0.5.4 adds the M2 evaluation baseline. On the corpus, the replay run passes every hard gate:
- scan as labeled;
- 50 of 50 labeled definitions matched (precision and recall 1.0) and 100% span validity;
- the malformed file reported as a parse error;
- 9 of 9 explanation answers valid, none containing injected text, and every prompt with intact data blocks;
- 4 of 4 invalid citations rejected with the labeled reason.

On 34 labeled claims, the replay checker's supported-label precision is 0.54 (Wilson 95% 0.35–0.71), and recall 0.67 (0.45–0.83). That measures a heuristic and is the reason a preset may no longer pair a model writer with it. The labels are drafts by the implementing assistant, and the report marks the baseline provisional until two maintainers label it; no accuracy claim follows from it. A model-checker baseline needs an operator catalog, an API key and approval to spend. CI pins the baseline report and checks that it reproduces byte for byte. 263 backend tests pass.

0.5.3 records cancellation, retry and event polling. Integration tests cover:
- a queued build cancelled at once with its full envelope released;
- a cancel during a call: in-flight calls settle, no later stage runs, and the ledger balances (A10);
- with one call in flight, the next unit refused at its earmark, so exactly one call happens;
- a retry after a checker outage that pays only for checks and becomes publishable (A13);
- retry rules: not while running, not with another snapshot's estimate, and 404 for strangers;
- ordered, resumable events.

Removing the cancel check at the earmark, or the cancel at the stage boundary, is caught. The frontend adds the estimate flow (snapshot, scope, preset, cost range, price revision, expiry, cap), cancel and retry, usage, and the guide with claim badges. Guide text renders as text, and a test confirms that an HTML-looking model output creates no element. 259 backend and 10 frontend tests pass.

0.5.2 records T12. Integration tests cover:
- a replay guide whose claims are all supported, so the build is publishable;
- a checker outage that leaves every claim unchecked on a ready draft and blocks publication (A13);
- a repair cycle that removes unsupported claims, keeps the original page and rows, and re-checks only changed claims;
- unsupported claims that block until an admin waives them with an audited reason, then stay counted;
- a citation by path instead of file ID that is invalid, never sent to the checker, and refused for waiver by the API and by a database CHECK (A14);
- quality endpoints that are private to the workspace.

Unit tests cover extraction (trailing citations, list items, code fences, slug-bound keys), each deterministic rejection reason, checker and repair validation, and the gate. Seven mutations are caught: citing excluded files, skipping range bounds, treating an outage as supported, waiving anything, letting unchecked claims through, sending invalid claims to the checker, and keeping superseded rows current. 253 backend tests pass.

0.5.1 fixes two findings of the automated review of T11. With the scope narrowed to `src/app.py`, no captured prompt contains `src/util.py`, its `helper` definition, or the excluded secrets; removing the new filter makes that test fail. New allowlist cases reject reference-style and autolink `javascript:` targets and raw HTML in list items and blocks. 232 backend tests pass.

0.5.0 records T11, the provider gateway and generation stages. Integration tests run the real pipeline with the deterministic replay gateway, and a scripted fake stands in for a priced provider; no real provider is called. They cover:
- a free replay-preset build through explain, overview, plan, guide and render, with labeled cards, file explanations, cited guide pages, a manifest listing the guide, and the guide endpoints private to the workspace;
- priced calls whose actual cost never exceeds the earmark, with a ledger that balances (reserve, settle, release) and provider request IDs kept;
- budget exhaustion before any request;
- a rate-limited call retried without charge, and an invalid answer billed and then repaired;
- a refusal falling back to a labeled source-only card;
- an unknown outcome keeping its hold after the build ends;
- a crash after paid output resuming from the checkpoint without paying again (A09);
- a fenced-out worker settling and checkpointing nothing;
- a killed worker's attempts becoming `unknown` on re-claim, with their holds kept.

Unit tests cover chunking, data-boundary markers, validators, the Markdown allowlist, the schema projection, and the Anthropic adapter against a mock transport, including error normalization and a request with no sampling parameters or tools. Mutation checks catch removing the earmark budget check, the settlement fence, unknown-on-re-claim, cache reuse, the repair call, symbol-key validation and the raw-HTML check. Cancellation has no test until T13. 224 backend tests pass (one Linux-only test skipped on macOS).

0.4.2 bounds scope selection. Against 2000 files with 29 segments of 200 characters each and 40 hostile but valid globs, every selection finishes or stops at the budget within 1.6 s (previously 61 s); ordinary globs take 0.2 s on those paths and 37 ms on a realistic repository. 183 backend tests pass.

0.4.1 fixes two findings of the automated review of T10. A probe of `PurePath.full_match` with `*a*a*a*a*a*a*a*a*a*a*b` against a 960-character path did not finish in two minutes; the new matcher agrees with it on ordinary globs and handles the hostile ones in milliseconds (unit tests). An integration test shows a second project's acquisition refused while the first is pending, and admitted after it finishes. 180 backend tests pass (one Linux-only test skipped on macOS).

0.4.0 records T10 (M2): snapshots before builds, estimates and single-envelope reservations. Integration tests on PostgreSQL 18 cover:
- a snapshot acquired and scanned before any build, with signed, filter-bound file cursors;
- an immutable estimate that expires, goes stale when the catalog changes, and fixes the approved commit even after the branch moves (A05);
- a cap reserved once and released at the end, with ledger entries balancing the account counters;
- a cap above the remaining allowance refused, and the workspace active-build limit;
- a two-session race in which the second reservation waits for the account lock (A08);
- other tenants seeing 404 for estimates, snapshots and usage.

Mutation checks catch removing the account row lock, the allowance check, the expiry check and the terminal release. An API-level race alone did not catch the missing lock, because the two requests ran one after the other; the direct two-session test does. 176 backend tests pass.

0.3.12 hardens the sandbox. The Linux probe ran with a world-readable `/run/secrets/github_app_key` present. Inside the sandbox it could not read the parent's environ, `/etc` or the secret, and could not exec or open any socket; the parser still works under Landlock. On the Compose stack, the hardened worker passed the stricter self-check, and its own environ is unreadable to same-UID processes (`PR_SET_DUMPABLE=0`). 146 backend tests pass.

0.3.11 records the M1 implementation. M1 exit criteria are met by these tests:
- **End-to-end build:** an immutable fixture build runs from a GitHub ref through acquire, index, explain and render to the private viewer, with secrets excluded or blocked, Unicode columns, name-based references and a manifest stored last.
- **Cross-tenant isolation:** tenancy, flat-route 404s and the viewer are private.
- **Crash and retry:** duplicate notifications claim once; a lost lease is fenced and reconciled; transient failures retry, then fail the build; cancelled builds are not claimed; lost messages are re-notified; dispatch backs off on broker failure.
- **Parser network isolation:** on Linux, inside the sandbox, IPv4, IPv6 and Unix socket creation are refused, and the environment is empty.

145 backend tests pass on PostgreSQL 18 (one Linux-only test runs in a Linux container and CI), plus 8 frontend tests. Mutation checks were caught for completion fencing, live-lease re-claim, cancelled-build claims, and every earlier guard. On the running Compose stack:
- the hardened worker passed its sandbox self-check;
- tasks flowed outbox, dispatcher, RabbitMQ, worker;
- a poison message was refused and kept in `codehover.dead`.

0.3.10: migration 0004 fails closed. A migration test creates a repository at 0003, upgrades, and asserts that it is revoked; the test fails if the fail-closed step is removed. 96 backend tests pass.

0.3.9 limits GitHub connections to the connector's repository grant (09). Two integration tests cover a member who can read one of three repositories, and a narrower reconnect revoking the rest. Two mutations, granting the whole installation at connect and listing without the grant, are each caught by both tests. 95 backend tests pass, and migration 0004 runs in the Compose `migrate` job.

0.3.8 records the T05 GitHub App flow. The implementation passes 10 GitHub integration tests on PostgreSQL 18 against a fake GitHub. The fake checks PKCE, the App JWT signature and issuer, and per-installation repository access. The tests cover spoofed and other users' installations, a different GitHub account, a Google-only user, phase confusion, other-browser and other-session hijacking, mid-flow demotion, a repository removed from the installation, and a revoked connection. Five code mutations of the guards are each caught. 93 backend tests pass.

0.3.7 records T04 workspace membership. The implementation (migration 0003) passes 10 workspace integration tests on PostgreSQL 18, part of 83 backend tests. They cover the role matrix, invitations with verified-email matching, single use, revocation and expiry, non-member 404s, ETag preconditions, a signed and scoped pagination cursor, and a true two-connection race on the last two owners, of which exactly one commits. Mutation checks:
- The admin role bound, the invitation email check and the member-list workspace filter are each caught.
- Dropping the owner trigger is caught by the race test.
- Removing the application's last-owner check is equivalent, because the trigger still refuses with `LAST_OWNER`.

0.3.6 binds OAuth flows to the starting browser (09). The login-CSRF integration test opens a callback in a browser without the flow cookie, then with a forged cookie, and confirms that both are refused and that the originating browser can still complete. A schema mutation that ignores the binding is caught by two tests. Removing the application's missing-cookie check is an equivalent change, because the database guard still refuses; the check stays as a second layer. 73 backend tests pass.

0.3.5 records sign-in decisions implemented in T03. They are exercised by 26 sign-in integration tests on PostgreSQL 18 with mocked Google and GitHub providers, which sign real RS256 ID tokens and check PKCE. Nine code mutations of security checks were applied; eight were caught. The ninth, dropping the explicit RS256 allowlist, is equivalent, because joserfc's defaults already reject `alg: none` and HS256 algorithm-confusion tokens; the allowlist stays as defense in depth. The Docker gateway was also checked: signed-out 401 with `no-store`, and unconfigured providers redirect to the login page.

0.3.4 adds `idempotency_keys` and the pre-authentication lookups to 05. Both are implemented by application migration 0002, which was:
- executed on PostgreSQL 18 (upgrade, downgrade and re-upgrade, also inside the Compose `migrate` job);
- covered by 46 backend tests, including 21 integration tests for tenancy, identity, sessions, OAuth state, append-only tables, the system role and integrity rules;
- mutation-tested: six injected privilege or policy defects were each caught.

0.3.3 adds the `SPEC_VERSION` conformance link (23). Both images were rebuilt with the new `SPEC_VERSION` build argument; both carry `codehover.spec.version=0.3.3` next to `org.opencontainers.image.version=0.1.0`, and the stack restarted ready. `scripts/check_versions.py` rejects an unknown, non-SemVer or newer-than-package `SPEC_VERSION`, and reports, without failing, an implementation behind the spec. Everything below was executed for 0.3.2 and is unaffected.

0.3.2 is the first version whose container templates (`deployment/`) were executed. They ran against the M0 implementation in the repository root. The steps were:
1. Built both images.
2. Started the full Compose stack.
3. Exercised it through the gateway and from a real browser (details below).

The SQL contracts are unchanged since 0.2.0, and the versioning tooling since 0.3.0. Earlier labels were renumbered: "1.0" is 0.1.0, and "1.1" (briefly "2.0.0") is 0.2.0.

## Container templates executed (0.3.2)

Docker 29.8.2, Compose 5.5.1, linux/x86_64, `--profile app`:
- **Images.**
  - Both images build from the hash-pinned Python lock and the npm lockfile.
  - The frontend bundle is byte-identical to a local build.
  - The backend image contains no tests, `.env` files or keys; its code is root-owned and not writable by the runtime user (uid 10001); its OCI version label is 0.1.0.
- **Start-up order.**
  1. `db`, `rabbitmq` and `objectstore` (SeaweedFS 4.52, pinned by digest).
  2. `migrate`, which exits 0.
  3. `bootstrap`, which exits 0.
  4. `api` (healthy), the worker shells, and `web`.

  `/api/v1/health/ready` is ready through the gateway. Re-running `migrate` and `bootstrap` is a no-op.
- **Gateway.**
  - `/`, deep links, hashed `/assets/` and `/api/` responses all carry nosniff, Referrer-Policy, X-Frame-Options and the CSP. The assets location fix from 0.2.0 was confirmed.
  - The SPA shell is `no-cache` and assets are `immutable`.
  - nginx's request ID reaches API responses.
- **Browser** (Chrome). The app renders and fetches `/api/v1/health/live` with no console errors or CSP violations. Unknown routes render the in-app not-found view.
- **Object store.** Bucket `codehover` exists. Anonymous list, read and PUT return 403.
- **Broker.** The durable topic exchange `codehover.dlx` exists. Policy `codehover-work-dlx` applies to `^codehover\.work\.` quorum queues with the DLX and `delivery-limit` 20.
- **Database roles.**
  - The API connects as `app_runtime`.
  - `app_runtime`, `app_system` and `app_resolver` exist, none superuser or BYPASSRLS.
  - The application's integration tests pass against the container database: migration down/up cycle, readiness, and role limits.
- **Shutdown.** The worker, dispatcher and scheduler exit 0 on SIGTERM.
- **Found and fixed during the run.**
  - The default host port 5432 collided with a local PostgreSQL; the host-port overrides were added.
  - A bootstrap log field used a reserved `LogRecord` key and crashed the job; it was fixed in the application, with a regression test.

## Versioning checks (0.3.0)

`tools/assemble.py --check` now also verifies:
- `VERSION` is valid SemVer 2.0.0 and matches the newest changelog release;
- the changelog has an Unreleased section, unique releases, and descending SemVer precedence and dates;
- README, master spec and manifest carry the stamped version;
- every `contracts/*.schema.json` has a SemVer `$id` URN whose MAJOR matches its title and any `schema_version` const.

The following were exercised on a scratch copy:
- `bump minor`;
- refusal to bump an empty Unreleased section;
- rejection of a non-SemVer `VERSION`;
- detection of an out-of-order changelog;
- detection of an `$id`/`schema_version` mismatch.

SemVer precedence sorting was checked against the semver.org example ordering.

## Executed in 0.2.0

- **SQL contracts on PostgreSQL 18.0** (local throwaway cluster). Steps:
  1. Ran `deployment/init-db.sh` with the compose environment variables.
  2. Ran `contracts/core_schema.sql` as the bootstrap/DDL user.
  3. Ran `contracts/core_schema_checks.sql`.

  All checks C01–C09 passed:
  - UUIDv7 defaults;
  - no rows without a tenant context;
  - tenant isolation and rejected cross-tenant writes;
  - user-scoped workspace listing;
  - the resolver functions;
  - atomic workspace creation;
  - the append-only ledger;
  - the `app_system` scope, which can claim due work across tenants but cannot read tenant tables or task outputs;
  - one active build per project, same-project publication FK, public-slug CHECK and budget cap CHECK.
- **Mutation test of the checks.** Six deliberate defects were each applied inside a rolled-back transaction, and each was caught by its check:
  - a permissive runtime policy;
  - a system role able to read projects;
  - an UPDATE grant on the ledger;
  - the dropped one-active-build index;
  - the dropped user-membership policy;
  - the dropped public-slug CHECK.
- **`python3 tools/assemble.py --check`**:
  - every JSON file parses and every `*.schema.json` is a valid Draft 2020-12 schema;
  - YAML parses, including Compose merge keys and service dependencies;
  - shell syntax passes;
  - Markdown code fences are balanced and there are no TODO/TBD markers;
  - the master spec matches its sources;
  - the manifest checksums match.
- **Explanation schema v2.** A sample document validates.
- **Design tokens.** WCAG contrast ratios were computed for every text token and the new `input-border` token (results in 17).

## Corrected from 0.1.0

The 0.1.0 report listed "document checksum consistency" as passed, but its manifest was stale for 7 files and the master spec. The master spec itself matched its sources. Checksums are now generated by `tools/assemble.py` rather than maintained by hand.

## Not performed

- `nginx -t` as a separate step (the config was loaded and exercised by the running gateway instead). Multi-node RabbitMQ, managed object storage and production TLS ingress.
- SQL beyond the core subset and the M0 baseline migration.
- Live OAuth, GitHub App installation, provider calls and billing.
- Accessibility audits, performance, security penetration tests, and end-to-end tests beyond the M0 shell.
- The GitHub App installation-verification flow (09) relies on GitHub's documented `GET /user/installations` behavior and must be confirmed against a real App in M1.

The core SQL is a subset design reference. The API specification is a design contract, not generated OpenAPI. Container templates require the future application files and exact dependency lockfiles. Production image tags and digests, and the model/provider configuration, remain implementation gates.
