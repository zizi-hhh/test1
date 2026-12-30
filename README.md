# 大模型命令行聊天工具
## 项目简介
本项目基于 DeepSeek API 开发，是一个命令行对话小程序。

## 环境依赖
Python 版本：3.10 及以上
安装依赖包：
pip install openai python-dotenv

## 项目配置
在项目根目录新建.env文件，写入你的 DeepSeek API 密钥
新建.gitignore文件，内容如下，防止密钥和缓存上传至 GitHub
.env
__pycache__/
*.pyc
## 运行步骤
创建并激活虚拟环境
运行主程序 python chat_update.py
在控制台输入内容和AI聊天，输入exit退出程序

## 项目功能
调用 DeepSeek 大模型 API，成功获取 AI 返回结果
支持多轮连续对话，自动维护聊天上下文
每一轮对话打印 token 消耗，估算本轮和累计花费
对话历史自动截断：对话过长时丢弃最早的对话，保留 system 系统提示词

## 运行截图
![alt text](image.png)