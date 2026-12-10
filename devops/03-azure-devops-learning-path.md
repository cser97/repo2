# Practical Azure DevOps Learning Path

## 1. Get comfortable with Git and Repos

Learn how to inspect a repository, create a branch, make a small change, commit
it, and open a PR. Start with a documentation-only change before changing
production data or infrastructure.

## 2. Understand a pipeline

An Azure Pipeline is an automated set of steps described in YAML. Learn to
identify:

- **Trigger**: what change or event starts the pipeline.
- **Task**: an individual action, such as installing a tool or validating files.
- **Variable**: a value reused by pipeline steps.
- **Artifact**: an output saved by one pipeline for later use.

## 3. Understand deployment stages

Many teams deploy to separate environments, such as development, test, and
production. A deployment pipeline can promote the same build artifact through
these environments, with checks or human approval before production.

## 4. Learn safe configuration and access

Learn how your team stores configuration, grants pipeline permissions, and
manages service connections. Keep passwords, keys, and tokens out of source
files. Use your organization's approved secret store and access process.

## 5. Learn to troubleshoot

When a run fails, find the failed step, read its error and surrounding log
lines, and identify whether the issue is in the code, configuration, access,
or target environment. Avoid rerunning production deployments until you
understand the failure and follow your team's release process.
