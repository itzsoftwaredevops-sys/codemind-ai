# CODEMIND AI — Candidate File Manifest (`CANDIDATE_MANIFEST.md`)

- **Branch:** `feat/codemind-ui-functional-parity`
- **Base Commit SHA:** `ec774bd972d32f1da3b472964636da5828e69eaa` (`main`)
- **Previous Milestone Commit:** `9f04253d1ce1c9cf3a9c89cc23d67468db543e91`
- **Modified Tracked Files:** `63` (`63` in manifest table)
- **Added New Files:** `36` (`35` excl. this manifest)
- **Total Changed Files (incl. this manifest):** `99`
- **Total Verified Manifest Entries (excl. this manifest):** `98`
- **Previous Aggregate Manifest SHA-256 (working-tree bytes at `9f04253`):** `fa89945413e1399fe17beb65ee24c1907ba5a84656a8c534bcc822bf7ec9b505`
- **Corrected Aggregate Manifest SHA-256 (canonical Git blob bytes):** `c30d8ae7106b58bff52090947f7407e991abcdde6c2ae52dca800c284954cc1c`

> **Aggregation Algorithm & Ordering:**
> - **Canonical byte source:** Staged/committed Git index blob bytes (`git cat-file -p :<path>` / `git show HEAD:<path>`), ensuring identical LF-normalized text digests and exact binary digests across Windows, Linux, and macOS regardless of `core.autocrlf`.
> - **Ordering:** Lexicographical ascending sort by repository-relative POSIX path (`UTF-8` byte/code-point order).
> - **Entry format:** `<lowercase_hex_sha256><two_spaces><posix_path>\n`.
> - **Aggregate digest:** `SHA-256` over the UTF-8 concatenation of all `98` sorted lines. `docs/ux/CANDIDATE_MANIFEST.md` is intentionally excluded from its own table and aggregate digest to prevent circular self-hashing.
> - **Exclusions verified:** Zero `.env`, credentials, tokens, local databases, uploads, screenshots, traces, build directories, or `tmp/ux-evidence/` artifacts are included.

| Path | State | Bytes | SHA-256 |
| :--- | :---: | ---: | :--- |
| `CODEMIND_ARCHITECTURE.md` | MODIFIED | 6664 | `aab0fee17d0fee69d601b59d792364b689e5ca9e8bf4e38a07204895de17d861` |
| `CODEMIND_CHANGELOG.md` | MODIFIED | 23406 | `a71a5c3f7c119fa03a7f6b73732408671d9b267a39b17d137ca70a6d52b85e96` |
| `CODEMIND_KNOWN_ISSUES.md` | MODIFIED | 6597 | `00431f4daae17accb6bf6dca6bd3845874a1b8a5dcf302b22213a9e7aacdf748` |
| `CODEMIND_RESEARCH_LOG.md` | MODIFIED | 6138 | `ab29274c470bb02322d2fd618fda6eb67c51e4b6b0dec1371dfadcb7482b13d5` |
| `CODEMIND_ROADMAP.md` | MODIFIED | 12025 | `0ce4a6f6e2cdfebcd09b40cdd6cd55655b9ac18007b266b1a8783b070414a5ce` |
| `CODEMIND_TEST_REPORT.md` | MODIFIED | 12826 | `8d06e3658d3ec3f0278003eccf4004eb5a0958ab90033945697a90881504f606` |
| `apps/api/src/codemind_api/routers/health.py` | MODIFIED | 3738 | `c70b369964bf201de2c5be2fb363dcbe32c668f5ad54f57f37069195d2abd32e` |
| `apps/api/src/codemind_api/routers/workspaces.py` | MODIFIED | 5091 | `4514cc4659dc5a0e2c7763442839a2d474d665f0fb4631468905b6183e5581e6` |
| `apps/api/src/codemind_api/schemas/workspace.py` | MODIFIED | 2961 | `6cffe0c1467bbc18a89dd932e31533ba32a15f0aac819e4aae22129930e860f8` |
| `apps/api/src/codemind_api/services/reporting_service.py` | MODIFIED | 17901 | `6207e253909f57d41c8e95a7ce7be2d62b0d92aa5113e2fcb8a037f4cb65b485` |
| `apps/api/src/codemind_api/services/workspace_service.py` | MODIFIED | 19226 | `8b2de56198dbfca25104fdb8873ef5e2b59215c13dd81b2842d84c9f348bafe6` |
| `apps/web/package.json` | MODIFIED | 1016 | `46703d21fa80555991ccadbcdb49338b083e3ae94022d1fb7af380bd603258b7` |
| `apps/web/public/brand/apple-touch-icon.png` | ADDED | 26037 | `5625376a3eba2fb241afc0628f67800e16d49d9fd706d239db3e1be7b468b767` |
| `apps/web/public/brand/cover-banner.webp` | ADDED | 24950 | `df603eb85f3afaf3eaf38894b87575f84599c26d97f05d9714a9d127e1a2bc49` |
| `apps/web/public/brand/icon-16.png` | ADDED | 962 | `c6ad1756ad7a5903e60d26463cc8d8592793e33f098de11a5e2b35b2ea6eb604` |
| `apps/web/public/brand/icon-192.png` | ADDED | 29149 | `48e42b6e7484d3ead02151698b42939423af996dbb8c7e4ab609dcf44599daf5` |
| `apps/web/public/brand/icon-32.png` | ADDED | 2139 | `5aa21a0c14f1b91f286b1ab7b51e55567a770516806961733713c5bc85f72720` |
| `apps/web/public/brand/icon-48.png` | ADDED | 3596 | `035da4f90b6242f4bd10d7719fde3ceab19ef6ed9d8fb9e046f74e58844ea16b` |
| `apps/web/public/brand/icon.webp` | ADDED | 29726 | `ab601d4e9fdf3c79dd093920ed421427cae39e5395b9417203f31821119e809d` |
| `apps/web/public/brand/logo.webp` | ADDED | 19006 | `9ff953f1385cbcb7c3545c45d9fd43cd3c8dae2c4c45612c4031012d7f12985b` |
| `apps/web/public/brand/originals/CODEMIND AI Cover Banner.webp` | ADDED | 24950 | `df603eb85f3afaf3eaf38894b87575f84599c26d97f05d9714a9d127e1a2bc49` |
| `apps/web/public/brand/originals/CODEMIND AI Icon.webp` | ADDED | 29726 | `ab601d4e9fdf3c79dd093920ed421427cae39e5395b9417203f31821119e809d` |
| `apps/web/public/brand/originals/CODEMIND AI Logo.webp` | ADDED | 19006 | `9ff953f1385cbcb7c3545c45d9fd43cd3c8dae2c4c45612c4031012d7f12985b` |
| `apps/web/public/favicon.ico` | ADDED | 6751 | `ad76bb208be59ea5bbd26f2f8b3541c993a05224f860ede994644ed865cf8f49` |
| `apps/web/src/app/analysis/[runId]/api/page.tsx` | MODIFIED | 9514 | `1c8f6110d6f8ee8c82f191dc5b31bc8730e90a02498112eeb3b4b97c2c4ca43f` |
| `apps/web/src/app/analysis/[runId]/architecture/page.tsx` | MODIFIED | 20435 | `bfca7d3654eddbeb74e9ad8d05ed7005d6160d415151d7e1bd4cd54fcb072201` |
| `apps/web/src/app/analysis/[runId]/copilot/page.tsx` | MODIFIED | 16723 | `fbd63e850d230e5ad12cfbe22809e62be7c592a65401510bbf44e82ad688fa19` |
| `apps/web/src/app/analysis/[runId]/database/page.tsx` | MODIFIED | 11786 | `edaa168bef2c2fc1cc28e47b7faeebbf8f966dd488f85f79e9cf653d8caf2e27` |
| `apps/web/src/app/analysis/[runId]/dependencies/page.tsx` | MODIFIED | 13088 | `acb30df0e5c53090936666545a8f66849edef2688b2744f6ab32fff7370328ed` |
| `apps/web/src/app/analysis/[runId]/quality/page.tsx` | MODIFIED | 11951 | `f866a7a8078cfb49f78e8694e9d3f0e2018bcf9be4e6a786ca03af8d07fb0bd9` |
| `apps/web/src/app/analysis/[runId]/recommendations/page.tsx` | MODIFIED | 23702 | `cd1aace540d71087ea3f198e3767a5748329a935dcebf05b81cac0882c65bb4f` |
| `apps/web/src/app/analysis/[runId]/reports/page.tsx` | MODIFIED | 9785 | `f149757fc4511b320736c33e81252c876b5ad787d05b00f3710258d0d5ba20a2` |
| `apps/web/src/app/analysis/[runId]/security/page.tsx` | MODIFIED | 13595 | `60a98a9ccedde71a203be119d92b1cff5e9a78b6eb84e4223c96418dac4deef0` |
| `apps/web/src/app/analysis/[runId]/technical-debt/page.tsx` | MODIFIED | 7100 | `00a88dbe58a6558204802fb939a080c5d882ee57d1dc77a04323562b8d563627` |
| `apps/web/src/app/api-intelligence/page.tsx` | MODIFIED | 673 | `b622d009a159cb5d80c06797357b516f3721d9801c0d91e27a1ce1bfdd3d4675` |
| `apps/web/src/app/architecture/page.tsx` | MODIFIED | 674 | `a68c4e2b1085fb07ff6f6f593025be13eca483c93900889a091e58115df32591` |
| `apps/web/src/app/copilot/page.tsx` | MODIFIED | 652 | `9a5f5c3463dfd72d5fa5cbc326f64d13014e24ad1b60c4869fc429e650c4658a` |
| `apps/web/src/app/dashboard/page.tsx` | MODIFIED | 13771 | `fe0b20ac6b3658c30249c62ca8d20ffb5978939647b5ce9654d6f217f318363b` |
| `apps/web/src/app/database-schema/page.tsx` | MODIFIED | 677 | `94193bac54dcfc3b6ae2d6806bcc0ddffee8dbb68867a2c485d9755e36e0c72b` |
| `apps/web/src/app/dependencies/page.tsx` | MODIFIED | 675 | `85db55a49b86d2219fc751393e8ed3a4508de277079cf98bd52a8cb9fa9dcb03` |
| `apps/web/src/app/explorer/page.tsx` | MODIFIED | 699 | `7110fc786c91cfe585057343ec9ab1a1ba1523f8ee0415316f228e49cf2ac0dd` |
| `apps/web/src/app/forgot-password/page.tsx` | MODIFIED | 3957 | `3a9118834af80d3ffe8fc3271aea09746de6472a65b29894d774a8ae8d062cde` |
| `apps/web/src/app/globals.css` | MODIFIED | 2793 | `41d1b912900a4c94998f9350e6dcbaae8fa61ff8bb4fa130c176f22105d024dc` |
| `apps/web/src/app/layout.tsx` | MODIFIED | 2560 | `722801bd3c3e4ed035efff677a8360217f10c38a05e0a161abb8d24d0fd6de14` |
| `apps/web/src/app/login/page.tsx` | MODIFIED | 3381 | `05e566ec2dd1d7791c677ef1e16294a0363037582bba25742864f00dd758b31d` |
| `apps/web/src/app/modules/[slug]/page.tsx` | MODIFIED | 1430 | `50f4901aac8c4ac4c9fa3a2ad6fb7fc5a6053b92df78a909f01032480f60c8f2` |
| `apps/web/src/app/not-found.tsx` | ADDED | 1480 | `79850954499ade4b2ee88583f7c621e1b46b1516ffe440fb7d06a2f552e26339` |
| `apps/web/src/app/page.tsx` | MODIFIED | 18612 | `61d40621aa2d60b0d4404aa33c55112a720338165fc9665a780bf707b084e40b` |
| `apps/web/src/app/projects/[projectId]/compare/page.tsx` | MODIFIED | 11929 | `104a67a726fba0bdada0c8c9ae77e637a72ec40b335ac1813614d7065a64f2de` |
| `apps/web/src/app/projects/[projectId]/page.tsx` | MODIFIED | 31738 | `2d5291a2595a3757e096dcbecd5585ced69192e2b578000fea5f7b5b8045f41f` |
| `apps/web/src/app/projects/page.tsx` | MODIFIED | 621 | `b5fc5c5cc6c81a4ad89cfff261f1535b3b5937058d5a4582e2ef0cf22c0b6a4a` |
| `apps/web/src/app/quality/page.tsx` | MODIFIED | 665 | `2eac9d5a24b4bd9153919f60441d9429fb1f94d8652d2d5da148d228f4bafe0e` |
| `apps/web/src/app/recommendations/page.tsx` | MODIFIED | 688 | `917eba3569a9bcc7d53d57eb676ecb9c9791b7c4df8ab041f6361d21b8166574` |
| `apps/web/src/app/register/page.tsx` | MODIFIED | 6199 | `51bca823b3acec217a8e72abb73d1216c3d0a35e56fe02a38955040f6462027d` |
| `apps/web/src/app/reports/page.tsx` | MODIFIED | 649 | `5f86ecd95571839eec5c5ddf9d6c5ee0947e5681e9f6b35533c0e63a65c00386` |
| `apps/web/src/app/repositories/[repoId]/page.tsx` | MODIFIED | 22083 | `80b2b9a40a9c1ecae6bb686c9854583b440dc69f83ec0df0390d8bc325ca8b06` |
| `apps/web/src/app/security/page.tsx` | MODIFIED | 667 | `513c265259c1432b6ecd1c615d707705b1c7b43f4ba4e480a134db7957c7b131` |
| `apps/web/src/app/settings/page.tsx` | MODIFIED | 9989 | `e77060c17c0a33b965a08a49d4bfe5c826cd20611f756641c50985ef84785760` |
| `apps/web/src/app/technical-debt/page.tsx` | MODIFIED | 685 | `b5cc987853471d859e97dd5a3541a06fde79ca1ad34a6b5beaa8c184179f6e77` |
| `apps/web/src/app/verify-email/page.tsx` | MODIFIED | 2455 | `efbaade9d8880b4c37aef6e0fb1453d063f47c51d6bf8128c52f028db05c749a` |
| `apps/web/src/app/workspaces/[workspaceId]/page.tsx` | MODIFIED | 27969 | `57605e8e53dfa4f8869fed6a0d26c5a1b7c2189c26cf4dd579e082f85fb39556` |
| `apps/web/src/app/workspaces/page.tsx` | MODIFIED | 6065 | `dd67ccca67fb94045dab07ac2cb4f3475b729e11162a275dfc8c89ef4616b94b` |
| `apps/web/src/components/app-shell.tsx` | MODIFIED | 15119 | `6e20c4e19ec220927caa89d7bdca026fa2639a4ea6d804d4910d3ef880988ee2` |
| `apps/web/src/components/architecture-flow.tsx` | MODIFIED | 7485 | `8ef20f96f8dca83d79c37eddbcd7f0ffda1fd20c8a1c9ef0471f016a33426a53` |
| `apps/web/src/components/auth-layout.tsx` | ADDED | 2890 | `adace223b78267b51ae8c79d0d2f4df6914b85cf45cd2fbeb67791a789c85292` |
| `apps/web/src/components/code-evidence-link.tsx` | ADDED | 2309 | `84faa80131a8810ff9cb87408827bdefbe261ab7d54af3152b9f6c975c333f1d` |
| `apps/web/src/components/command-palette.tsx` | ADDED | 9098 | `ba7aee594dd654f279e3e72d64aaea711a63a95d17c1ea231bdf2e6fc0f8729f` |
| `apps/web/src/components/dependency-flow.tsx` | ADDED | 4256 | `49e04a291362393225f12db42a7dd966840cd2424c99591ab0c1b05ad30e3435` |
| `apps/web/src/components/er-diagram-flow.tsx` | MODIFIED | 5138 | `b0c686aeca0c69c71347f8f5e2e7edee73176ace5c468f9808300cf5264164bd` |
| `apps/web/src/components/module-run-picker.tsx` | ADDED | 8326 | `a12f0136f6e802b0733779bbfad3e3ddf501db4347178c853ea76f81ba9c9dba` |
| `apps/web/src/components/providers.tsx` | MODIFIED | 2491 | `55f188b4744ac845276f19fe186a3d8ca801a3af09acd1836436de295a95ea5a` |
| `apps/web/src/components/public-hero-trace.tsx` | ADDED | 23084 | `473116ab4a2a8cdbed9aa6525358bcb857bdacbebdcd467590edd3311c225313` |
| `apps/web/src/data/public-sample.json` | ADDED | 11106 | `40e453cb4f7d18a19c0712c70f92c816e1d89cf55c9e8618c7e2951f8efba2aa` |
| `apps/web/src/lib/api.ts` | MODIFIED | 17560 | `6a9b28313b03a57ff6e25bc1ddfe7f22848e4a0a6ebd8c2145969a7da901a423` |
| `apps/web/tailwind.config.ts` | MODIFIED | 1224 | `342b86bf649beeca855d5211fc0ae545b57fe51b67d892aabd8ebbc52131adda` |
| `docs/ux/FUNCTIONAL_MATRIX.md` | ADDED | 17806 | `2a09e855ad75cb21f52e6bd226fe6d5b4be7d65446303ee202423c47749070b2` |
| `docs/ux/REFINEMENT_REPORT.md` | ADDED | 13069 | `37ec02a989d715232db3cf703aca3c352204824fa003b8b8b7929e654b8463f9` |
| `docs/ux/ROUTES.md` | ADDED | 9986 | `23bdf27c5016107b46795bc7ac035d6c1c781ba619ff8fb1aa047f88027ad30a` |
| `packages/analysis-core/src/analysis_core/intelligence/api_extractor.py` | MODIFIED | 16214 | `86daf471942f85c40e61f6ec7ffd7abb01121cc8563b39a0811bdd366060367a` |
| `packages/analysis-core/src/analysis_core/reporting/assessment_report.py` | MODIFIED | 24905 | `d5b2ce5cc038fd97364e43abe9b5a295ba1d79d9bcd6b42bc85096d818bac267` |
| `packages/analysis-core/src/analysis_core/reporting/commit_diff.py` | MODIFIED | 7543 | `942a9665e190d5e1b831a76b54068e86557bf675193fd4c54332e3f0fd8a6e47` |
| `packages/shared/src/index.ts` | MODIFIED | 24336 | `832d1fe2f3049fa8e50d2e0bc559f0d9223ecdabceb72846b03c12348d93893b` |
| `packages/ui/src/index.tsx` | MODIFIED | 13589 | `6fa3beee0464348ff86bc156c823ce3c4e73b71d9fcfe84814450c513e39e95e` |
| `pnpm-lock.yaml` | MODIFIED | 143376 | `d26a1d4d4bb694f35bc9a1137cb00468ffce76dfb2241814f24ccdf7686d23f1` |
| `scripts/e2e_api_server.py` | MODIFIED | 2341 | `d751e5aee2a3393faff2316e7ccf929b0a6844d70528126f5f32856d1b43562a` |
| `scripts/generate_public_sample.py` | ADDED | 13103 | `e9a543b076d46cbddee7c9fb85680fd2a7886c2e03b70f17df91b0b9b9de4244` |
| `scripts/verify_prod_smoke.mjs` | ADDED | 5056 | `1cc4b4fa59f171fe821435a9c7019df74b11c647bb7c040772c7665f1a9c9cc7` |
| `scripts/verify_responsive_ui.mjs` | ADDED | 15712 | `e3c4cfd5ce601b6d22870f9f3804edd96ab1deab5665ce5ea57cf7344730d5f8` |
| `tests/e2e/codemind.e2e.spec.ts` | MODIFIED | 18412 | `9080245cab4f97283b5c6010ce59caacdccf53767bdd88295bfce004dbab512f` |
| `tests/fixtures/public_sample_repo/package.json` | ADDED | 241 | `edb6c6f75d04d22bb51e0af0c3f66bcae586125c5def14e2167580cfb84544b5` |
| `tests/fixtures/public_sample_repo/src/lib/pricing.ts` | ADDED | 1198 | `c85669c34e7b44903b27e31078f06f1e3bd8054273631ee1c1cd5c0864d1065a` |
| `tests/fixtures/public_sample_repo/src/routes/checkout.ts` | ADDED | 821 | `37dce4b9aa41e19ec4e6fae8c030aa4be0fa9a3f2e5ba5a093a72f949c198dfa` |
| `tests/fixtures/public_sample_repo/src/routes/invoices.ts` | ADDED | 817 | `14db0715e8958a7a121b6e3771b7d75037023631a2e459e2362c86a50843a8a7` |
| `tests/fixtures/public_sample_repo/src/services/audit.ts` | ADDED | 504 | `949e8de401bcfe37cde70f1933880b59a85ab1f25dc30530a4c9dd490b330ebe` |
| `tests/integration/test_functional_parity_api.py` | ADDED | 12193 | `e237ca19259156c64ed431c28aeb2c81c7fcd6216fb0c237a6b27c0091a593ef` |
| `tests/unit/test_brand_assets_integrity.py` | ADDED | 2600 | `b813d5250ed4a6a3f41d53cf4ce6bbf86a4f8e4773963ac0556e0a4404213c36` |
| `tests/unit/test_phase11_reporting_and_diff.py` | ADDED | 7563 | `63164b22c01daec66068d801a1046b007abe6f260e966634b4f1d7235a2423dc` |
| `tests/unit/test_public_sample_provenance.py` | ADDED | 2452 | `4b543196ddefea31d348f382ed66f404772e48d80421a2327bb007f6e99e1649` |
