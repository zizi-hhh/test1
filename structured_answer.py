import json
import os

from dotenv import load_dotenv
from openai import OpenAI

MODEL = "deepseek-flash"
MAX_ATTEMPTS = 3

SYSTEM_PROMPT = """你是一个耐心的编程入门老师。
请回答问题，并且只输出一个 JSON 对象，不要输出 Markdown 代码块标记或任何额外文字。
JSON 必须严格包含以下字段：
- "title": 字符串，不超过 20 个汉字
- "summary": 字符串，2~3 句话的摘要
- "points": 字符串数组，恰好 3 个要点
格式示例：{"title": "...", "summary": "...", "points": ["...", "...", "..."]}
"""


def validate_answer(data):
    """检查解析后的数据是否符合约定格式；合格返回 None，不合格返回错误原因。"""
    if not isinstance(data, dict):
        return "顶层必须是 JSON 对象 {...}"
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        return "title 必须是非空字符串"
    summary = data.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        return "summary 必须是非空字符串"
    points = data.get("points")
    if not isinstance(points, list) or not all(isinstance(p, str) and p.strip() for p in points):
        return "points 必须是字符串数组"
    if len(points) != 3:
        return f"points 必须恰好有 3 个要点，现在是 {len(points)} 个"
    return None


def parse_answer(text):
    """把模型输出解析成字典并校验。返回 (data, error)，二者只有一个不为 None。"""
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None, "输出不是合法的 JSON"
    error = validate_answer(data)
    if error:
        return None, error
    return data, None


def ask_structured(client, question, max_attempts=MAX_ATTEMPTS):
    """要求模型按固定格式回答；不合格就把错误原因告诉它并重试。返回 (data, 实际尝试次数)。"""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    last_error = ""

    for attempt in range(1, max_attempts + 1):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            response_format={"type": "json_object"},
            extra_body={"thinking": {"type": "disabled"}},
        )
        text = response.choices[0].message.content or ""
        data, error = parse_answer(text)

        if error is None:
            return data, attempt

        last_error = error
        print(f"[第 {attempt} 次] 格式不合格：{error}，准备重试…")
        # 把不合格的回答和错误原因放回对话，让模型知道要改什么
        messages.append({"role": "assistant", "content": text})
        messages.append(
            {
                "role": "user",
                "content": f"上次输出不合格：{error}。请重新只输出一个符合要求的 JSON 对象。",
            }
        )

    raise RuntimeError(f"连续 {max_attempts} 次都没有得到合格格式，最后一次错误：{last_error}")


def main():
    load_dotenv()

    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise SystemExit("没读到 DEEPSEEK_API_KEY，请检查 .env 文件")

    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")

    question = input("请输入问题（直接回车则用示例问题）：").strip()
    if not question:
        question = "什么是 Python 的列表？"

    try:
        data, attempts = ask_structured(client, question)
    except Exception as e:
        print("失败：", e)
        return

    print(f"\n（共尝试 {attempts} 次，拿到合格格式）\n")
    print("标题：", data["title"])
    print("摘要：", data["summary"])
    print("三个要点：")
    for i, point in enumerate(data["points"], start=1):
        print(f"  {i}. {point}")


if __name__ == "__main__":
    main()