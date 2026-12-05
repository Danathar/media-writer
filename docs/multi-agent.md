# Working with more than one agent

Several agents can work in this repository at the same time. This page says how
they keep out of each other's way.

## Rules

- One agent takes one issue. It works on its own branch and opens its own pull request.
- An agent never pushes to the branch of another agent.
- An agent never merges its own pull request. A maintainer merges, through the merge queue.
- Put notes from a session in a file of that session. Then two pull requests never edit the same notes file.
- An agent asks a maintainer before it changes a secret, a release workflow or who may publish.

## Where the rules come from

The agent rules for the whole organization are in the
[`AGENTS.md`](../AGENTS.md) of this repository and the one it links to.
Each directory can add its own `AGENTS.md`, which wins for that directory.
