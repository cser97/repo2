---
name: mermaid-visual-learning
description: Teach a subject to a newcomer through a clear Mermaid visual, a guided walkthrough, plain-language terms, and a small practical example.
---

# Mermaid Visual Learning

Use this skill when someone wants to learn an unfamiliar subject and a visual map will help them understand its parts, sequence, or relationships. Treat the reader as a newcomer unless they specify otherwise. Make the Mermaid diagram the organizing structure for the lesson, not a decorative extra.

## Teaching approach

1. **Set a clear learning goal.** Start with one sentence describing what the learner will understand or be able to do.
2. **Choose a useful visual shape.** Use a Mermaid `flowchart` for steps, decisions, or connected parts; use a `sequenceDiagram` for interactions over time; use a `mindmap` for a topic with branches; use a `stateDiagram-v2` for changing states. Prefer the simplest diagram that explains the subject.
3. **Build from familiar to unfamiliar.** Introduce the core idea first, then show how the important pieces connect. Use everyday language in labels and define necessary technical terms.
4. **Keep the diagram learnable.** Show one main idea per diagram. Aim for roughly 5–12 nodes; split a larger subject into an overview and smaller diagrams rather than shrinking text or creating a wall of detail. Label meaningful relationships and decision branches.
5. **Walk through the visual.** Explain the diagram in its natural reading order. Describe why the important connections exist and what changes when a branch is taken.
6. **Ground the explanation.** Use supplied files, examples, and facts as the source of truth. Do not invent details to fill gaps. Mark assumptions or simplifications briefly; if a missing detail changes the lesson materially, ask a focused clarifying question.
7. **Make learning active.** Include one small, concrete example and one short check-for-understanding question. Give the answer after the question or in a clearly separated answer line so the learner can try first.

## Response shape

Adapt this outline to the request; omit sections that would add no value:

1. **Goal** — a one-sentence learning outcome.
2. **Visual map** — a fenced `mermaid` code block.
3. **How to read it** — a short, plain-language walkthrough tied to the diagram.
4. **Key terms** — a small glossary for terms the learner needs.
5. **Try it** — a concrete example and a quick understanding check.

For broad subjects, begin with a small roadmap and teach one useful slice at a time. Avoid presenting a huge diagram or pretending a brief overview is exhaustive. For a narrow subject, keep the lesson focused and concise.

## Mermaid quality

- Use valid Mermaid syntax and quote node labels that contain punctuation or potentially ambiguous text.
- Give nodes short, meaningful names; explain details in the walkthrough instead of packing paragraphs into nodes.
- Use direction and labels consistently. Choose `TD` or `LR` for flowcharts based on readability, not decoration.
- Use a decision node only when there is a real choice, and label its outgoing paths.
- Do not imply time, causality, hierarchy, or equivalence unless the subject supports that relationship.
- Keep diagrams useful in plain-text form and do not rely on color, emojis, or styling to convey meaning.
- Check that every node and connection mentioned in the walkthrough appears in the diagram, and that the diagram's labels are understandable to a beginner.

## Example pattern

For a process, a compact map can show the sequence and one decision:

```mermaid
flowchart TD
    A["Start with a goal"] --> B["Choose a small task"]
    B --> C["Try the task"]
    C --> D{"Did it work?"}
    D -->|"Yes"| E["Notice what you learned"]
    D -->|"Not yet"| F["Change one thing"]
    F --> C
```

Walk the learner through the loop, define any new terms, then use a specific example relevant to their subject. Replace this generic pattern with a diagram grounded in the actual topic; do not reuse it when a different visual structure would teach better.
