# Template Inventory

**Date:** 2026-12-20
**Source:** [General Legal](https://general.legal/resources/library) (CC0 1.0 Universal — see [LICENSE](LICENSE))
**Verification:** All 12 templates passed `scripts/check_conversion.py` (0 missing words, 0 missing links) against their `.docx` originals.

> [!WARNING]
> **Malaysia Jurisdiction Gap:** **None** of the 12 bundled templates are drafted for Malaysian law. All reference U.S. (Delaware, California, New York, CCPA/CPRA, HIPAA) and/or EU/UK/Swiss (GDPR, UK GDPR, FADP) regimes. In the platform, they MUST be registered as `status: reference_only` (`jurisdiction: US` or `US/EU/UK/CH`) until adapted and reviewed by a Malaysian-qualified advocate and solicitor.

---

## Summary Table

| Slug | Original DOCX | DOCX (KB) | MD (KB) | Lines | Words | `<mark>` | `[Bracket]` | `___` Blanks | Ext Links | Tables | Detected Law / Regimes | SHA-256 (prefix) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `advisor-agreement` | `advisor-agreement.docx` | 50.1 | 15.9 | 43 | 2,439 | 10 | 4 | 4 | 0 | 2 | Delaware, California, CCPA | `a04ab52656f1` |
| `business-associate-agreement` | `business-associate-agreement-baa.docx` | 33.1 | 18.5 | 115 | 2,893 | 10 | 7 | 0 | 0 | 1 | HIPAA | `eb5c66e2b6ca` |
| `cookie-notice` | `cookie-notice.docx` | 22.2 | 11.0 | 82 | 1,726 | 25 | 9 | 0 | 6 | 1 | General / web tracking | `521f61a50a52` |
| `dpa-global` | `data-processing-addendum-dpa-u-s-and-european-personal-data.docx` | 61.1 | 52.8 | 454 | 8,138 | 15 | 1 | 0 | 0 | 1 | California, GDPR, CCPA, HIPAA, Switzerland, UK GDPR | `b257ff91b56f` |
| `dpa-us` | `data-processing-addendum-dpa.docx` | 46.7 | 33.5 | 233 | 4,934 | 15 | 1 | 0 | 0 | 1 | HIPAA, U.S. State Privacy | `9dbf91b0f0be` |
| `employee-offer-letter` | `employee-offer-letter.docx` | 42.2 | 11.1 | 53 | 1,709 | 19 | 11 | 2 | 1 | 2 | California | `b6bd22088a7b` |
| `master-services-agreement` | `master-services-agreement-msa.docx` | 63.9 | 54.9 | 252 | 8,294 | 27 | 11 | 12 | 0 | 4 | Delaware | `d42fa977a68e` |
| `mutual-nda` | `mutual-non-disclosure-agreement-nda.docx` | 44.3 | 22.0 | 69 | 3,364 | 5 | 4 | 1 | 0 | 2 | Delaware | `8ac96ec92564` |
| `one-way-nda` | `one-way-non-disclosure-agreement-nda.docx` | 43.3 | 11.3 | 39 | 1,746 | 4 | 0 | 1 | 0 | 1 | Delaware | `fa47ff25b793` |
| `privacy-policy-gdpr` | `privacy-policy-gdpr-enhanced.docx` | 103.3 | 53.9 | 425 | 7,960 | 217 | 29 | 0 | 8 | 4 | California, GDPR, CCPA, UK GDPR | `f9513183be44` |
| `privacy-policy-us` | `privacy-policy-u-s-only.docx` | 49.7 | 37.4 | 311 | 5,645 | 78 | 16 | 0 | 4 | 2 | California, CCPA (note: title references GDPR for U.S. company with no EU establishment) | `8c0f67cde316` |
| `terms-of-use` | `terms-of-use.docx` | 27.9 | 24.6 | 74 | 3,886 | 29 | 22 | 1 | 0 | 0 | California, New York | `55efe49a0ad2` |

*Totals:* **12 templates**, **587.8 KB** `.docx`, **346.9 KB** `.md`, **52,734 words**, **454 `<mark>` tags**, **115 `[bracket]` patterns**, **21 blank lines (`___`)**, **19 external links**, **21 tables**.

---

## Placeholder & Formatting Findings (for Phase 3 Engine)

1. **Three placeholder syntaxes coexist:**
   - `<mark>...</mark>` highlights (e.g., `<mark>[Company]</mark>`, `<mark>__________</mark>`). Note: some marks split across punctuation (`[<mark>Company</mark>]` vs `<mark>[Company</mark>]`).
   - Unhighlighted `[bracketed]` fields (e.g., `[Insert Name]`, `[WEBSITE]`).
   - Raw underscore blanks (`_____` / `__________, 2026__`).
   - **Design implication:** The Phase 3 placeholder extractor must combine all three detectors, normalize field keys, and run a post-generation **unresolved-placeholder scan** across the rendered `.docx` XML (body, tables, headers, footers) before allowing user approval.
2. **Track changes in source:** `dpa-global` `.docx` has `trackRevisions=True` in `word/settings.xml`. Normalize/accept revisions when registering a template version and preserve immutable original copies in `docx-originals/`.
3. **Attribution footnote:** All 12 `template.md` files end with General Legal's credit/non-legal-advice footnote (retained per `README.md`).
4. **Template counts differ from real Malaysian equivalents:** No existing templates cover:
   - Malaysia PDPA 2010 Privacy Notice / Data Processing Agreement (amended 2024)
   - Employment Act 1955 offer letters / employment agreements
   - Companies Act 2016 corporate resolutions / shareholders' agreements
   - Malaysian tenancy / lease agreements, vendor/service agreements under Contracts Act 1950
   - Malaysian NDAs (governing law: Malaysia; courts of Malaysia / AIAC arbitration)
   - Islamic finance / BNM / SC regulatory disclosures (as needed)

---

## Recommended Template Metadata Schema (Phase 3)

Each registered template version in PostgreSQL (and optional companion `manifest.yaml`) should track:

- `template_id`, `slug`, `version` (semver), `source_sha256`
- `title`, `category` (arbitrary extensible taxonomy, not hardcoded)
- `jurisdiction` (`MY`, `US-DE`, `US-CA`, `US/EU/UK/CH`, etc.)
- `status` (`reference_only` | `draft` | `pending_review` | `approved`)
- `applicable_statutes[]` (e.g., `Contracts Act 1950`, `PDPA 2010`)
- `original_docx_s3_key`, `template_md_s3_key`
- `schema_fields[]` (extracted placeholder key, label, type, required, default, conditional expression, location)
- `conditional_clauses[]`
- `reviewer_notes`, `last_reviewed_at`, `approved_by`
