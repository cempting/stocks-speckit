# Contract: First-Startup Company Data Cutover

## Scope and trigger

The first application startup with the replacement initiates one automatic cutover for
the configured legacy store. The operation inventories actual configured roots and
classifies specific legacy company-evidence and financial-score files before mutation.
Only files positively identified as company-only may be removed; unknown, mixed, shared,
symlink-escaped or concurrently changed files are retained and reported. Never delete
an entire shared root or price cache. Existing price-source assessments, catalog records,
valid listing/issuer bindings and authorized price data remain intact.

Legacy Streamlit score/fundamentals cache entries are in-process and disappear with their
old process; do not invent durable score files or erase unrelated price caches. The new
workflow never reads old financial evidence or permissions as replacement evidence.
Valid identity records may be reused only after the new provenance and eligibility checks.

## Backup, removal and recovery

- Coordinate concurrent startups and cooperating store writers through an interoperable
  cross-process lock. The existing Unix-only store lock is not by itself a Windows
  solution. If safe exclusive access or coordination with a writer cannot be established,
  leave affected files untouched and report the limitation.
- Create an isolated backup with a versioned manifest of contained relative paths,
  ownership, original content fingerprints and backup checksums. Verify the backup is
  complete and restorable before removing its source files. A file that changes after
  backup must not be deleted on the strength of the old backup.
- Record durable progress before and after each mutation. A repeated startup skips a
  completed cutover; an interrupted or failed cutover resumes safely after revalidating
  backup, ownership and current contents. Never overwrite conflicting newer data during
  recovery. If state is indeterminate, retain affected files, report it and retry later.
- Failure to back up, separate or remove a file is explicit and must not remove that
  unprotected file. Preserve completed backups and recovery metadata. The replacement
  company workflow remains available without using old financial evidence; unrelated
  workflows continue under their existing price and identity safeguards.
- Document backup location, format/version impact, exact scoped files, error recovery and
  an explicit rollback procedure that restores backed-up legacy files without overwriting
  newer shared records. An unsafe or conflicting rollback fails visibly.

## Acceptance

Use temporary test stores only. Exercise no legacy files, a normal cutover, mixed/shared
records, invalid ownership, symlink/path escape, backup failure, changed source, partial
removal, interruption at each journal boundary, retry, repeated and concurrent startup,
cooperating writer contention, conflicting rollback, backup restoration and price/identity
preservation. Confirm a failed cleanup is visible while the replacement path remains
available without old financial data. Validate the cross-platform coordination and filesystem
behavior on macOS, Linux and Windows before enabling automatic removal. This is a design
contract, not proof that the existing runtime performs any cutover.
