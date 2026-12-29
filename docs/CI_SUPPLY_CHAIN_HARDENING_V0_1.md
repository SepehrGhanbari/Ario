# Ario CI Supply-Chain Hardening v0.1

**Status:** RESEARCH / PROPOSED / BRANCH-ONLY

**Baseline inspected:** main at cd3c24055b241da5054f002e4c20ba0a2f5367b6 (2026-12-29).

**Scope:** focused inspection of GitHub Actions workflow references, checkout credential persistence, workflow triggers, and selected source paths used by privileged advisory workflows. This is not an exhaustive repository security audit, a live penetration test, or evidence that all GitHub-side settings are secure.

## Changes in this branch

1. Replace floating @vN references in the inspected workflows with full upstream release commit SHAs, retaining human-readable release comments.
   The updated actions are checkout v7.0.1, setup-python v7.1.0, and setup-go v7.1.0, all pinned to their full release commit SHAs. These releases use Node.js 24; GitHub's release notes require runner v2.327.1 or newer, and the observed runner reported v2.338.2. Previously pinned actions in workflows outside this focused change set are not mass-upgraded.
2. Set persist-credentials: false for checkout steps in pull-request workflows that execute repository code. These jobs need source files, not a Git credential left in the worktree.
3. Add a dependency-free policy checker and regression tests. The checker scans .github/workflows/**/*.yml and *.yaml; external uses: references must use a full 40-character commit SHA, Docker-based actions must use a SHA-256 image digest, and repository-local ./... actions remain allowed.
4. Run the policy checker in the main implementation regression workflow so new floating action references fail CI.

## Findings and design decisions

- Existing workflows already use several good controls: explicit contents: read, job-scoped write permissions, pinned third-party actions, and disabled persisted checkout credentials in several research workflows.
- The two pull_request_target advisory workflows are not treated as vulnerabilities merely because of the trigger. In the inspected versions they check out the base event commit (github.sha), set persist-credentials: false, do not check out or execute the pull request head, and do not download PR artifacts. Their behavior and token scopes still require review whenever they change.
- The research repair roundtrip workflow intentionally has write permissions, but is restricted to owner-controlled workflow_dispatch / main execution and uses a trusted main-branch snapshot. Its write permissions are not generalized to PR jobs.
- The Kaggle GPU probe uses a repository secret for an external Kaggle API. OIDC is not a drop-in replacement for that provider credential. Keep it narrowly scoped, rotate it after suspected exposure, and never expose it to untrusted PR code.
- OIDC federation is deferred because the inspected workflows do not currently show a cloud deployment that needs AWS/GCP/Azure credentials. It should be introduced only for a real deployment identity with a narrowly constrained trust policy.
- Build provenance attestations are deferred until Ario publishes versioned binaries, packages, or other release artifacts whose origin consumers need to verify. An attestation records a build provenance claim; it does not establish that the software is safe or correct.
- actions.lock was not added. GitHub's current documentation restricts workflow dependency lockfiles to GitHub Enterprise Cloud; this repository is on a personal account, so availability is not established.
- Semgrep was not added as a required gate. The Safeguard article's illustrative YAML contains rule syntax that should not be copied as-is, and Ario's epistemic/governance invariants cannot be validated by generic SAST alone. Any future custom rules need positive and negative fixtures, verified Semgrep syntax, and staged rollout before becoming blocking.

## Residual checks outside this branch

- Repository/organization rulesets, required checks, Actions allowlists, fork PR approval policy, secret access restrictions, and runner-group access need GitHub settings inspection by an authorized owner. Workflow YAML alone cannot prove those settings.
- Review every future pull_request_target or workflow_run change for PR-head checkout, artifact consumption, script execution, unsafe expression interpolation, and token exposure.
- Consider artifact attestations for future release artifacts and OIDC for an actual supported cloud deployment.
- This branch does not claim a full Semgrep, Bandit, dependency, container, or secrets scan has been executed.

## Verification requirements

- Run the new unit tests and the repository's existing regression suite on the exact PR head.
- Confirm the policy checker runs against every workflow file and fails for a deliberate floating-reference fixture.
- Re-read the final GitHub diff and workflow run associated with the exact PR head SHA.
- Do not merge based only on a green CI result. Branch protection and independent review remain separate decisions.
