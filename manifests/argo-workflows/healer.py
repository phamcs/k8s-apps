import os
import json
from datetime import datetime, timezone
from kubernetes import client, config
from openai import OpenAI

# 1. Load in-cluster Kubernetes config
config.load_incluster_config()
v1 = client.CoreV1Api()
apps_v1 = client.AppsV1Api()

# 2. Point OpenAI SDK to your in-cluster or local LocalAI service
ai_client = OpenAI(
    base_url=os.getenv("LOCALAI_URL", "http://qwen-2-5-coder-7b.ai-inference.svc.cluster.local:8090/v1"),
    api_key=os.getenv("LOCALAI_API_KEY", "not-needed"),
)
MODEL_NAME = os.getenv("LOCALAI_MODEL", "qwen-2-5-coder-7b")

# 3. Define strict remediation tools LocalAI is allowed to trigger
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "delete_pod",
            "description": "Delete a crashed or stuck pod so its controller recreates it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "namespace": {"type": "string"},
                    "reason": {"type": "string"}
                },
                "required": ["name", "namespace", "reason"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "rollout_restart_deployment",
            "description": "Trigger a rolling restart of a Deployment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "namespace": {"type": "string"},
                    "reason": {"type": "string"}
                },
                "required": ["name", "namespace", "reason"]
            }
        }
    }
]

def execute_tool(tool_call):
    args = json.loads(tool_call.function.arguments)
    func_name = tool_call.function.name
    print(f"[AI ACTION] {func_name} -> {args}")

    if func_name == "delete_pod":
        v1.delete_namespaced_pod(name=args["name"], namespace=args["namespace"])
    elif func_name == "rollout_restart_deployment":
        now = datetime.now(timezone.utc).isoformat()
        body = {"spec": {"template": {"metadata": {"annotations": {"kubectl.kubernetes.io/restartedAt": now}}}}}
        apps_v1.patch_namespaced_deployment(name=args["name"], namespace=args["namespace"], body=body)

def inspect_and_heal():
    pods = v1.list_pod_for_all_namespaces(watch=False).items
    failing_pods = []

    for pod in pods:
        # Skip system namespaces to prevent accidental disruption
        if pod.metadata.namespace in ["kube-system", "argo"]:
            continue
        for status in (pod.status.container_statuses or []):
            if status.state.waiting and status.state.waiting.reason in ["CrashLoopBackOff", "ImagePullBackOff", "ErrImagePull"]:
                try:
                    logs = v1.read_namespaced_pod_log(pod.metadata.name, pod.metadata.namespace, tail_lines=25)
                except Exception as e:
                    logs = f"Could not fetch logs: {e}"

                failing_pods.append({
                    "pod": pod.metadata.name,
                    "namespace": pod.metadata.namespace,
                    "reason": status.state.waiting.reason,
                    "logs": logs
                })

    if not failing_pods:
        print("Cluster healthy. No failing pods detected.")
        return

    prompt = f"Analyze these failing Kubernetes pods and call a remediation tool ONLY if a restart/delete will resolve the transient issue:\n{json.dumps(failing_pods, indent=2)}"

    response = ai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a cautious Kubernetes SRE assistant. Only use provided tools when safe."},
            {"role": "user", "content": prompt}
        ],
        tools=TOOLS,
        tool_choice="auto"
    )

    message = response.choices[0].message
    if message.tool_calls:
        for call in message.tool_calls:
            execute_tool(call)
    else:
        print(f"[AI ADVICE ONLY] {message.content}")

if __name__ == "__main__":
    inspect_and_heal()
