import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")
if not api_key:
    raise SystemExit("没读到 DEEPSEEK_API_KEY，请检查 .env 文件")

client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com",
)

MODEL = "deepseek-flash"

# 估算单价：美元 / 每百万 token（按 deepseek-flash 高峰时段官网价填写）
# 官网会调价、高峰低峰价不同，这里统一按高峰价估算，实际以平台账单为准
PRICE_INPUT_PER_M = 0.30
PRICE_OUTPUT_PER_M = 1.20
USD_TO_CNY = 7.1  # 仅用于把估算的美元换成人民币展示


def estimate_cost(prompt_tokens, completion_tokens):
    """根据输入、输出 token 数估算花费，返回 (美元, 人民币)。"""
    usd = (
        prompt_tokens / 1_000_000 * PRICE_INPUT_PER_M
        + completion_tokens / 1_000_000 * PRICE_OUTPUT_PER_M
    )
    return usd, usd * USD_TO_CNY


# 聊天历史：每轮都会把整个列表发给模型
messages = [
    {"role": "system", "content": "回答简洁，用中文。"},
]

total_prompt = 0
total_completion = 0
rounds = 0

print("聊天小工具已启动。输入 exit 退出。")

while True:
    try:
        user_input = input("\n你：").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n已退出。")
        break

    if user_input.lower() in ("exit", "quit"):
        print("已退出，下次见。")
        break
    if not user_input:
        continue

    rounds += 1
    messages.append({"role": "user", "content": user_input})

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            extra_body={"thinking": {"type": "disabled"}},
        )
    except Exception as e:
        # 请求失败：把刚加的问题撤掉，并回退轮数，保持历史干净
        messages.pop()
        rounds -= 1
        print(f"调用失败：{e}")
        continue

    reply = response.choices[0].message.content or ""
    messages.append({"role": "assistant", "content": reply})
    print(f"\nAI：{reply}")

    usage = response.usage
    p_tok = usage.prompt_tokens
    c_tok = usage.completion_tokens
    usd, cny = estimate_cost(p_tok, c_tok)
    total_prompt += p_tok
    total_completion += c_tok
    total_usd, total_cny = estimate_cost(total_prompt, total_completion)

    print(f"[本轮用量] 输入 {p_tok} tokens，输出 {c_tok} tokens，合计 {usage.total_tokens} tokens")
    print(f"[本轮花费] 约 ${usd:.6f}（≈ ¥{cny:.4f}）")
    print(f"[累计 {rounds} 轮] 输入 {total_prompt} tokens，输出 {total_completion} tokens，约 ${total_usd:.6f}（≈ ¥{total_cny:.4f}）")