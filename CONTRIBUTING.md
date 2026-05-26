# Contributing to CRISPRoS

Thank you for your interest in CRISPRoS. Before opening a pull request, please read this document — the project has an unusual governance model that may differ from what you expect.

## TL;DR

**CRISPRoS does not accept external code contributions.** The project is open-source under Apache License 2.0 — you may freely fork it, modify your fork, and redistribute per the license terms — but the canonical repository at `github.com/NguyenTran2002/CRISPRoS` is maintained by Nguyen Tran alone, and external pull requests will be closed without merge.

This is intentional and is not a reflection of the quality of any specific contribution.

## Why this policy

CRISPRoS is a single-author project. The closed-contribution model:

- Allows the author to retain sole copyright over the codebase, preserving long-term flexibility for future relicensing or commercial extension.
- Avoids the maintainer overhead of reviewing external code (license review, CLA management, code-quality review, breaking-change negotiation).
- Keeps architectural control consolidated, so the system's design coherence is not eroded by patchwork additions.

This is a well-understood pattern in open source. SQLite, several Tigerbeetle-style "single-vendor open source" projects, and many research-grade tools operate under similar models. It does not make the project less open; it just makes the contribution model different.

## What you CAN do

- **Use the software** under the Apache 2.0 license terms, including for commercial purposes.
- **Fork the project** and modify your fork. Forks are explicitly welcomed.
- **Redistribute** modified or unmodified copies, per Apache 2.0 requirements (preserve LICENSE, NOTICE, and copyright headers).
- **Open issues** to report bugs, suggest features, or ask questions. Issues will be triaged on a best-effort basis.
- **Build extensions** in your own separate repositories that depend on CRISPRoS. The architecture is designed to support extension via the override mechanism (see `architecture-v2.md` §3.8).
- **Cite the project** in academic work. Citation guidance is in `README.md`.

## What you should NOT do

- **Do not open pull requests against this repository.** PRs will be closed without merge. This is not personal — it is policy.
- **Do not submit Contributor License Agreements** — there is no CLA to sign because there are no external contributors.
- **Do not request that the contribution policy be changed.** It will not be.

## If you find a bug

Open an issue describing the bug. Include reproduction steps, expected behavior, observed behavior, and any relevant logs. The maintainer will triage on a best-effort basis. Bug fixes happen at the maintainer's discretion and timeline.

## If you want a feature

You have three options:

1. **Open an issue** describing the feature and the use case. The maintainer may choose to add it. No guarantee of timeline or inclusion.
2. **Fork the project** and add the feature in your fork. Your fork is yours; the Apache 2.0 license permits this without restriction.
3. **Build it as an extension** in a separate repository. The architecture's override mechanism (`architecture-v2.md` §3.8) is designed to support runtime extension; future versions of CRISPRoS may formalize a plugin API.

## Forking is encouraged

Forking is the intended path for users who want to modify CRISPRoS. The Apache 2.0 license grants you broad rights to fork, modify, and redistribute. Your fork is yours to maintain on your own terms (subject to Apache 2.0's notice-preservation requirements).

If you maintain a notable fork or extension, the maintainer is happy to link to it from the README — open an issue to request a link.

## Questions about governance

If you have questions about why the project operates this way, or whether a particular use case is permitted under Apache 2.0, open an issue with the `governance` label. The maintainer will respond as time permits.
