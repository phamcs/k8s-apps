import asyncio
import time
from collections import defaultdict
from dataclasses import dataclass, field

class GuardrailExceeded(Exception):
    """Base exception for hard agent limits."""
    pass

@dataclass
class AgentBudget:
    max_steps: int = 10
    max_tool_retries: int = 2
    max_total_tokens: int = 32_000
    max_spend_usd: float = 0.50
    run_timeout_sec: float = 60.0
    tool_timeout_sec: float = 10.0

    # Runtime tracking
    steps_taken: int = 0
    tokens_used: int = 0
    spend_usd: float = 0.0
    start_time: float = field(default_factory=time.monotonic)
    tool_failures: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    def check_step_and_time(self):
        self.steps_taken += 1
        if self.steps_taken > self.max_steps:
            raise GuardrailExceeded(f"Max steps ({self.max_steps}) exceeded.")

        elapsed = time.monotonic() - self.start_time
        if elapsed > self.run_timeout_sec:
            raise GuardrailExceeded(f"Total run timeout ({self.run_timeout_sec}s) exceeded.")

    def record_llm_usage(self, prompt_tokens: int, completion_tokens: int, cost_per_1k_in: float, cost_per_1k_out: float):
        self.tokens_used += (prompt_tokens + completion_tokens)
        self.spend_usd += (prompt_tokens / 1000 * cost_per_1k_in) + (completion_tokens / 1000 * cost_per_1k_out)

        if self.tokens_used > self.max_total_tokens:
            raise GuardrailExceeded(f"Token budget ({self.max_total_tokens}) exceeded.")
        if self.spend_usd > self.max_spend_usd:
            raise GuardrailExceeded(f"Spend budget (${self.max_spend_usd:.2f}) exceeded.")

    def record_tool_outcome(self, tool_name: str, success: bool):
        if success:
            self.tool_failures[tool_name] = 0  # Reset consecutive failures on success
        else:
            self.tool_failures[tool_name] += 1
            if self.tool_failures[tool_name] > self.max_tool_retries:
                raise GuardrailExceeded(f"Tool '{tool_name}' failed {self.max_tool_retries} times consecutively.")

async def execute_tool_safely(tool_name: str, tool_fn, args: dict, budget: AgentBudget) -> str:
    try:
        # Enforce per-tool execution timeout
        result = await asyncio.wait_for(tool_fn(**args), timeout=budget.tool_timeout_sec)
        budget.record_tool_outcome(tool_name, success=True)
        return str(result)

    except asyncio.TimeoutError:
        budget.record_tool_outcome(tool_name, success=False)
        return f"Error: Tool '{tool_name}' timed out after {budget.tool_timeout_sec}s. Try a different approach."

    except Exception as e:
        budget.record_tool_outcome(tool_name, success=False)
        return f"Error executing '{tool_name}': {type(e).__name__}: {str(e)}"

async def run_agent(messages: list[dict], tools: dict, budget: AgentBudget):
    try:
        while True:
            # 1. Check step count and overall wall-clock timeout
            budget.check_step_and_time()

            # 2. Call your LLM (pseudo-client)
            response = await call_llm(messages=messages, tools=list(tools.keys()))

            # 3. Immediately track tokens & spend before doing anything else
            budget.record_llm_usage(
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
                cost_per_1k_in=0.00015,
                cost_per_1k_out=0.00060,
            )

            # Exit cleanly if the model is done
            if not response.tool_calls:
                return response.content

            # 4. Execute requested tools with timeouts & retry caps
            messages.append(response.assistant_message)
            for call in response.tool_calls:
                output = await execute_tool_safely(
                    tool_name=call.name,
                    tool_fn=tools[call.name],
                    args=call.arguments,
                    budget=budget,
                )
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": output
                })

    except GuardrailExceeded as e:
        # Graceful degradation: strip tools so the LLM is forced to give a final answer
        messages.append({
            "role": "system",
            "content": f"STOP: {str(e)} Summarize what you have accomplished so far and what remains incomplete."
        })
        final_response = await call_llm(messages=messages, tools=None)
        return f"[Partial Result - {str(e)}]\n\n{final_response.content}"
