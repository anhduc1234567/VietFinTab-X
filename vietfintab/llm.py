"""LLM reconstruction back ends. API keys come from the environment or .env, never from code."""
import json
import os
import time
import urllib.request


def call_gemini(model, system, user, temperature):
    from google import genai
    from google.genai import types
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        raise SystemExit("Set GEMINI_API_KEY or GOOGLE_API_KEY (environment or pdf_to_md/.env).")
    client = genai.Client(api_key=key)
    cfg = types.GenerateContentConfig(system_instruction=system,
                                      **({"temperature": temperature} if temperature is not None else {}))
    resp = client.models.generate_content(model=model, contents=user, config=cfg)
    um = resp.usage_metadata
    usage = {"input_tokens": getattr(um, "prompt_token_count", None),
             "output_tokens": getattr(um, "candidates_token_count", None),
             "thinking_tokens": getattr(um, "thoughts_token_count", None),
             "total_tokens": getattr(um, "total_token_count", None)}
    return resp.text or "", usage


def call_ollama(model, system, user, temperature):
    key = os.environ.get("OLLAMA_API_KEY")
    if not key:
        raise SystemExit("Set OLLAMA_API_KEY in the environment.")
    body = {"model": model, "stream": False,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if temperature is not None:
        body["options"] = {"temperature": temperature}
    req = urllib.request.Request(os.environ.get("OLLAMA_HOST", "https://ollama.com") + "/api/chat",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=300) as r:
        out = json.loads(r.read())
    usage = {"input_tokens": out.get("prompt_eval_count"), "output_tokens": out.get("eval_count")}
    return out["message"]["content"], usage


def with_retries(fn, retries):
    last = None
    for attempt in range(retries + 1):
        try:
            text, usage = fn()
            return text, usage, attempt
        except SystemExit:
            raise
        except Exception as exc:  # network / quota / server error
            last = exc
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"LLM call failed after {retries + 1} attempts: {last}")
