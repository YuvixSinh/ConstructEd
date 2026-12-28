"""One tiny call per model, to confirm the key works. Costs well under a penny."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from dotenv import load_dotenv

load_dotenv()
import openai

if not os.getenv("OPENAI_API_KEY"):
    sys.exit("OPENAI_API_KEY is empty in .env")
client = openai.OpenAI(timeout=40, max_retries=0)


def check(model):
    try:
        r = client.responses.with_raw_response.create(model=model, input="Say ok", reasoning={"effort": "low"},
                                                      max_output_tokens=500, store=False)
        h = r.headers
        return f"{model}: works | requests/min {h.get('x-ratelimit-limit-requests')} | tokens/min {h.get('x-ratelimit-limit-tokens')}"
    except openai.APIStatusError as e:
        return f"{model}: FAILED {e.status_code} {getattr(e, 'code', None)}"
    except openai.OpenAIError as e:
        return f"{model}: FAILED {type(e).__name__}"


with ThreadPoolExecutor(3) as pool:
    print("\n".join(pool.map(check, ["gpt-6.1-terra", "gpt-6-luna", "gpt-5.4-mini"])))
