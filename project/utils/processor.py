import os
import json
from openai import OpenAI
from utils.medical_kg_importer import MedicalGraph
from utils.reranker import MedicalReranker

class MedicalProcessor:
    def __init__(
        self,
        apikey=os.getenv("DASHSCOPE_API_KEY"),
        baseurl="https://dashscope.aliyuncs.com/compatible-mode/v1",
        model="qwen3-max-2025-09-23"
    ):
        """
        在内部完成所有初始化，不污染 ai.py 的结构
        """
        # 1. 初始化大模型客户端（用于提取三元组）
        self.client = OpenAI(
            api_key=apikey,
            base_url=baseurl,
        )
        self.model_name = model

        # 2. 初始化图数据库连接
        self.kg = MedicalGraph()

        # 3. 初始化语义重排器
        self.reranker = MedicalReranker(apikey=apikey)

    def _extract_symptoms(self, query):
        """
        内部私有方法：利用 LLM 提取标准化症状三元组
        """
        prompt = f"""
            你是一名资深临床医学专家。请从用户问题中提取标准化医学实体。
            要求：
            1. 必须将用户的口语描述转化为【标准医学术语】存入 "original" 字段（例如：“胸口像大石头压着” -> “压榨性胸痛”；“憋气” -> “胸闷”）。 
            2. 提取维度： 
            - location（部位）：具体发病部位，如“胸部”，“头部”，“颅内”没有就填入空字串。 
            - finding（表现）：具体的病症表现，如“疼痛”，“发烧”，“咳嗽”等。 
            - quality（性质）：具体发病性质，如“慢性”、“急性”、“压榨性”，“心梗”等。
            - system（如神经系统、心血管系统、呼吸系统）
            - red_flag（true/false，是否为高危症状）
            3. red_flag 判断规则：
            - 包含“突发、剧烈、撕裂样、压榨性、爆裂样”等性质 → true
            - 涉及“意识障碍、昏迷、呼吸困难、抽搐、休克” → true
            - 头痛 + 颈项强直 → true
            - 胸痛 + 放射痛或出汗 → true
            - 其他普通症状 → false
            4. 如果多个症状组合构成危险信号，请在其中标记 red_flag=true。
            用户问题: "{query}"
            输出示例：
            [
                {{"original": "压榨性胸痛", "location": "胸部", "finding": "疼痛", "quality": "压榨性", "system": "心血管系统", "red_flag": true}},
                如个用户中有既往病史，请将其作为 type: history 提取。但是当前用户状态明显与用户提出的问题不符合时请忽略。
                例如用户是成人，但是用户问题是关于“儿童”方面，就不需要提取既往病史信息。
                # 示例：
                {{"original": "高血压", "location": "心血管", "finding": "血压高", "quality": "慢性", "type": "history"}}
            ]
            """
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1
            )
            content = response.choices[0].message.content.strip()
            # 兼容 Markdown 格式清理
            if "```" in content:
                content = content.split("```")[1].replace("json", "").strip()
            return json.loads(content)
        except Exception as e:
            print(f"[Processor] 提取失败: {e}")
            return []

    def get_grounded_context(self, query):
            """
            核心流：提取 -> 检索 -> 重排 -> 格式化资料
            """
            # 1. 提取三元组
            extracted_symptoms = self._extract_symptoms(query)
            print("[Processor] 提取三元组：", extracted_symptoms)

     
            # 2. 混合召回策略
            # A路：基于 LLM 提取的标准化关键词检索
            results_a = []
            # results_a = self.kg.search_medical_knowledge(extracted_symptoms) if extracted_symptoms else []
            # if results_a:
            #     print("----成功使用了LLM进行三元组提取并检索到参考资料：", results_a[:5])
            
            # B路：进行全文模糊检索（兜底逻辑：高召回率）
            # print("[Processor] 进行全文模糊检索问题：", expanded_query)
            results_b = self.kg.search_medical_knowledge_flexible(extracted_symptoms)
            if results_b:
                print("----成功使用了全文模糊检索并检索到参考资料：", results_b[:5])
            
            # 3. 合并与去重
            # 将两路候选集放在一起，交给 Reranker 去做最后的终审
            combined_dict = {}
            for res in (results_a + results_b):
                name = res['name']
                if name not in combined_dict:
                    combined_dict[name] = res
                else:
                    # 如果两路都中了，分数翻倍或相加，确保核心地位
                    combined_dict[name]['score'] = combined_dict[name].get('score', 0) + res.get('score', 0)

            combined = list(combined_dict.values())
            
            if not combined:
                return ""

            # 4. 进行语义重排
            # 这样即使“新生儿”类疾病命中症状多，重排器也会发现成人描述与儿科疾病的语义不符
            reranked_results = self.reranker.rerank(query, list(combined), top_n=3)

            # 5. 组装成“参考资料”字符串
            context_str = "\n--- 知识图谱参考资料 (语义重排后) ---\n"
            for item in reranked_results:
                context_str += (
                    f"【匹配疾病】：{item['name']}\n"
                    f"【综合权重分】：{item.get('hybrid_score', 0):.4f}\n" # 改为显示混合分
                    f"【语义相关度】：{item.get('rerank_score', 0):.4f}\n"
                    f"【疾病简介】：{item['desc']}\n"
                    f"【常用药物】：{', '.join(item['drugs'])}\n"
                    f"【建议检查】：{', '.join(item['checks'])}\n"
                    f"【预防措施】：{item['prevent']}\n"
                    "--------------------------\n"
                )
            
            # 调试信息
            print("Processor成功使用了GraphRAG并完成重排得到参考资料：", context_str)
            return context_str

    def close(self):
        """释放数据库连接"""
        self.kg.close()