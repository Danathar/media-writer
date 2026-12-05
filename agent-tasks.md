# agent-tasks.md: task traceability for agents

AI agents do work in this repository for the project.
This file says where the trace of that work lives.
It has no table of its own.

## Where the trace is

The trace has three parts:

- The issue records the task.
- The branch carries the work.
- The pull request links back to the issue with a `Closes #N` line.

To see the agent work in flight, open the search for open pull requests:
<https://github.com/projectbluefin/media-writer/pulls?q=is%3Apr+is%3Aopen>

To see the finished work, open the search for merged pull requests:
<https://github.com/projectbluefin/media-writer/pulls?q=is%3Apr+is%3Amerged>

A search never conflicts and never goes stale. That is why this file keeps
no shared table.

## Status words

`AGENTS.md` defines the status words: "proven", "unproven" and "not run".
A claim counts only with a run id and with pictures that you opened.
Use these words in the pull request that does the work, not in this file.

## Per-task logs

The ACMM L6 criterion also accepts `.agent/tasks/` or `docs/agent-tasks/`.
One file per task in such a directory does not conflict between agents.
A maintainer who wants a per-task log can add one there.