# Stock Detail Requirements Checklist

**Purpose**: Review the stock-detail specification for requirement quality, completeness, clarity, consistency, and measurable acceptance.
**Created**: 2026-11-12
**Feature**: [spec.md](../spec.md)

**Note**: This custom checklist is a reviewer-owned requirements-quality review artifact.
**Review Ownership**: Mark an item `[x]` only when the reviewer determines the requirements-quality criterion is satisfied.
**Marker Semantics**: `[x]` means the criterion has been reviewed and satisfied for requirements quality. It does not mean implementation work is complete.

## Requirement Completeness

- [x] CHK001 Are price, volume, both moving averages, and their shared date context all specified as parts of the chart requirement? [Completeness, Spec §FR-001, §SC-002]
- [x] CHK002 Are the required company-profile facts, quarterly observations, and derived metrics enumerated with their availability conditions? [Completeness, Spec §FR-008–FR-010]
- [x] CHK003 Does the specification distinguish automatic chart, score, profile, and quarterly loading from a failure that must remain explicit and must not hide another valid result? [Consistency, Spec §FR-008, §FR-009, §FR-017]
- [x] CHK004 Are the requirements for score context, fallback eligibility, and the no-score outcome all stated? [Completeness, Spec §FR-018, §SC-006]

## Requirement Clarity

- [x] CHK005 Is “sufficient history” for moving averages and consolidation defined by clear, authoritative references rather than left to interpretation? [Clarity, Spec §FR-003, §FR-005]
- [x] CHK006 Are the period, currency/unit, source, and calculation-basis requirements clear for reported and derived financial values? [Clarity, Spec §FR-010, §FR-012]
- [x] CHK007 Is the meaning of “latest eight quarters when available” clear for companies with short, non-calendar, restated, or cumulative reporting periods? [Clarity, Spec §FR-009, §FR-012]
- [x] CHK008 Are the valid-peer evidence rules and the distinction between an insufficient score, an unavailable result, and an error clear to readers of the referenced score contract? [Clarity, Spec §FR-018]

## Requirement Consistency

- [x] CHK009 Are preservation of feature 014's existing formulas and the feature 017 sector-fallback extension consistent and non-conflicting? [Consistency, Spec §FR-014, §FR-018]
- [x] CHK010 Are automatic chart, score, profile, and quarterly loading described consistently across the user scenarios and functional requirements? [Consistency, Spec §FR-008, §FR-009, §FR-017]
- [x] CHK011 Are listing identity, cutoff, source, and independent chart-versus-score failure requirements consistent across Discovery and Stock Lookup? [Consistency, Spec §FR-017, §SC-006]

## Acceptance Criteria Quality

- [x] CHK012 Can the six chart ranges, initial range, and month-based date-window behavior be judged objectively from the acceptance criteria? [Measurability, Spec §FR-002, §SC-001]
- [x] CHK013 Are participant qualifications, the usability task, the 60-second limit, and the 9-of-10 passing threshold specific enough for independent reviewers to assess SC-004 consistently? [Measurability, Spec §SC-004]
- [x] CHK014 Are the viewport widths and the meaning of “usable” sufficiently measurable for the responsive acceptance criterion? [Measurability, Spec §FR-015, §SC-005]
- [x] CHK015 Do the stock-detail success criteria define observable outcomes for both entry paths, including unavailable score evidence and sector fallback? [Acceptance Criteria, Spec §SC-006]

## Scenario Coverage

- [x] CHK016 Are primary and alternate chart-range scenarios covered without changing the selected listing or exposing warm-up dates as visible history? [Coverage, Spec §FR-002–FR-003]
- [x] CHK017 Are both “no qualifying consolidation” and “insufficient detector evidence” addressed as distinct user-facing cases? [Coverage, Spec §FR-005–FR-006]
- [x] CHK018 Are industry success, evidence-insufficiency fallback, and no verified industry-cohort scenarios distinguished from acquisition or source failures? [Coverage, Spec §FR-018]

## Edge Case Coverage

- [x] CHK019 Are short history, gaps, missing volume, unavailable averages, and failed requests addressed without implying complete data? [Coverage, Edge Case, Spec §FR-004, §FR-007]
- [x] CHK020 Are missing, zero, negative, stale, partial, restated, cumulative, and incompatible financial observations given distinct requirement-level treatment? [Coverage, Edge Case, Spec §FR-012–FR-013]
- [x] CHK021 Does the specification state how valid chart or score evidence remains available when the other data path fails? [Coverage, Exception Flow, Spec §FR-017]

## Non-Functional Requirements

- [ ] CHK022 Are touch access, non-hover evidence, phone-width reflow, and table-local scrolling specified for the affected detail view? [Completeness, Spec §FR-015, §SC-005]
- [ ] CHK023 Are selected-provider limitations and the provider-rights review requirement clear enough to prevent unsupported display or derived-data use? [Completeness, Spec §FR-016]

## Dependencies & Assumptions

- [x] CHK024 Are the ownership boundaries and authoritative contracts for consolidation, fundamentals, company evidence, scoring, and listing selection identified? [Dependency, Spec §Scope and Existing Feature Ownership]
- [x] CHK025 Are provider-coverage, point-in-time evidence, listing-universe, and fiscal-quarter assumptions explicit, with unsupported values remaining unavailable? [Assumption, Spec §Assumptions, §FR-016]

## Ambiguities & Conflicts

- [x] CHK026 Is it clear which chart, score, profile, and quarterly facts load automatically, and that missing issuer identity prevents attaching financial facts without blocking valid chart history? [Ambiguity, Spec §FR-008, §FR-017]
- [x] CHK027 Are comparison level, verified cohort identity, and score comparability clearly distinguished when the scorecard uses sector rather than industry peers? [Clarity, Spec §FR-018]

## Notes

- Mark items `[x]` only after review confirms the requirement-quality criterion is satisfied.
- Leave items unchecked when requirements still need clarification, correction, or reviewer evaluation.
- `/speckit-implement` reads checklist checkbox state as a gate and must not modify markers.
- `checklists/requirements.md` is a separate built-in checklist maintained by `/speckit-specify` and `/speckit-clarify`.
- Add comments or findings inline; link relevant resources or documentation.
