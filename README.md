# 古籍文字识别与知识图谱后端服务

基于微软 TrOCR 模型的古籍扫描图像文字识别系统，使用 spaCy 进行命名实体识别（人名、地名、官职），并将结果存入 Neo4j 图数据库，提供 GraphQL API 接口。

## 功能特性

- **TrOCR 文字识别**: 使用微软的 TrOCR 模型对古籍扫描图像进行光学字符识别
- **智能图像预处理**: 自动检测文本方向（横排/竖排）、文本行分割、旋转矫正、对比度增强
- **分行识别**: 对检测到的文本行进行分块识别，大幅提高竖排无标点古籍的识别准确率
- **命名实体识别**: 基于 spaCy 提取文本中的人名、地名和古代官职
- **图数据库存储**: 使用 Neo4j 存储文档、实体及其关系
- **时间事件管理**: 支持人物生平事件的存储、查询和可视化
- **交互式时间线可视化**: Vue.js + D3.js 驱动的时间线可视化，展示人物生平
- **知识图谱联动**: 点击时间事件高亮知识图谱中的相关节点
- **GraphQL API**: 提供灵活的 GraphQL 查询接口
- **REST API**: 提供便捷的 REST 文件上传接口

## 技术栈

### 后端
- **Web 框架**: FastAPI
- **OCR 模型**: Microsoft TrOCR
- **NER 引擎**: spaCy
- **图数据库**: Neo4j
- **API 类型**: GraphQL (Strawberry) + REST

### 前端
- **框架**: Vue 3 + Vite
- **可视化**: D3.js
- **状态管理**: Pinia
- **GraphQL 客户端**: Apollo Client
- **UI 组件**: Element Plus

## 安装步骤

### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 2. 下载 spaCy 中文模型

```bash
python -m spacy download zh_core_web_sm
```

### 3. 配置 Neo4j

确保 Neo4j 数据库已启动，并在 `.env` 文件中配置正确的连接信息：

```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password
```

## 启动服务

```bash
python main.py
```

或使用 uvicorn:

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## API 接口

### GraphQL 接口

访问 `http://localhost:8000/graphql` 打开 GraphiQL 控制台。

#### 查询示例

```graphql
# 获取所有文档
query {
  documents(limit: 10) {
    id
    filename
    content
    created_at
  }
}

# 获取所有人名实体
query {
  persons(limit: 20) {
    id
    name
    document_count
  }
}

# 获取所有地名实体
query {
  locations(limit: 20) {
    id
    name
    document_count
  }
}

# 获取所有官职实体
query {
  officialTitles(limit: 20) {
    id
    title
    document_count
  }
}

# 查询实体关联的文档
query {
  entityDocuments(entityType: "PERSON", entityName: "张三") {
    id
    filename
    content
  }
}

# 查询关联的实体
query {
  relatedEntities(entityType: "PERSON", entityName: "张三") {
    id
    type
    name
    relationship
  }
}

# 搜索实体
query {
  searchEntities(searchTerm: "李", entityTypes: ["PERSON"]) {
    id
    type
    name
  }
}

# 获取图谱统计信息
query {
  graphStats {
    total_nodes
    total_relationships
    person_count
    location_count
    official_title_count
  }
}
```

#### 变更示例

```graphql
# 识别并存储图像（需传入 base64 编码的图像数据）
mutation {
  recognizeAndStoreImage(
    filename: "ancient_text.jpg",
    imageData: "base64_encoded_image_data",
    enablePreprocessing: true
  ) {
    success
    message
    recognized_text
    document_id
    orientation
    lines_count
    lines
    persons {
      text
      type
      context
    }
    locations {
      text
      type
      context
    }
    official_titles {
      text
      type
      context
    }
  }
}

# 文本实体识别
mutation {
  recognizeText(text: "丞相诸葛亮于成都上表。") {
    success
    persons {
      text
    }
    locations {
      text
    }
    official_titles {
      text
    }
  }
}

# 存储文本文档
mutation {
  storeTextDocument(
    filename: "document.txt",
    content: "丞相诸葛亮于成都上表后主刘禅。"
  ) {
    success
    document_id
  }
}
```

### REST 接口

#### 文件上传识别

```bash
POST /api/upload
Content-Type: multipart/form-data

file: <image_file>
```

响应示例:

```json
{
  "success": true,
  "message": "Recognition and storage completed successfully",
  "recognized_text": "识别的文本内容...",
  "document_id": "uuid-string",
  "entities": {
    "persons": [...],
    "locations": [...],
    "official_titles": [...]
  }
}
```

#### 文本实体识别

```bash
POST /api/recognize-text?text=丞相诸葛亮于成都上表
```

## 项目结构

```
k26/
├── app/
│   ├── __init__.py
│   ├── config.py              # 配置管理
│   ├── ocr/
│   │   ├── __init__.py
│   │   └── trocr.py           # TrOCR 文字识别模块
│   ├── ner/
│   │   ├── __init__.py
│   │   └── spacy_ner.py       # spaCy 命名实体识别模块
│   ├── database/
│   │   ├── __init__.py
│   │   └── neo4j_db.py        # Neo4j 数据库操作
│   ├── graphql/
│   │   ├── __init__.py
│   │   └── schema.py          # GraphQL Schema
│   └── api/
│       ├── __init__.py
│       └── upload.py          # REST API 端点
├── uploads/                    # 上传文件目录
├── .env                        # 环境变量
├── requirements.txt            # Python 依赖
├── main.py                     # 应用入口
└── README.md                   # 项目说明
```

## 数据模型

### Neo4j 节点类型

- **Document**: 文档节点
  - `id`: UUID
  - `filename`: 文件名
  - `content`: 识别的文本内容
  - `image_path`: 图像路径
  - `created_at`: 创建时间

- **Person**: 人名节点
  - `id`: UUID
  - `name`: 人名
  - `context`: 上下文
  - `created_at`: 创建时间

- **Location**: 地名节点
  - `id`: UUID
  - `name`: 地名
  - `context`: 上下文
  - `created_at`: 创建时间

- **OfficialTitle**: 官职节点
  - `id`: UUID
  - `title`: 官职名称
  - `context`: 上下文
  - `created_at`: 创建时间

### 关系类型

- `MENTIONED_IN`: 实体在文档中被提及
- `PERSON_PERSON`: 人与人之间的关系
- `PERSON_LOCATION`: 人与地点之间的关系
- `PERSON_OFFICIAL_TITLE`: 人与官职之间的关系
- `LOCATION_LOCATION`: 地点与地点之间的关系

## 注意事项

1. 首次启动时会自动下载 TrOCR 模型，可能需要较长时间
2. 确保有足够的磁盘空间存储模型文件
3. 建议使用 GPU 加速以提高 OCR 识别速度
4. Neo4j 必须在应用启动前运行
