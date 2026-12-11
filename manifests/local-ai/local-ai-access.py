import subprocess
import time
from openai import OpenAI

# Connect to llama-server's OpenAI-compatible endpoint
client = OpenAI(base_url="http://localhost:8080/v1", api_key="not-needed")

def diagnose_logs(log_chunk: str) -> str:
    response = client.chat.completions.create(
        model="local-model",
        temperature=0.1,
        messages=[
            {
                "role": "system",
                "content": "You are an SRE assistant. Analyze the following cluster logs, identify the root cause, and provide the exact fix in 3 bullet points."
            },
            {"role": "user", "content": log_chunk}
        ]
    )
    return response.choices[0].message.content

# Example: Stream Kubernetes warning events and trigger diagnosis
cmd = ["kubectl", "get", "events", "-A", "--field-selector", "type=Warning", "-w"]
process = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)

for line in process.stdout:
    if any(err in line for err in ["BackOff", "Failed", "Unhealthy", "OOMKilled"]):
        print(f"Detected issue: {line.strip()}")
        diagnosis = diagnose_logs(line)
        print(f"--- AI Diagnosis ---\n{diagnosis}\n")
        time.sleep(5)  # Basic rate limit to avoid flooding llama-server
