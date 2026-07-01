from openai import AsyncOpenAI
from dotenv import load_dotenv
load_dotenv()
import os

# 创建千问模型，根据情况选择不同模型，默认model='qwen-plus'
class QwenLLM:
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key = os.environ["DASHSCOPE_API_KEY"], 
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )

    async def inference(self, model='qwen-plus', messages=[],stream=False, enable_search=False, enable_thinking=False):
        try:
            completion =  await self.client.chat.completions.create(
                model=model,
                messages=messages,
                stream=stream,
                # 额外参数配置，enable_search设为True启动联网搜索，enable_thinking表示是否启用思考模式
                extra_body={"enable_search": bool(enable_search),
                            "enable_thinking":bool(enable_thinking)
                            }
            )
            # 非流式返回
            if not stream:
                response = completion.choices[0].message.content
                return response
            # 流式返回
            return completion
        except Exception as e:
            print(f"异步调用错误：{e}")
