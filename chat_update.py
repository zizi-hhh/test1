import os

from dotenv import load_dotenv
from openai import OpenAI

MODEL = "deepseek-flash"

# 最多保留最近多少轮对话（1 轮 = 你的一句 + AI 的一句）
MAX_TURNS = 2

# 估算单价：美元 / 每百万 token（按 deepseek-flash 高峰时段官网价填写）
PRICE_INPUT_PER_M = 0.30
PRICE_OUTPUT_PER_M = 1.20
USD_TO_CNY = 7.1

SYSTEM_PROMPT = "你是一个耐心的编程入门老师，回答简洁，用中文。"


def estimate_cost(prompt_tokens, completion_tokens):
    """根据输入、输出 token 数估算花费，返回 (美元, 人民币)。"""
    usd = (
        prompt_tokens / 1_000_000 * PRICE_INPUT_PER_M
        + completion_tokens / 1_000_000 * PRICE_OUTPUT_PER_M
    )
    return usd, usd * USD_TO_CNY


def trim_messages(messages, max_turns=MAX_TURNS):
    """保留所有 system 消息 + 最近 max_turns 轮对话，丢掉更早的。

    1 轮 = 用户一句 + AI 一句，所以对话消息最多 max_turns * 2 条。
    """
    system_messages = [m for m in messages if m["role"] == "system"]
    dialog = [m for m in messages if m["role"] != "system"]

    limit = max_turns * 2
    if len(dialog) > limit:
        dialog = dialog[-limit:]
        # 切完若第一条是 AI 的回答，说明提问被切掉了，把它也去掉
        if dialog and dialog[0]["role"] == "assistant":
            dialog = dialog[1:]

    return system_messages + dialog


def main():
    load_dotenv()

    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise SystemExit("没读到 DEEPSEEK_API_KEY，请检查 .env 文件")

    client = OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com",
    )

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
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

        # ★ 每次发请求前先裁剪历史：太长的旧对话会被丢掉
        before = len(messages)
        messages = trim_messages(messages)
        dropped = before - len(messages)
        if dropped > 0:
            print(f"[提示] 对话太长了，已自动丢掉最早的 {dropped} 条消息，只保留最近 {MAX_TURNS} 轮。")

        sent_count = len(messages)

        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                extra_body={"thinking": {"type": "disabled"}},
            )
        except Exception as e:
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

        print(f"[本轮用量] 输入 {p_tok} tokens，输出 {c_tok} tokens，合计 {usage.total_tokens} tokens（本次发送 {sent_count} 条消息，含 system）")
        print(f"[本轮花费] 约 ${usd:.6f}（≈ ¥{cny:.4f}）")
        print(f"[累计 {rounds} 轮] 输入 {total_prompt} tokens，输出 {total_completion} tokens，约 ${total_usd:.6f}（≈ ¥{total_cny:.4f}）")


if __name__ == "__main__":
    main()