import os
import requests
import json

class MedicalReranker:
    def __init__(self, apikey=None):
        # 优先使用传入的 key，否则从环境变量读取
        self.api_key = apikey or os.getenv("DASHSCOPE_API_KEY")
        self.url = 'https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank'
        self.model = "qwen3-rerank"

    def rerank(self, query, passages, top_n=3):
            if not passages:
                return []

            # 1. 获取所有检索结果的原始分值，用于归一化
            # 因为 Lucene 分数（如 646）和 Rerank 分数（0-1）不在一个量级
            raw_scores = [p.get('score', 0) for p in passages]
            max_raw = max(raw_scores) if raw_scores else 1
            min_raw = min(raw_scores) if raw_scores else 0
            
            # 2. 构造 API 请求，参考说明模型调用
            documents = [f"{p['name']}: {p['desc']}" for p in passages]
            payload = {
                "model": self.model,
                "input": {"query": query, "documents": documents},
                "parameters": {"return_documents": False, "top_n": len(passages)} # 先全部重排，再融合
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            try:
                response = requests.post(self.url, headers=headers, data=json.dumps(payload))
                response_data = response.json()
                results = response_data.get("output", {}).get("results", [])

                # 3. 混合评分逻辑
                combined_results = []
                for res in results:
                    idx = res['index']
                    semantic_score = res['relevance_score'] # 语义分 (0~1)
                    
                    # 获取原数据
                    item = passages[idx]
                    
                    # 归一化 Lucene 分数 (Min-Max Normalization)
                    # 这样 646 分会变成接近 1.0，而 140 分会变成接近 0.2
                    lucene_score = item.get('score', 0)
                    norm_lucene = (lucene_score - min_raw) / (max_raw - min_raw + 1e-6)
                    
                    # 混合策略：0.5 * 检索分 + 0.5 * 语义分
                    # 这里的比例可以根据你的业务微调。既然你想要特殊情况：“压榨性疼痛”权重生效，可以加大检索分的占比
                    final_score = (0.5 * norm_lucene) + (0.5 * semantic_score)
                    
                    item['rerank_score'] = semantic_score
                    item['hybrid_score'] = final_score
                    combined_results.append(item)

                # 4. 根据混合分数重新排序，并取 top_n
                combined_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
                return combined_results[:top_n]

            except Exception as e:
                print(f"[Reranker Exception] {e}")
                return passages[:top_n]