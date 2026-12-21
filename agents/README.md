# AI Agents

An AI agent is an autonomous software system that perceives its environment, makes decisions, and uses tools to complete multi-step tasks with limited human intervention.

Unlike a standard chatbot that answers a single prompt, an agent operates in a continuous loop:

```text
Plan -> Act -> Observe -> Correct
```

## How an AI Agent Works

An agent combines a language model with instructions, memory, tools, and an execution environment.

1. **Receive a goal:** Accept a task from a user or another system.
2. **Gather context:** Inspect files, databases, APIs, documents, or current system state.
3. **Plan:** Break the goal into actionable steps and decide what information or tools are needed.
4. **Act:** Call tools, run commands, edit files, query systems, or communicate with users.
5. **Observe:** Read tool results, logs, errors, outputs, and feedback.
6. **Correct:** Update the plan or modify the previous action when a step fails or produces an unexpected result.
7. **Complete:** Return a result, summary, or artifact once the goal is satisfied.

## Core Components

| Component | Purpose |
| --- | --- |
| Model | Reasons, plans, generates responses, and decides which actions to take |
| Instructions | Define the agent's role, objectives, constraints, and expected behavior |
| Memory | Retains context across interactions or steps |
| Tools | Let the agent interact with external systems and perform actions |
| Environment | Provides the files, terminals, applications, and services available to the agent |
| Guardrails | Restrict unsafe actions, protect sensitive data, and require approvals |
| Feedback | Supplies results and errors that help the agent correct its work |

## Typical Agentic Workflow

```mermaid
flowchart TD
    A[Receive goal] --> B[Gather context]
    B --> C[Create plan]
    C --> D[Use tools]
    D --> E[Observe result]
    E --> F{Goal complete?}
    F -->|No| C
    F -->|Yes| G[Return result]
```

## Real-World Agent Examples

| Agent category | Example tools | How it works |
| --- | --- | --- |
| Data engineering and analytics | SQL engines, notebooks, BI tools | The agent inspects schemas, writes and runs queries, diagnoses errors, adjusts the query, and presents charts or reports. |
| Software engineering | IDEs, Git, terminals, test runners | The agent reads a repository, implements changes, runs tests, analyzes failures, fixes code, and prepares a commit. |
| Web automation | Playwright, Puppeteer, browser APIs | The agent opens a website, navigates pages, reads the interface, completes allowed actions, and stops before sensitive confirmation steps. |
| DevOps and incident response | Monitoring, deployment, and logging systems | The agent investigates an alert, correlates logs and metrics, identifies a likely cause, rolls back or escalates an issue, and summarizes its actions. |
| Customer support | CRM, order, payment, and messaging APIs | The agent verifies a request, checks account or order state, performs permitted resolution steps, and sends confirmation. |
| Deep research | Search, document readers, citation tools | The agent divides a topic into sub-questions, searches multiple sources, compares evidence, and produces a cited synthesis. |

## Effective Agent Design

- Give the agent a clear, measurable goal.
- Define the tools it may use and the actions that require approval.
- Expose concise, structured tool outputs.
- Include retry limits and stopping conditions.
- Preserve enough context to continue across multiple steps.
- Log actions and observations for debugging and auditing.
- Verify results independently when they may affect production systems.
- Ask for human confirmation for high-impact or irreversible actions.

## Agent Examples Index

| # | Example | Category | Key Tools |
| --- | --- | --- | --- |
| 1 | [`1.adb_copilot_agent/1.adb_agent.md`](1.adb_copilot_agent/1.adb_agent.md) | Azure Databricks engineering | VS Code, GitHub Copilot, Databricks MCP/Extension, Azure DevOps |
| 2 | [`2.adf_copilot_agent/1.adf_cicd_agent.md`](2.adf_copilot_agent/1.adf_cicd_agent.md) | ADF & DevOps CI/CD triage | Azure Data Factory, Azure DevOps, MCP Server, Git |
| 3 | [`3.sqldb_copilot_agent/1.sql_dq_agent.md`](3.sqldb_copilot_agent/1.sql_dq_agent.md) | SQL & data quality monitoring | Azure SQL Database, MCP Server, Git |

