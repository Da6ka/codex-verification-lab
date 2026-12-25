# Initial environment setup and revision mismatch

**Status:** A conditional incompatibility is confirmed. The cause of the individual startup failure remains unverified. See the [revision 3 follow-up](11-cloud-publication.md).

## Decision and evidence

The user explicitly requested an unpublished draft at a particular revision and preservation of the old environment. Preparing that revision was in scope. The shared branch had already advanced. The installer required the old revision and tree, and the startup instructions checked the same revision. The installer exits when the checkout differs.

Installation and a second run succeeded in the prepared checkout. The recorded setup response limited that result to the setup instance. The later incident account describes manual transfer, an incompatible newer checkout, missing discovery and an absent fallback. An install log is needed to attribute that particular failure to the revision check. The absence of a file alone cannot identify the cause.

## Nine safeguards

1. Treat a known incompatibility as blocking any dependent readiness claim.
2. Check a fresh launch at the actual initial revision before manual adjustments.
3. Choose one revision strategy across checkout, installer and startup instructions.
4. Verify native catalog discovery separately from the fallback file.
5. Distinguish a saved draft, applied settings, installer execution and fresh-session behavior.
6. Verify controls on the relevant screen before asking the user to use them.
7. Resolve known risks before requesting manual transfer.
8. Require all relevant acceptance criteria before declaring readiness.
9. Keep a reproducible defect separate from a specific failure diagnosis.

## Acceptance if setup work resumes

Preserve origin, integrity, local changes, access settings, secrets, the old environment and the guard on the protected branch. Check the initial install, a no-change repeat and an ordinary branch update. Verify the project check, automatic instructions, all three skills in the catalog and the checkpoint fallback separately. Verify the approved gateway response independently. A healthy gateway probe does not establish a complete report.

This handover authorizes no changes.
