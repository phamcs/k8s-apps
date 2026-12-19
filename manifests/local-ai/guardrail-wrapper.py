import hashlib
import json
from openai import OpenAI

client = OpenAI(base_url="http://localai:8080/v1", api_key="your-api-key")

def run_with_loop_guard(messages, model="your-model", max_steps=10):
    seen_calls = set()

    for step in range(max_steps):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            # Enforce sampler penalties on every call
            frequency_penalty=0.5,
            presence_penalty=0.3,
        )
        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            return msg.content

        for tool_call in msg.tool_calls:
            call_sig = f"{tool_call.function.name}:{tool_call.function.arguments}"
            call_hash = hashlib.sha256(call_sig.encode()).hexdigest()

            if call_hash in seen_calls:
                # Break the loop by injecting a corrective observation
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": "ERROR: Duplicate tool call detected. Do not repeat this action; try a different approach or conclude."
                })
            else:
                seen_calls.add(call_hash)
                # Execute your actual tool here and append result...

    return "Stopped: Maximum iteration limit reached."
