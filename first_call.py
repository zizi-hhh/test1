import os
from dotenv import load_dotenv
from openai import OpenAI

# 读取 .env 里面的密钥
load_dotenv()
api_key = os.getenv("DEEPSEEK_API_KEY")

# 构造客户端，指定 DeepSeek 的地址
client = OpenAI(
    api_key=api_key,
    base_url="https://api.deepseek.com"
)

# 发请求
resp = client.chat.completions.create(
    model="deepseek-flash",
    #发给模型的对话列表，就是上下文
    messages=[
        {"role": "system", "content": "你是一个耐心的老师"},
        {"role": "user", "content": "解释什么是 API"}
    ]
)

# 取出回答
answer = resp.choices[0].message.content
print(answer)
