export default function (pi) {
  pi.registerProvider("omarchy-local", {
    "name": "Omarchy local model",
    "apiKey": "none",
    "api": "openai-completions",
    "models": [{
      "type": "chat",
      "id": "inkling-2-mini-q8-cuda-matrix",
      "name": "Inkling 2 Mini",
      "baseUrl": "http://127.0.0.1:39676/v1",
      "reasoning": true,
      "input": ["text", "image"],
      "cost": { "input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0 },
      "contextWindow": 65536,
      "maxTokens": 16384
    }]
  });
}
