"""Deterministic offline SDK contract double. No external network or model calls."""
import json
import sys

sys.path.insert(0, "/")
import gate


def simulate(key, method, path, raw):
    gate.require(key == b"offline.fixture-no-provider-secret")
    if method == "GET":
        methods = ["embedContent"] if path.endswith(gate.EMBED) else ["generateContent"]
        return 200, json.dumps({"name": path[4:], "supportedGenerationMethods": methods}).encode()
    data = json.loads(raw)
    if "requests" in data:
        vectors = []
        for row in data["requests"]:
            text = gate.text_part(row["content"]).lower()
            vector = [0.0] * 1536
            vector[2 if "neptune" in text else 1 if "archive" in text else 0] = 1.0
            vectors.append({"values": vector})
        return 200, json.dumps({"embeddings": vectors}).encode()
    question = gate.text_part(data["contents"][-1]).split("Question:")[-1]
    answer = "37 days [1]" if "archive" in question else "PINEAPPLE-TELESCOPE-7 [1]"
    parts = {"role": "model", "parts": [{"text": answer}]}
    response = {"candidates": [{"content": parts, "finishReason": "STOP", "index": 0}]}
    return 200, ("data: " + json.dumps(response) + "\n\n").encode()


if __name__ == "__main__":
    gate.serve(simulate)
