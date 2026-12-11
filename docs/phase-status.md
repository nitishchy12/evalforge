# Release scope and next experiments

**v1.1.1:** The [React workspace](https://nitishchy12.github.io/evalforge/demo/) is the primary browser interface. The legacy reviewer is opt-in via Compose's `legacy` profile.

| Phase | Delivered evidence | Remaining work |
|---|---|---|
| Discovery | Primary-source registry, historical case and architecture decision record | Recheck rolling catalogs before collecting a new live dataset |
| Foundation | Installable Python SDK, local database, audited fixture corpus, CLI and authenticated HTTP API | Broader language SDKs |
| Foundational disciplines | Finite program repair, concurrent reservation schedules, original chart and dated source documents | Larger independent task families, calibrated human studies and full repository-agent trials |
| Reliability | Positive and negative controls, alternative solutions, versioned rubrics and blind review | Independent human panel calibration and prospective replication |
| Application | Dashboard, comparison and regression views, actual lab grading, four report formats | Multi-user assignment isolation |
| Emerging domains | Six offline exercises and synthetic UI controls | Live speech capture, full desktop interaction, broad file-format support and production agent sandboxes |
| Academy | Workshop, worked historical example and interviews | Expand modules and independently test exercises with learners |
| QA | Offline controls, unit and integration suite, installed-wheel check, Docker smoke and release review | Native macOS and Windows validation |
| Publication | Owner-hosted GitHub repository, static documentation workflow and wheel build | Track later releases against frozen datasets |

## Computer-use exercise

The synthetic browser exposes an accessibility observation and a bounded action space. Inspect the available controls before choosing an action. Saving commits the selection. Navigating back discards edits. This measures state tracking and task completion for a declared interface.

    from evalforge.computer_use import ExportSettings
    env = ExportSettings()
    for action in ("open settings", "select json", "save"):
        assert action in env.observe().controls
        observation = env.step(action)
    assert env.success() and observation.finished
