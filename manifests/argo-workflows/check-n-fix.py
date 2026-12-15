import os
import json
from kubernetes import client, config
from openai import OpenAI

# 1. Connect to local cluster & local AI
config.load_incluster_config()
v1 = client.CoreV1Api()

ai_client = OpenAI(
    base_url=os.getenv("LLM_ENDPOINT", "http://llama-3-1-8b.ai-inference.svc.cluster.local:8090"),
    api_key="not-needed"
)

def check_and_fix():
    # Find unhealthy pods across namespaces
    pods = v1.list_pod_for_all_namespaces(watch=False)
    for pod in pods.items:
        phase = pod.status.phase
        if phase in ["Failed", "Unknown"] or any(
            cs.state.waiting and cs.state.waiting.reason in ["CrashLoopBackOff", "ImagePullBackOff"]
            for cs in (pod.status.container_statuses or [])
        ):
            ns = pod.metadata.namespace
            name = pod.metadata.name
            events = v1.list_namespaced_event(ns, field_selector=f"involvedObject.name={name}").items
            event_msgs = [e.message for e in events[-3:]]

            prompt = (
                f"Pod {ns}/{name} is failing. Phase: {phase}. Recent events: {event_msgs}. "
                "Respond ONLY in JSON with keys: 'action' ('delete_pod' or 'ignore') and 'reason'."
            )

            resp = ai_client.chat.completions.create(
                model=os.getenv("LLM_MODEL", "phamcs/Llama-3.1-8B-Instruct-Q4_K_M-GGUF"),
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0
            )

            decision = json.loads(resp.choices[0].message.content)
            print(f"[{ns}/{name}] AI Decision: {decision}")

            if decision.get("action") == "delete_pod":
                v1.delete_namespaced_pod(name=name, namespace=ns)
                print(f"Deleted {ns}/{name} to trigger recreation.")

if __name__ == "__main__":
    check_and_fix()
