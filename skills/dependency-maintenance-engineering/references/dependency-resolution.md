# Dependency resolution

- Identify direct and transitive changes by comparing manifests and the actual lockfile diff. Check whether the affected dependency is used at build time, in tests, or at runtime and which platforms or features select it.
- Confirm the proposed version and source using the upstream release notes and registry. For an advisory, verify the affected range and the version the candidate actually resolves. A closed bot PR can leave an old version in the target branch.
- Inspect the first relevant failing step. Distinguish a resolver conflict, stale base, compatibility regression, and infrastructure failure before changing code.
- Group updates when constraints require a compatible version family. Preserve unrelated changes and recheck the whole resolved graph after combining updates. Review new sources, changed executable inputs, and license notices where applicable.
- Use the repository's lockfile commands. Preserve meaningful checks, and compare the current bot head and intended target version before marking a bot PR superseded.
