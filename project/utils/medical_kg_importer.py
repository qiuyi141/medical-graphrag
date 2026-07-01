import json
import os
from neo4j import GraphDatabase
from tqdm import tqdm


class MedicalGraph:
    def __init__(self):
        # 将 IP 改为docker容器中使用，直接访问应该为：
        self.uri = "bolt://host.docker.internal:7687"
        self.auth = ("neo4j", "qy237141")
        # 官方驱动更适合 Python 3.12
        self.driver = GraphDatabase.driver(self.uri, auth=self.auth)

    def close(self):
        self.driver.close()

    def import_data(self, data_path):
        """解析JSON并导入数据"""
        if not os.path.exists(data_path):
            print(f"文件 {data_path} 不存在")
            return

        with open(data_path, 'r', encoding='utf-8') as f:
            content = f.read().strip()
            # 兼容处理你的特殊 JSON 格式
            records = content.split('}\n{')
            processed_data = []
            for r in records:
                if not r.startswith('{'): r = '{' + r
                if not r.endswith('}'): r = r + '}'
                processed_data.append(json.loads(r))

        print(f"开始导入 {len(processed_data)} 条疾病数据...")
        
        with self.driver.session() as session:
            for data in tqdm(processed_data):
                # 使用事务函数导入，效率更高且更安全
                session.execute_write(self._create_elements, data)

    @staticmethod
    def _create_elements(tx, data):
        """
        此函数被 session.execute_write 调用。
        tx: 事务对象，保证这一组操作要么全部成功，要么全部失败。
        data: 传入的单条疾病 JSON 对象（字典格式）。
        """

        # --- 1. 处理疾病节点 (中心节点) ---
        # MERGE 作用：如果数据库里已有同名的疾病，就更新它；如果没有，就创建一个新的。
        # $name, $desc 等是占位符，由后方的参数列表填充，能防止特殊字符导致的报错。
        disease_query = """
        MERGE (d:Disease {name: $name})
        SET d.desc = $desc, d.prevent = $prevent, d.cause = $cause
        """
        tx.run(disease_query, 
            name=data['name'], 
            desc=data.get('desc',''),    # .get() 保证如果字段缺失，程序不会崩溃
            prevent=data.get('prevent',''), 
            cause=data.get('cause',''))

        # --- 2. 处理症状及其关系 ---
        # 逻辑：先通过 MATCH 找到刚才创建的疾病节点，再 MERGE 症状节点，最后 MERGE 两者之间的边。
        for s_name in data.get('symptom', []):
            tx.run("""
            MATCH (d:Disease {name: $d_name})       // 找到这个病
            MERGE (s:Symptom {name: $s_name})       // 创建/定位这个症状
            MERGE (d)-[:HAS_SYMPTOM]->(s)           // 连线：疾病 -> 拥有症状 -> 症状
            """, d_name=data['name'], s_name=s_name)

        # --- 3. 处理检查项目及其关系 ---
        # 逻辑：建立“疾病 -> 需要检查 -> 检查项”的三元组。
        for c_name in data.get('check', []):
            tx.run("""
            MATCH (d:Disease {name: $d_name})
            MERGE (c:Check {name: $c_name})         // 创建检查项目节点
            MERGE (d)-[:NEED_CHECK]->(c)            // 连线：NEED_CHECK 关系
            """, d_name=data['name'], c_name=c_name)

        # --- 4. 处理药物及其关系 (去重合并) ---
        # 逻辑：把“常用药”和“推荐药”放到一个集合里，避免重复创建同一条边。
        drugs = set(data.get('common_drug', []) + data.get('recommand_drug', []))
        for dr_name in drugs:
            tx.run("""
            MATCH (d:Disease {name: $d_name})
            MERGE (dr:Drug {name: $dr_name})        // 创建药物节点
            MERGE (d)-[:HAS_DRUG]->(dr)             // 连线：HAS_DRUG 关系
            """, d_name=data['name'], dr_name=dr_name)

    def query_by_symptoms(self, symptoms):
        """测试查询：根据多个症状推导可能的疾病"""
        with self.driver.session() as session:
            query = """
            MATCH (d:Disease)-[:HAS_SYMPTOM]->(s:Symptom)
            WHERE s.name IN $symptoms
            WITH d, count(s) as rel_count // 统计：针对每个疾病，数数命中了几个症状
            ORDER BY rel_count DESC
            RETURN d.name as disease, rel_count as match_score
            LIMIT 5
            """
            result = session.run(query, symptoms=symptoms)
            return [record.data() for record in result]
    
    # --- 核心检索方法1：---
    # 直接检索匹配，在方法2中使用了混合检索(检索更好)，有点多余
    def search_medical_knowledge(self, symptoms):
        """
        根据识别出的症状列表，抓取最相关的医学背景。
        返回格式：[{name, desc, prevent, drugs, checks, score}, ...]
        """
        if not symptoms:
            return []

        with self.driver.session() as session:
            # 高级 Cypher：匹配症状并聚合该疾病的所有相关信息
            query = """
            MATCH (d:Disease)-[:HAS_SYMPTOM]->(s:Symptom)
            WHERE s.name IN $symptoms
            WITH d, count(s) as score
            ORDER BY score DESC LIMIT 3
            
            // 使用 OPTIONAL MATCH 抓取关联节点，并用 collect 聚合成列表
            OPTIONAL MATCH (d)-[:HAS_DRUG]->(dr:Drug)
            OPTIONAL MATCH (d)-[:NEED_CHECK]->(c:Check)
            
            RETURN d.name as name, 
                   d.desc as desc, 
                   d.prevent as prevent,
                   collect(distinct dr.name) as drugs,
                   collect(distinct c.name) as checks,
                   score
            """
            result = session.run(query, symptoms=symptoms)
            return [record.data() for record in result]
    

    def build_weighted_query(self, symptoms):
        # 1. 自定义权重表：建立临床优先级（全部使用整数）
        custom_weight_map = {
            # --- [核心高危：分秒必争] ---
            "压榨性疼痛": 1000, "压榨性胸痛": 1000, "濒死感": 1000, 
            "粉红色泡沫痰": 1000, "板状腹": 1000, "撕裂样疼痛": 1000,
            "喷射状呕吐": 1000, "大出血": 1000, "昏迷": 1000, "窒息": 1000,
            "心前区疼痛": 1000, "突发意识障碍": 1000,
            "呼吸困难": 800, "意识丧失": 800, "端坐呼吸": 800, "剧烈腹痛": 800,
            "爆裂样头痛": 1000, "颈部强直": 1000,

            # --- [重要诊断体征：指向明确] ---
            "放射痛": 500, "反跳痛": 500, "麦氏点压痛": 500,
            "柏油样便": 500, "脓血便": 500, "黄疸": 400, "水肿": 300,
            "咳血": 500, "呕血": 500, "血尿": 500, "偏瘫": 500,
            "休克": 500, "心悸": 200, "抽搐": 300,

            # --- [常见急性症状：中等权重] ---
            "流涕": 100, "鼻塞": 100, "咽痛": 100, "咳嗽": 100, 
            "咳痰": 50, "发热": 80, "高热": 100, "寒战": 100,

            # --- [低特异性症状：噪音源] ---
            "胸闷": 5, "气短": 2, "头晕": 5, "头痛": 5, "乏力": 1, 
            "不适": 1, "恶心": 5, "呕吐": 2, "腹泻": 2, "麻木": 2
        }

        query_parts = []

        for sym in symptoms:
            original = sym.get('original', '')
            finding = sym.get('finding', '')
            quality = sym.get('quality', '')
            location = sym.get('location', '')
            is_red_flag = sym.get('red_flag', False)
            is_history = sym.get('type') == 'history'

            # --- 确定原始术语 (Original) 的权重 ---
            # 1. 精确匹配权重
            if original in custom_weight_map:
                orig_weight = custom_weight_map[original]
            else:
                orig_weight = 50  # 不在 map 中的默认权重

            # 既往史降权处理
            if is_history:
                orig_weight = 20
                query_parts.append(f'("{original}")^{orig_weight}')
                continue # 既往史通常不参与复杂的组合检索

            # 2. 输出原始术语（带引号精确匹配 + 分词模糊匹配）
            query_parts.append(f'("{original}"~5)^{orig_weight}')
            query_parts.append(f'({original})^{orig_weight * 0.85}')

            # --- 性质 (Quality) 与 表现 (Finding) 组合 ---
            if quality and finding:
                # 逻辑：如果是 Red Flag，组合权重 = 原始权重*1.5；否则为原始权重的 0.8
                qf_weight = orig_weight * 1.5 if is_red_flag else int(orig_weight * 0.8)
                # 表现为 (+性质 +表现)
                query_parts.append(f'(+{quality} +{finding})^{qf_weight}')

            # --- 部位 (Location) 与 表现 (Finding) 组合 ---
            if location and finding:
                # 去掉“部”、“腔”、“系统”等词语
                loc_short = location.replace("部", "").replace("腔", "").replace("系统", "")
                if loc_short:
                    # 逻辑：部位约束权重通常设为组合检索的 0.6 倍，避免喧宾夺主
                    loc_f_weight = int((orig_weight if is_red_flag else int(orig_weight * 0.8)) * 0.6)
                    # 表现为 (+部位简词 +表现)
                    query_parts.append(f'(+{loc_short} +{finding})^{loc_f_weight}')
        
        # 按理来说病症之间用AND连接，但是召回率（Recall）断崖式下跌
        return " OR ".join(query_parts)


    # --- 核心检索方法2：---
    # 模糊匹配
    def search_medical_knowledge_flexible(self, symptoms):
        if not symptoms:
            return []

        # 1. 对症状进行分词/清洗，确保传给 Lucene 的是干净的词组
        query_str = self.build_weighted_query(symptoms)
        print("============================================================")
        # 当你传入 (压榨性疼痛)^100 OR ...，Lucene 会在计算出的原始 BM25 分数基础上直接乘以 100。
        # 而当你传入 ("压榨性疼痛")，只会匹配到 "压榨性疼痛" 这个词组。而 压榨性疼痛 会匹配到 "压榨" 和 "疼痛"(默认分词)
        print("全文模糊匹配字段：", query_str)
        
        # 2. 核心 Cypher：通过索引找病，通过关系找药/检查
        cypher = """
        CALL db.index.fulltext.queryNodes("diseaseFulltextIndex", $search_term) YIELD node, score
        WITH node, score
        LIMIT 10
        
        // 关键：这里改用关系查询，因为数据是在关系上的，而不是节点属性上
        OPTIONAL MATCH (node)-[:HAS_DRUG]->(dr:Drug)
        OPTIONAL MATCH (node)-[:NEED_CHECK]->(c:Check)
        
        RETURN node.name as name, 
            node.desc as desc, 
            node.prevent as prevent, 
            collect(distinct dr.name) as drugs,
            collect(distinct c.name) as checks,
            score as search_score
        """
        
        with self.driver.session() as session:
            # 注意：这里的参数名为 search_term，防止命名冲突
            # 当你的长句进入检索系统时，Lucene 会将其切分为多个 Token（词项）。
            results = session.run(cypher, search_term=query_str)
            items = []
            for record in results:
                items.append({
                    "name": record["name"],
                    "desc": record["desc"] or "暂无描述",
                    "prevent": record["prevent"] or "暂无预防措施",
                    "drugs": record["drugs"], # collect 已经保证了它是列表
                    "checks": record["checks"],
                    "score": record["search_score"]
                })
            return items

    def check_db_empty(self):
        """检查数据库是否为空"""
        with self.driver.session() as session:
            result = session.run("MATCH (n) RETURN count(n) AS count")
            return result.single()["count"] == 0

# --- 测试运行 ---
if __name__ == "__main__":
    handler = MedicalGraph()
    try:
        # --- 关键步骤：先确认数据文件路径并执行导入 ---
        # 假设你的数据在容器内的 /app/data/medical.json
        data_file = "/app/data/medical.json" 
        
        print("开始检查数据文件...")
        # 自动化判断：只有库为空时才导入
        if handler.check_db_empty():
            print("检测到数据库为空，开始首次导入...")
            if os.path.exists(data_file):
                handler.import_data(data_file) # 这一步必须执行且不报错，数据库才有数据
                print("导入完成！")
            else:
                print(f"错误：找不到文件 {data_file}")
        else:
            print("数据库已有数据，跳过导入步骤直接查询。")
 
        # --- 然后再执行查询 ---
        test_symptoms = ["呼吸困难"]
        print(f"\n查询症状 {test_symptoms} 可能的疾病：")
        res = handler.query_by_symptoms(test_symptoms)
        print(f"查询结果：{res}")
        
        if not res:
            print("查询结果为空，请检查数据是否导入成功。")
        for item in res:
            print(f"疾病: {item['disease']}, 匹配得分: {item['match_score']}")
            
    finally:
        handler.close()