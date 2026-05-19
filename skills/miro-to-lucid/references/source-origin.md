# Source Origin And Contribution Path

Planned upstream repository:

`https://github.com/bretthowell/miro-to-lucid`

The preferred contribution workflow after the repository is published is a shallow clone:

```bash
git clone --depth 1 https://github.com/bretthowell/miro-to-lucid.git
cd miro-to-lucid
```

A depth-1 clone is enough to inspect the current source, run tests, create a branch, push to a fork, and submit a pull request. If a contributor needs more history for rebase or archaeology, they can deepen the clone later:

```bash
git fetch --deepen 100
```

The skill package includes a source snapshot for offline review and operation. That snapshot is not intended to replace the upstream repository as the long-term contribution path.
