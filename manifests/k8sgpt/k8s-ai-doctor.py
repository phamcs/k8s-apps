import os
import json
from kubernetes import client, config
from openai import OpenAI

# Load in-cluster Kubernetes config
config.load_incluster_config()
v1 = client.CoreV1Api()
apps_v1 = client.AppsV1Api()

# Point to your OpenAI-compatible endpoint (e.g., local vLLM or OpenAI)
ai_client = OpenAI(
    base_url=os.getenv("LLM_BASE_URL", "http://qwen-2-5-coder-7b.ai-inference.svc.cluster.local"),
    api_key=os.getenv("LLM_API_KEY", "dummy-key"),
)

def get_unhealthy_pods(namespace="default"):
    issues = []
    pods = v1.list_namespaced_pod(namespace=namespace)
    for pod in pods.items:
        for status in (pod.status.container_statuses or []):
            if status.state.waiting and status.state.waiting.reason in ["CrashLoopBackOff", "ImagePullBackOff"]:
                logs = ""
                try:
                    logs = v1.read_namespaced_pod_log(pod.metadata.name, namespace, tail_lines=30)
                except Exception:
                    logs = "Could not fetch logs."

                issues.append({
                    "pod_name": pod.metadata.name,
                    "namespace": namespace,
                    "reason": status.state.waiting.reason,
                    "logs": logs
                })
    return issues

def ask_ai_for_remediation(issue):
    prompt = f"""
    Analyze this failing Kubernetes pod and decide the safest remediation.
    Pod: {issue['pod_name']} in {issue['namespace']}
    Reason: {issue['reason']}
    Logs: {issue['logs']}

    Respond ONLY in JSON with keys:
    - "action": one of ["delete_pod", "ignore"]
    - "reason": short explanation
    """
    response = ai_client.chat.completions.create(
        model=os.getenv("LLM_MODEL", "Qwen/Qwen2.5-Coder-7B-Instruct"),
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0.0
    )
    return json.loads(response.choices[0].message.content)

def main():
    target_ns = os.getenv("TARGET_NAMESPACE", "default")
    issues = get_unhealthy_pods(target_ns)

    for issue in issues:
        print(f"Found issue: {issue['pod_name']} ({issue['reason']})")
        decision = ask_ai_for_remediation(issue)
        print(f"AI Decision: {decision}")

        if decision.get("action") == "delete_pod":
            print(f"Deleting pod {issue['pod_name']} to trigger recreation...")
            v1.delete_namespaced_pod(name=issue["pod_name"], namespace=target_ns)

if __name__ == "__main__":
    main()
