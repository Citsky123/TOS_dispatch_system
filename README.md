# TOS Dispatch System

工厂产线派工管理系统，支持自动派工、人工派工、后备派工、拒单处理、支援请求及异常处理等核心业务流程。

## Tech Stack

- **Backend**: Python 3.10+ / FastAPI 0.115
- **Database**: PostgreSQL / SQLAlchemy 2.0 / Alembic 1.13
- **Validation**: Pydantic 2.9 / pydantic-settings 2.5
- **Server**: Uvicorn 0.30
- **Frontend**: HTML / Vanilla JS (Dark Dispatch Center + Light Admin Panel)

## Installation

```bash
# 安装依赖
pip install -r requirements.txt

# 初始化数据库（需先启动 PostgreSQL）
python init_db.py

# 启动服务
python main.py
```

服务默认运行在 `http://localhost:8000`。

## Usage

| 页面 | 地址 | 说明 |
|---|---|---|
| Dispatch Center | `/static/dispatch.html` | 派工看板，处理工单派发/拒单/支援 |
| Admin Panel | `/static/admin.html` | 后台管理，人员/机种/产线/站别配置 |

### API 基础路径

```
/api/v1
```

### 核心 API

- **人员管理** — `POST/GET/PUT/DELETE /personnel`
- **机种管理** — `POST/GET/PUT/DELETE /models`
- **区域/产线/站别** — `POST/GET/PUT/DELETE /areas|lines|stations`
- **工单管理** — `POST/GET /work-orders`，状态流转：`arrive → process → close`
- **自动派工** — `POST /dispatch/auto`
- **人工派工** — `POST /dispatch/manual`
- **后备派工** — `POST /dispatch/fallback`
- **拒单处理** — `POST /rejection/personnel|eagle`
- **支援请求** — `POST /support/request`
- **呼叫/异常** — `POST /call/record` → `POST /dispatch/{id}/handle-failure`

### 派工流程

1. 工单进入 → 排除引擎过滤（用餐/出勤/在岗/已派/Eagle 替换）
2. 派工引擎按链派发：`Alert → AreaSDU → NearbySDU → Owner → Engineer`
3. 无人可派 → 后备引擎逐级释放排除人员
4. 处理超时 30min → 自动触发支援
5. 呼叫失败 3 次或 >5min → 标记异常，派发下一位

## Environment Variables

`API_PREFIX`、`DATABASE_URL`、`DEBUG` 通过 `.env` 文件配置，详见 `.env.example`。

## Project Structure

```
├── api/          # FastAPI 路由 & Pydantic schemas
├── core/         # 业务引擎（派工/排除/后备/拒单/支援/异常）
├── models/       # SQLAlchemy ORM 模型（22 张表）
├── sql/          # 数据库建表 DDL（含索引 & 默认配置）
├── seeds/        # 种子数据（80+ 人员、机种、产线等）
├── static/       # 前端页面（dispatch.html, admin.html）
├── tests/        # 单元测试（mock 数据库）
├── config.py     # 应用配置
├── init_db.py    # 一键初始化脚本
└── main.py       # 启动入口
```

## Database

PostgreSQL 22 张表，含 personnel、work_orders、dispatch_logs、dispatch_logs、rejection_records、support_records 等。使用 UUID 主键，30+ 索引覆盖。

```bash
python init_db.py    # 创建数据库 + 建表 + 导入种子数据
```

## Testing

```bash
pytest tests/ -v
```

测试覆盖排除规则、派工链、拒单逻辑、后备派工、呼叫异常及支援流程。

## API Documentation

启动服务后访问 `http://localhost:8000/docs`（FastAPI 自动生成 OpenAPI Swagger 文档）。
