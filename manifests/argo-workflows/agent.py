import os
from kubernetes import client, config
from openai import OpenAI

def main():
    # Load in-cluster Kubernetes credentials
    config.load_incluster_config()
    v1 = client.CoreV1Api()

    # Example: Fetch failed or warning events in a target namespace
    namespace = os.getenv("TARGET_NAMESPACE", "default")
    pods = v1.list_namespaced_pod(namespace=namespace)

    pod_statuses = [
        f"{pod.metadata.name}: {pod.status.phase}"
        for pod in pods.items
    ]
    summary_input = "\n".join(pod_statuses)

    # Pass cluster state to your AI model
    ai_client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL", "http://qwen-2-5-coder-7b.ai-inference.svc.cluster.local:8090") # Supports local Ollama/vLLM endpoints
    )

    response = ai_client.chat.completions.create(
        model=os.getenv("AI_MODEL", "qwen-2-5-coder-7b"),
        messages=[
            {"role": "system", "content": "You are a Kubernetes operations assistant. Summarize pod health concisely."},
            {"role": "user", "content": f"Analyze these pod statuses in namespace '{namespace}':\n{summary_input}"}
        ]
    )

    print(response.choices[0].message.content)

if __name__ == "__main__":
    main()
