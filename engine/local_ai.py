"""Local Ollama JSON inference; no cloud fallback."""
import json
import os
import urllib.request

def infer(messages, vision=False):
    model = os.getenv("RONY_VISION_MODEL", "qwen2.5vl:7b") if vision else os.getenv("RONY_TEXT_MODEL", "qwen2.5:7b")
    converted = []
    for message in messages:
        content = message["content"]
        item = {"role": message["role"]}
        if isinstance(content, list):
            item["content"] = "\n".join(x["text"] for x in content if x["type"] == "text")
            item["images"] = [x["image_url"]["url"].split(",", 1)[1] for x in content if x["type"] == "image_url"]
        else:
            item["content"] = content
        converted.append(item)
    payload = {"model": model, "messages": converted, "stream": False, "format": "json", "options": {"temperature": 0.2}}
    request = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=900) as response:
        result = json.loads(json.load(response)["message"]["content"])
    if not isinstance(result, dict):
        raise ValueError("Expected JSON object")
    return result
