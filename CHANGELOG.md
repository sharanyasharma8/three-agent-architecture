# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and this project adheres to
[Semantic Versioning](https://semver.org/) (`MAJOR.MINOR.PATCH`).

## [Unreleased]

Work toward **v2** — maturing the pattern toward a governed, self-optimizing platform
(consultative "Solution Architect" onboarding, a learning/memory layer, multi-model
verification juries, runtime governance, and an offline optimization loop). Tracked on the
`v2` branch; `main` remains stable v1.x.

## [1.0.0] - 2026-08-17

Initial public release — the three-agent pattern, documented and runnable end-to-end.

### Added
- **The pattern**: three collaborating agents — Product Manager (independent ground-truth
  oracle), Data Scientist (interpretable signals → ranked candidates), Integration Tester /
  QA (validates signals vs. ground truth) — plus an optional AutoML Research Agent challenger.
- **Prompt templates** for all four roles (`prompts/`).
- **JSON-Schema contracts** for the file hand-offs: candidate, validation_sample,
  oracle_output, feedback, response (`contracts/`).
- **Generic code skeletons**: `oracle.py`, `scorer.py`, `validate.py` (`templates/`).
- **Runnable synthetic example**: customer churn, exercising the full loop end-to-end
  (`examples/customer-churn/`), including a planted "red herring" signal the QA agent catches.
- **Docs**: README, ARCHITECTURE, COMMUNICATION (agent hand-off walkthrough), ITERATIONS
  (the `iteration_N/` audit-trail convention), TESTING (reviewer's guide), CONTRIBUTING.
- Apache-2.0 license.

[Unreleased]: https://github.com/smandalika/three-agent-architecture/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/smandalika/three-agent-architecture/releases/tag/v1.0.0
