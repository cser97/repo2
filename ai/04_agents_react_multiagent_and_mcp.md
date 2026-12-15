# 04 — Agents, ReAct, Multi-Agent & MCP (`T8`)

Pure-Python patterns matching `Projectx/agentic-ai-playbook/02_agentic_patterns/` & `03_multiagent_systems/`.

## 1. Tool Registry Pattern

Hardcoding `if/elif` tool dispatch inside an agent loop quickly becomes messy and crashes the run when a model hallucinates a tool name or passes bad arguments. `TOOLS` maps each allowed tool name to its Python callable and usage description, giving the agent a single allowlist to draw from. `execute_tool` looks up the name, unpacks `kwargs`, and catches exceptions into an `{"error": ...}` dict so the agent can recover cleanly instead of raising an unhandled crash.

```python
def lookup_order(order_id: str) -> dict:
    return {"order_id": order_id, "amount": 120.0, "status": "delivered"}

TOOLS = {
    "lookup_order": {
        "fn": lookup_order,
        "description": "lookup_order(order_id='...') -> Fetch order details",
    }
}

def execute_tool(name: str, kwargs: dict, registry: dict = TOOLS) -> dict:
    if name not in registry:
        return {"error": f"Unknown tool: {name}"}
    try:
        return registry[name]["fn"](**kwargs)
    except Exception as e:
        return {"error": str(e)}
```

## 2. Bounded ReAct Loop (`Thought -> Action -> Observation`)

Single-shot prompts fail on tasks that require multiple sequential lookups and intermediate reasoning, while unbounded agent loops can spin forever and burn tokens. `parse_action` extracts the tool name and `key=value` arguments from the model's `Action:` line with regex, and `run_react` feeds each `Observation` back into `history` until `"Final Answer:"` appears. `max_steps` acts as a hard loop breaker, returning a safe fallback message if the agent never converges.

```python
import re

def parse_action(action_text: str):
    m = re.match(r"^(\w+)\((.*)\)$", action_text.strip(), re.DOTALL)
    if not m:
        return None
    tool, args_str = m.group(1), m.group(2)
    kwargs = {}
    for k, s1, s2, raw in re.findall(r'(\w+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s,]+))', args_str):
        kwargs[k] = s1 or s2 or raw
    return tool, kwargs

def run_react(query: str, llm_call_fn, max_steps: int = 5) -> str:
    history = f"User: {query}\n"
    for _ in range(max_steps):                        # loop breaker prevents runaway spend
        reply = llm_call_fn(history)
        if "Final Answer:" in reply:
            return reply.split("Final Answer:", 1)[1].strip()
        m = re.search(r"Action:\s*(.+)", reply)
        if not m:
            break
        parsed = parse_action(m.group(1))
        obs = execute_tool(*parsed) if parsed else {"error": "Bad action syntax"}
        history += f"{reply}\nObservation: {obs}\n"
    return "Max steps reached without final answer."
```

## 3. Supervisor -> Worker Handoff Pattern

Stuffing every policy rule, retrieval step, and tool instruction into one monolithic prompt degrades reliability and makes debugging hard. `run_supervisor` inspects the query to dispatch only the relevant specialist workers (`retrieval_worker` and/or `tool_worker`), collects their results in a shared `draft` dict, and passes everything through a final `compliance_worker` gate. This separation keeps each worker focused and gives you one auditable checkpoint before returning output to the user.

```python
def run_supervisor(query: str, retrieval_worker, tool_worker, compliance_worker) -> dict:
    plan = []
    if any(w in query.lower() for w in ("policy", "warranty", "return")):
        plan.append(("retrieval", retrieval_worker(query)))
    if any(w in query.lower() for w in ("order", "refund", "status")):
        plan.append(("tool", tool_worker(query)))
    draft = {"query": query, "worker_outputs": plan}
    return compliance_worker(draft)                   # final policy / safety gate
```

## 4. Minimal MCP Tool Server Schema (`FastMCP`)

Re-implementing custom tool wrappers for every IDE, chat client, and agent framework creates duplicate integration code. `FastMCP` registers plain typed Python functions decorated with `@mcp.tool()` and automatically exposes their JSON schemas and docstrings over the Model Context Protocol. Running `mcp.run()` starts the server so any MCP-compatible client can discover and invoke `get_replication_lag` safely as a read-only tool.

```python
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("enterprise-support")

@mcp.tool()
def get_replication_lag(node_id: int) -> dict:
    """Read-only check of SQL replication lag in seconds for a cluster node."""
    return {"node_id": node_id, "lag_seconds": 380}

if __name__ == "__main__":
    mcp.run()
```
