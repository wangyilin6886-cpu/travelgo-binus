> 快照：2026-10-14（后端已改为异步）。最新版本以 Claude Docs 里的「TravelGo 开发文档」为准：https://claude.ai/code/artifact/20fd0ba4-43a8-45a0-8b15-c0a61e52a1d1 。文中三张图（系统架构、订单状态、开发进度）只在原文档里显示。

# TravelGo 旅行社管理系统 · 开发文档

Oct 13, 2026 · @yilin wang

本文是 A4 组实现 TravelGo 的开发依据：前端 Vue 3，后端 FastAPI + SQLAlchemy ORM（全部异步），数据库 MySQL 8，三人都在本地运行，按完整版范围开发（前台 9 页、后台 9 个模块），12 月 15 日演示。表结构、触发器和接口以本文为准，要改先改本文，再改代码。

## 1. 项目范围与分工

按完整版开发：前台 9 个页面、后台 9 个模块全部实现。P1 是预订闭环和报表，第 11 周结束前必须跑通；P2 在 P1 之后做，演示前全部完成。

| 端 | 页面 / 模块 | 主要功能 | 优先级 |
| --- | --- | --- | --- |
| 前台 | 首页 | 机票、酒店、套餐三合一搜索框；热门目的地；推荐套餐 | P1 |
| 前台 | 登录 / 注册 | 注册、登录；按角色跳转（客户回首页，管理员进后台） | P1 |
| 前台 | 机票搜索结果 | 按出发地、目的地、日期、人数搜索；按航司、价格、起飞时间筛选和排序；加入行程 | P1 |
| 前台 | 酒店搜索与详情 | 按城市和入住日期找有空房的酒店；详情页显示每个房型在所选日期的剩余房间 | P1 |
| 前台 | 套餐列表与详情 | 按目的地、价格、天数筛选；详情含行程、出发日期和剩余名额、评价 | P1 |
| 前台 | 结账与付款 | 确认行程（购物车）、填写旅客、模拟付款（可选择模拟失败） | P1 |
| 前台 | 我的订单 / 订单详情 | 按状态筛选、看明细、取消订单、打印确认单 | P1 |
| 前台 | 写评价 | 已完成的套餐订单，每个套餐评分评论一次 | P2 |
| 前台 | 个人资料 | 修改姓名、电话和密码 | P2 |
| 后台 | Dashboard | 4 个统计卡片、近 12 个月收入折线图、收入构成饼图、最新订单、低库存提醒 | P1 |
| 后台 | 目的地管理 | 增删改查 | P1 |
| 后台 | 酒店与房型管理 | 酒店增改、停用；进入酒店后管理房型 | P1 |
| 后台 | 航班管理 | 航班增改、停用、删除（无订单时）；航空公司放在同一模块的子标签页 | P1 |
| 后台 | 套餐管理 | 套餐增改、停用、上传图片；进入套餐后管理出发日期 | P1 |
| 后台 | 订单管理 | 按状态、日期、关键字筛选；看详情；改状态；导出 CSV | P1 |
| 后台 | 报表 | 月收入（按类型）、畅销套餐、热门目的地、航班满座率、酒店入住率 | P1 |
| 后台 | 用户管理 | 用户列表和订单数、查看订单历史、停用或启用账号 | P2 |
| 后台 | 评价管理 | 按套餐和评分筛选、删除不当评价 | P2 |

评分要求的 4–6 个关键界面都在 P1 里：交易流程是结账与付款，数据录入是后台航班和套餐管理，数据浏览是搜索和详情页，汇总是 Dashboard 和报表。

| 成员 | 负责 | 主要产出 |
| --- | --- | --- |
| Yilin | 数据库全部（建表、约束、触发器、存储过程、视图、事件、测试数据、报表查询）和 FastAPI 后端全部接口 | `database/`、`backend/` |
| Shakira | 前台 9 个页面（建议） | `frontend/src/views/customer/` |
| Ahmed | 后台 9 个模块（建议） | `frontend/src/views/admin/` |
| Shakira + Ahmed | 前端公共部分：项目搭建、两套布局、路由守卫、登录状态、请求封装、金额和日期格式化 | `frontend/src/` 其余目录 |
| 全组 | 联调、测试、报告、演示 | — |

前台和后台由谁做只是建议，两人可以互换，或按页面再分。

| 评分项 | 占比 | 对应的产出 |
| --- | --- | --- |
| 需求分析与规范化 | 20% | 提案第 1 节、规范化表格（已完成） |
| 数据库设计 / ERD | 25% | draw.io ERD，按第 5 节改完后放进报告 |
| SQL 实现 | 25% | `database/` 里的建表脚本、测试数据、触发器等，以及第 10 节的查询 |
| UI 与数据库集成 | 15% | 18 个页面都读写真实数据库，不用假数据 |
| 演示与互评 | 10% | 第 11 节的演示脚本 |
| 报告 | 5% | 12 月 29 日交 PDF |

## 2. 技术栈与系统架构

浏览器里的 Vue 页面通过 Axios 调用 FastAPI 的 `/api` 接口，FastAPI 通过 SQLAlchemy 的异步会话读写 MySQL。库存和订单状态这类规则，由数据库的约束和触发器保证。

| 层 | 技术 | 版本要求 | 说明 |
| --- | --- | --- | --- |
| 数据库 | MySQL | 8.0.16 以上，或 8.4 LTS | 更早的版本不执行 CHECK 约束 |
| 数据库工具 | MySQL Workbench | 8.0 | 课程指定；运行 SQL 脚本 |
| 后端语言 | Python | 3.11 或 3.12 | — |
| Web 框架 | FastAPI + Uvicorn | FastAPI 0.115 以上 | 接口全部写成 async def；自带 Swagger 接口文档 `/docs` |
| ORM | SQLAlchemy | 2.0 | 异步会话 AsyncSession；2.0 写法：`select()`、`Mapped[...]` |
| MySQL 驱动 | aiomysql + cryptography | aiomysql 0.3 | 异步驱动，底层用 PyMySQL；MySQL 8 默认的登录方式需要 cryptography |
| 数据校验 | Pydantic v2 + pydantic-settings | 2.x | 请求和响应模型；读取 `.env` |
| 认证 | PyJWT + bcrypt | — | 不用已停止维护的 passlib |
| 前端框架 | Vue 3 + Vite | Vue 3.5 以上 | 用 `npm create vue@latest` 创建 |
| UI 组件库 | Element Plus | 2.x | 表格、表单、日期选择、弹窗 |
| 路由 / 状态 | Vue Router + Pinia | — | — |
| HTTP | Axios | 1.x | — |
| 图表 | ECharts + vue-echarts | — | Dashboard 和报表页 |
| 运行环境 | Node.js | 22 LTS | Vite 8 要求 20.19 或 22.12 以上 |
| 协作 | Git + GitHub 私有仓库 | — | — |

&#91;embedded content: 系统架构 · 3 个进程，都在本机运行\]

触发器拒绝时，FastAPI 把错误转成 409 和英文的 `detail`，前端 `http.js` 统一弹出提示。

- 开发时浏览器只访问 `http://localhost:5173`。Vite 把 `/api` 开头的请求转发到 `http://localhost:8000`，所以不用处理跨域。
- 登录成功后后端返回 JWT，前端存在 localStorage，之后每个请求都带 `Authorization: Bearer <token>`。
- 数据库结构以 `database/` 里的 SQL 文件为准。ORM 模型只映射已经存在的表，不调用 `create_all()`。
- 库存扣减、订单状态流转、付款确认、评价资格由触发器负责。后端不重复写这些逻辑，只把触发器的报错翻译成 HTTP 错误。

## 3. 仓库结构与开发规范

一个 GitHub 私有仓库放全部代码，三个顶层目录分别对应数据库、后端、前端。

```text
travelgo/
├── README.md                  # 启动步骤（抄第 4 节）
├── database/
│   ├── 01_schema.sql          # 建库、建表、约束、索引
│   ├── 02_seed.sql            # 测试数据 + 重算库存
│   ├── 03_views.sql
│   ├── 04_triggers.sql
│   ├── 05_procedures.sql
│   ├── 06_events.sql
│   ├── report_queries.sql     # 第 10 节的查询（报告附录用）
│   └── tests/                 # 第 11 节的数据库测试脚本
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   ├── static/uploads/        # 后台上传的图片
│   ├── tests/                 # 接口测试和并发测试，见第 11 节
│   └── app/
│       ├── main.py            # 创建 app、挂路由、异常处理、静态文件
│       ├── core/              # config.py database.py security.py deps.py errors.py
│       ├── models/            # SQLAlchemy 模型，每个业务域一个文件
│       ├── schemas/           # Pydantic 请求和响应模型
│       ├── services/          # 业务逻辑：booking_service.py、report_service.py …
│       └── routers/           # auth.py catalog.py bookings.py reviews.py admin/*.py
└── frontend/
    ├── vite.config.js         # /api 代理
    └── src/
        ├── api/               # http.js（Axios 实例）+ 每个业务域一个文件
        ├── stores/            # auth.js cart.js
        ├── router/index.js
        ├── layouts/           # CustomerLayout.vue AdminLayout.vue
        ├── views/customer/    # 前台 9 页
        ├── views/admin/       # 后台 9 个模块
        ├── components/
        └── utils/format.js    # 金额、日期格式化
```

Git 流程：

- `main` 是随时能演示的版本，只通过合并 `dev` 更新，每周五一次。
- `dev` 是日常集成分支。
- 功能分支命名 `feat/<名字>-<功能>`，如 `feat/yilin-booking-api`。做完提 Pull Request 到 `dev`，另一人看过再合并。
- 提交信息用英文一行：`feat: add flight search API`、`fix: …`、`docs: …`。
- `.env`、`.venv/`、`node_modules/`、`static/uploads/` 写进 `.gitignore`，只提交 `.env.example`。

| 对象 | 规则 | 例子 |
| --- | --- | --- |
| 表、字段 | 小写下划线，表名用复数 | `flight_bookings.num_passengers` |
| 触发器 / 存储过程 / 视图 / 事件 | 前缀 `trg_` / `sp_` / `v_` / `ev_` | `trg_bookings_after_update` |
| API 路径 | `/api` 开头，资源名复数，多词用连字符 | `/api/admin/room-types/{id}` |
| JSON 字段 | 和数据库字段同名，前后端不做转换 | `booking_code`、`total_amount` |
| Python | 函数和变量小写下划线，类名大驼峰 | `create_booking()`、`FlightBooking` |
| Vue 组件 | 文件名大驼峰 | `FlightSearch.vue` |
| 代码注释 | 英文，三个人都能看懂 | — |

改表结构要同时改三处：`01_schema.sql`、对应的 ORM 模型、本文第 5 节，然后在群里通知大家重新初始化数据库。改接口先改第 8 节，再写代码。

## 4. 本地开发环境

三个人都在自己电脑上跑全套：MySQL 用 3306 端口，FastAPI 用 8000，Vue 用 5173。下面的步骤和脚本已在 MySQL 8.0.46 上跑通。

1. 安装软件：MySQL 8.0 Community Server 和 Workbench（Windows 用 MySQL Installer，macOS 用官方 DMG 或 `brew install mysql`）、Python 3.12、Node.js 22 LTS、Git。装 MySQL 时记住 root 密码。
2. 克隆仓库：`git clone <仓库地址>`，然后 `cd travelgo`。
3. 用 root 初始化数据库。命令行进入 `database/` 目录，执行 `mysql -u root -p -e "source init_all.sql"`（cmd、PowerShell、macOS 终端都能用）。`init_all.sql` 里只有 6 行，按顺序 `source 01_schema.sql` 到 `source 06_events.sql`。用 Workbench 就按 01→06 的顺序逐个打开并执行。脚本 01 会先删库再重建，所以随时可以重跑。
4. 建后端专用账号（只做一次，用 root 执行）。后端只读写数据、调用存储过程，不建表：

```sql
CREATE USER 'travelgo_app'@'localhost' IDENTIFIED BY 'travelgo123';
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON travelgo.* TO 'travelgo_app'@'localhost';
```

5. 启动后端。启动后打开 `http://localhost:8000/docs`，能看到接口文档就是成功了：

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS: cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

6. 启动前端：`cd frontend`、`npm install`、`npm run dev`，然后打开 `http://localhost:5173`。

`backend/requirements.txt`：

```text
fastapi>=0.115
uvicorn[standard]
sqlalchemy[asyncio]>=2.0,<2.1
aiomysql
cryptography
pydantic-settings
email-validator
pyjwt
bcrypt
python-multipart
httpx
```

`backend/.env.example`（`JWT_SECRET` 至少 32 个字符，短了 PyJWT 会报警告；用 `python -c "import secrets; print(secrets.token_hex(32))"` 生成）：

```text
DATABASE_URL=mysql+aiomysql://travelgo_app:travelgo123@localhost:3306/travelgo?charset=utf8mb4
JWT_SECRET=paste-a-64-character-random-string-here
JWT_EXPIRE_MINUTES=1440
UPLOAD_DIR=static/uploads
```

`frontend/vite.config.js` 里加上代理，前端就不用管跨域：

```js
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
      '/static': 'http://localhost:8000',   // uploaded images
    },
  },
})
```

测试数据自带两个账号：

| 角色 | 邮箱 | 密码 |
| --- | --- | --- |
| 管理员 | admin@travelgo.com | Admin@123 |
| 客户 | andi@example.com | Customer@123 |

| 现象 | 原因和解决 |
| --- | --- |
| `'cryptography' package is required for sha256_password or caching_sha2_password` | MySQL 8 默认登录方式需要它：`pip install cryptography` |
| `ERROR 1419 You do not have the SUPER privilege and binary logging is enabled` | 用普通账号建了触发器。改用 root 跑 04、05 脚本 |
| `ERROR 1045 Access denied for user 'travelgo_app'` | `.env` 里的账号密码和第 4 步不一致 |
| PowerShell 提示 `<` 运算符不能用 | 不要用 `mysql < 文件`，改用第 3 步的 `-e "source …"` |
| `'mysql' 不是内部或外部命令` | MySQL 的 `bin` 目录不在 PATH 里。加进 PATH，或改用 Workbench 执行 |
| 未付款订单过了 30 分钟还是 pending | 事件没开：`SHOW VARIABLES LIKE 'event_scheduler';`，不是 ON 就重跑 06 脚本 |
| 前端请求全是 404 或连不上 | 后端没启动，或 `vite.config.js` 没加代理 |
| 改了 SQL 脚本后数据对不上 | 重跑 `init_all.sql`，它会删库重建 |
| `The asyncio extension requires an async driver to be used. The loaded 'pymysql' is not async.` | `.env` 里的连接地址还是 `mysql+pymysql://`，改成 `mysql+aiomysql://` |
| `MissingGreenlet: greenlet_spawn has not been called` | 在异步会话里读了没加载的关系属性，或者漏写了 await。查询时用 `joinedload()` 把要用的关系一起查出来，见第 7 节 |
| `... attached to a different loop` | 测试里换了事件循环。整个测试放在一个 `asyncio.run()` 里，见第 11 节 |

## 5. 数据库设计

共 16 张表，全部是 InnoDB 和 utf8mb4。`01_schema.sql` 按下面的规格写，已在 MySQL 8.0.46 上建表成功，共 22 个 CHECK 约束。

通用约定：

- 主键都是 `INT AUTO_INCREMENT`，只有 `booking_travelers` 用联合主键。
- 金额用 `DECIMAL(12,2)`，单位印尼盾。不用 FLOAT，因为浮点数算钱会有误差。
- 所有时间都按雅加达时间（WIB）存成 `DATETIME`，页面上标 WIB。这样 `arrive_time > depart_time` 始终成立，飞行时长也能直接相减。
- 布尔值用 `BOOLEAN`，MySQL 实际存成 `TINYINT(1)`。
- 约束都要命名，前缀用 `uq_`、`fk_`、`chk_`、`idx_`。报错信息会带上这个名字，后端靠它翻译成用户看得懂的话。
- 订单一律不用 DELETE，只把状态改成 `cancelled`。MySQL 的外键级联删除不会触发触发器，删掉订单不会归还座位。

### users — 客户和管理员

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| user\_id | INT | PK | — |
| email | VARCHAR(100) | NOT NULL，UNIQUE | 登录名 |
| password\_hash | VARCHAR(255) | NOT NULL | bcrypt 哈希，不存明文 |
| full\_name | VARCHAR(100) | NOT NULL | — |
| phone | VARCHAR(20) | NULL | — |
| role | ENUM('customer','admin') | NOT NULL DEFAULT 'customer' | 管理员只在测试数据里建，注册只能得到 customer |
| is\_active | BOOLEAN | NOT NULL DEFAULT TRUE | 停用后不能登录 |
| created\_at | DATETIME | NOT NULL DEFAULT CURRENT\_TIMESTAMP | — |

### destinations — 城市

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| destination\_id | INT | PK | — |
| city | VARCHAR(100) | NOT NULL | — |
| country | VARCHAR(100) | NOT NULL | — |
| airport\_code | CHAR(3) | NOT NULL，UNIQUE | 每个城市只算一个主机场，如 CGK |
| description | TEXT | NULL | — |
| image\_url | VARCHAR(500) | NULL | — |

### airlines — 航空公司

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| airline\_id | INT | PK | — |
| name | VARCHAR(100) | NOT NULL | — |
| code | CHAR(2) | NOT NULL，UNIQUE | IATA 二字码，如 GA |

### flights — 航班

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| flight\_id | INT | PK | — |
| airline\_id | INT | NOT NULL，FK → airlines（RESTRICT） | — |
| flight\_no | VARCHAR(10) | NOT NULL | 如 GA874 |
| origin\_id | INT | NOT NULL，FK → destinations（RESTRICT） | 出发城市 |
| dest\_id | INT | NOT NULL，FK → destinations（RESTRICT） | 到达城市 |
| depart\_time | DATETIME | NOT NULL | WIB |
| arrive\_time | DATETIME | NOT NULL | WIB |
| price | DECIMAL(12,2) | NOT NULL | 每人票价 |
| total\_seats | INT | NOT NULL | — |
| available\_seats | INT | NOT NULL DEFAULT 0 | 只由触发器修改 |
| is\_active | BOOLEAN | NOT NULL DEFAULT TRUE | 停用后搜不到、不能订 |

表级约束：`UNIQUE (flight_no, depart_time)`；`CHECK (origin_id <> dest_id)`、`CHECK (arrive_time > depart_time)`、`CHECK (price > 0)`、`CHECK (total_seats > 0 AND available_seats BETWEEN 0 AND total_seats)`；索引 `idx_flights_search (origin_id, dest_id, depart_time)`。

### hotels — 酒店

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| hotel\_id | INT | PK | — |
| destination\_id | INT | NOT NULL，FK → destinations（RESTRICT） | — |
| name | VARCHAR(150) | NOT NULL | — |
| address | VARCHAR(255) | NOT NULL | — |
| star\_rating | TINYINT | NOT NULL，CHECK 1–5 | — |
| description | TEXT | NULL | — |
| image\_url | VARCHAR(500) | NULL | — |
| is\_active | BOOLEAN | NOT NULL DEFAULT TRUE | — |

### room\_types — 房型

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| room\_type\_id | INT | PK | — |
| hotel\_id | INT | NOT NULL，FK → hotels（CASCADE） | — |
| name | VARCHAR(50) | NOT NULL | Standard、Deluxe 等 |
| capacity | INT | NOT NULL，CHECK > 0 | 每间住几人 |
| price\_per\_night | DECIMAL(12,2) | NOT NULL，CHECK > 0 | 每间每晚 |
| total\_rooms | INT | NOT NULL，CHECK > 0 | 剩余房间不存，按日期实时算 |

### tour\_packages — 旅游套餐

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| package\_id | INT | PK | — |
| destination\_id | INT | NOT NULL，FK → destinations（RESTRICT） | — |
| title | VARCHAR(150) | NOT NULL | — |
| description | TEXT | NULL | 列表页的简介 |
| itinerary | TEXT | NULL | 每天的行程 |
| duration\_days | INT | NOT NULL，CHECK > 0 | — |
| base\_price | DECIMAL(12,2) | NOT NULL，CHECK > 0 | 每人价格 |
| image\_url | VARCHAR(500) | NULL | — |
| is\_active | BOOLEAN | NOT NULL DEFAULT TRUE | — |

### package\_schedules — 套餐出发日期

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| schedule\_id | INT | PK | — |
| package\_id | INT | NOT NULL，FK → tour\_packages（CASCADE） | — |
| start\_date | DATE | NOT NULL | — |
| end\_date | DATE | NOT NULL，CHECK end\_date >= start\_date | — |
| total\_slots | INT | NOT NULL | — |
| available\_slots | INT | NOT NULL DEFAULT 0 | 只由触发器修改；CHECK 在 0 和 total\_slots 之间 |

索引 `idx_schedules_package (package_id, start_date)`。

### bookings — 订单主表

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| booking\_id | INT | PK | — |
| booking\_code | VARCHAR(20) | NOT NULL，UNIQUE | 后端生成，如 BK20261017A3F9C2 |
| user\_id | INT | NOT NULL，FK → users（RESTRICT） | 下单的客户 |
| total\_amount | DECIMAL(12,2) | NOT NULL DEFAULT 0，CHECK >= 0 | 等于各明细 subtotal 之和 |
| status | ENUM('pending','confirmed','completed','cancelled') | NOT NULL DEFAULT 'pending' | 只能按第 6 节的状态图变化 |
| created\_at | DATETIME | NOT NULL DEFAULT CURRENT\_TIMESTAMP | — |

索引 `idx_bookings_user (user_id, created_at)`、`idx_bookings_status (status, created_at)`。

### flight\_bookings / hotel\_bookings / package\_bookings — 订单明细

| 表 | 字段 | 约束 |
| --- | --- | --- |
| flight\_bookings | id PK、booking\_id、flight\_id、num\_passengers INT、subtotal DECIMAL(12,2) | booking\_id FK → bookings（CASCADE）；flight\_id FK → flights（RESTRICT）；`UNIQUE (booking_id, flight_id)`；num\_passengers > 0 |
| hotel\_bookings | id PK、booking\_id、room\_type\_id、check\_in DATE、check\_out DATE、num\_rooms INT、subtotal | booking\_id FK → bookings（CASCADE）；room\_type\_id FK → room\_types（RESTRICT）；check\_out > check\_in；num\_rooms > 0；索引 `(room_type_id, check_in, check_out)` |
| package\_bookings | id PK、booking\_id、schedule\_id、num\_people INT、subtotal | booking\_id FK → bookings（CASCADE）；schedule\_id FK → package\_schedules（RESTRICT）；`UNIQUE (booking_id, schedule_id)`；num\_people > 0 |

三张表的 subtotal 都是下单时的价格乘数量，且 CHECK >= 0。num\_passengers 和 num\_people 一律等于这个订单的旅客人数，由后端填，前端不传。

### travelers / booking\_travelers — 旅客

| 表 | 字段 | 约束 |
| --- | --- | --- |
| travelers | traveler\_id PK、full\_name VARCHAR(100)、passport\_no VARCHAR(20)、date\_of\_birth DATE | passport\_no UNIQUE；不存 booking\_id |
| booking\_travelers | booking\_id、traveler\_id | 联合主键；booking\_id FK → bookings（CASCADE）；traveler\_id FK → travelers（RESTRICT） |

### payments — 付款记录

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| payment\_id | INT | PK | — |
| booking\_id | INT | NOT NULL，FK → bookings（RESTRICT） | 有付款记录的订单删不掉 |
| amount | DECIMAL(12,2) | NOT NULL，CHECK > 0 | 必须等于订单总额（触发器检查） |
| method | ENUM('card','ewallet','transfer') | NOT NULL | — |
| status | ENUM('pending','success','failed') | NOT NULL | 模拟付款只用 success 和 failed |
| paid\_at | DATETIME | NOT NULL DEFAULT CURRENT\_TIMESTAMP | — |

索引 `idx_payments_booking (booking_id, status)`。

### reviews — 套餐评价

| 字段 | 类型 | 约束 / 默认值 | 说明 |
| --- | --- | --- | --- |
| review\_id | INT | PK | — |
| user\_id | INT | NOT NULL，FK → users（RESTRICT） | — |
| package\_id | INT | NOT NULL，FK → tour\_packages（CASCADE） | — |
| rating | TINYINT | NOT NULL，CHECK 1–5 | — |
| comment | TEXT | NULL | — |
| created\_at | DATETIME | NOT NULL DEFAULT CURRENT\_TIMESTAMP | — |

表级约束 `UNIQUE (user_id, package_id)`：每人每个套餐只能评一次。

### 建表语句示例

其余 15 张表照这个格式写：

```sql
CREATE TABLE flights (
  flight_id       INT AUTO_INCREMENT PRIMARY KEY,
  airline_id      INT NOT NULL,
  flight_no       VARCHAR(10) NOT NULL,
  origin_id       INT NOT NULL,
  dest_id         INT NOT NULL,
  depart_time     DATETIME NOT NULL,
  arrive_time     DATETIME NOT NULL,
  price           DECIMAL(12,2) NOT NULL,
  total_seats     INT NOT NULL,
  available_seats INT NOT NULL DEFAULT 0,
  is_active       BOOLEAN NOT NULL DEFAULT TRUE,
  CONSTRAINT uq_flights_no_time UNIQUE (flight_no, depart_time),
  CONSTRAINT fk_flights_airline FOREIGN KEY (airline_id) REFERENCES airlines (airline_id) ON DELETE RESTRICT,
  CONSTRAINT fk_flights_origin  FOREIGN KEY (origin_id)  REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  CONSTRAINT fk_flights_dest    FOREIGN KEY (dest_id)    REFERENCES destinations (destination_id) ON DELETE RESTRICT,
  CONSTRAINT chk_flights_route  CHECK (origin_id <> dest_id),
  CONSTRAINT chk_flights_time   CHECK (arrive_time > depart_time),
  CONSTRAINT chk_flights_price  CHECK (price > 0),
  CONSTRAINT chk_flights_seats  CHECK (total_seats > 0 AND available_seats BETWEEN 0 AND total_seats),
  INDEX idx_flights_search (origin_id, dest_id, depart_time)
);
```

### ERD 需要同步修改的地方

网盘里的 `travelgo.drawio` 还是旧版本，少了 `booking_travelers` 这张表，和提案里写的 16 张表不一致。交报告前按下表改：

| 表 | 修改 | 原因 |
| --- | --- | --- |
| travelers | 删掉 booking\_id | 规范化时发现同一旅客会出现在多个订单里 |
| booking\_travelers | 新增整张表，连线改成 bookings → booking\_travelers ← travelers | 订单和旅客是多对多 |
| package\_schedules | 新增 total\_slots | 归还名额、算满座率都要用 |
| hotels | 新增 image\_url | 列表和详情页显示图片 |
| tour\_packages | 新增 description、image\_url | 同上 |
| flights | 新增 is\_active | 提案规定有订单的产品只能停用、不能删 |
| flights | 新增 UNIQUE (flight\_no, depart\_time) | 规范化里航班的自然键 |
| flight\_bookings、package\_bookings | 新增 UNIQUE (booking\_id, flight\_id) 和 UNIQUE (booking\_id, schedule\_id) | 同一订单不能重复订同一航班或同一期 |

后 3 行是写这份文档时新加的，提案里没有，最终报告的约束列表要补上。

### 测试数据：02\_seed.sql

测试数据在触发器之前导入，因为触发器会拒绝已经起飞的航班，历史订单就插不进去了。脚本最后用两条 UPDATE 按订单重算剩余座位和名额：

```sql
UPDATE flights f
   SET f.available_seats = f.total_seats - (
         SELECT COALESCE(SUM(fb.num_passengers), 0)
           FROM flight_bookings fb
           JOIN bookings b ON b.booking_id = fb.booking_id
          WHERE fb.flight_id = f.flight_id AND b.status <> 'cancelled');

UPDATE package_schedules s
   SET s.available_slots = s.total_slots - (
         SELECT COALESCE(SUM(pb.num_people), 0)
           FROM package_bookings pb
           JOIN bookings b ON b.booking_id = pb.booking_id
          WHERE pb.schedule_id = s.schedule_id AND b.status <> 'cancelled');
```

| 数据 | 建议数量 | 要求 |
| --- | --- | --- |
| destinations | 10 | 雅加达、巴厘岛、日惹、泗水、新加坡、吉隆坡、曼谷、东京、首尔、悉尼 |
| airlines | 6 | GA、JT、QZ、SQ、JL、KE |
| flights | 40 | 一半在 2026 年 1–11 月（历史），一半在 2026 年 12 月 16 日以后，演示当天还能订；放 1–2 班只有 4 个座位，用来演示超卖；到达时间也换算成 WIB（东京当地 17:30 到达要存 15:30） |
| hotels / room\_types | 12 / 30 | 每家 2–3 种房型；放一个只有 1 间的房型 |
| tour\_packages / package\_schedules | 8 / 24 | 每个套餐 3 期，至少 1 期在演示日之后 |
| users | 1 管理员 + 15 客户 | 密码哈希见下方 |
| bookings | 40 | 2026 年 1–11 月每月都有，状态混合；带付款和评价，报表才有 12 个月的数据 |

测试账号的 bcrypt 哈希（直接写进 INSERT）：

```text
Admin@123     $2b$12$wisP.AvF8ybFY8mCmHGJu.K/4tEJcRm9iQrj3MTrdj.E2uYE/.hZe
Customer@123  $2b$12$8E46RA.5tFE48PmAuIP.u.IUfnhxGYIQ96m6F9slw7tW9ncm99KEK
```

## 6. 触发器、存储过程、视图和事件

库存、订单状态、付款和评价资格这四类规则都放在数据库里：12 个触发器、1 个存储过程、4 个视图、2 个事件。下面的 SQL 已在 MySQL 8.0.46 上跑通第 11 节的全部测试。

| 对象 | 何时执行 | 作用 |
| --- | --- | --- |
| trg\_flights\_before\_insert、trg\_package\_schedules\_before\_insert | 新增航班、出发日期之前 | 剩余数 = 总数 |
| trg\_flights\_before\_update、trg\_package\_schedules\_before\_update | 修改总数之前 | 剩余数跟着加减；低于已售数由 CHECK 拦住 |
| trg\_flight\_bookings\_before\_insert | 订机票之前 | 锁航班行，检查是否可订和座位，扣座位 |
| trg\_package\_bookings\_before\_insert | 订套餐之前 | 同上，扣名额 |
| trg\_hotel\_bookings\_before\_insert | 订酒店之前 | 锁房型行，逐晚检查剩余房间 |
| trg\_bookings\_before\_update | 改订单状态之前 | 只允许状态图里的变化 |
| trg\_bookings\_after\_update | 订单变成 cancelled 之后 | 归还座位和名额 |
| trg\_payments\_before\_insert | 新增付款之前 | 订单必须是 pending，金额必须等于总额 |
| trg\_payments\_after\_insert | 新增付款之后 | 付款成功就把订单改成 confirmed |
| trg\_reviews\_before\_insert | 写评价之前 | 必须有这个套餐的 completed 订单 |
| sp\_cancel\_booking | 取消订单接口调用 | 检查订单归属、状态和是否已出发，再改成 cancelled |
| v\_booking\_items、v\_monthly\_revenue、v\_package\_stats、v\_flight\_load | 查询时 | 报表和列表页，见第 10 节 |
| ev\_cancel\_unpaid\_bookings | 每 5 分钟 | 30 分钟没付款的订单自动取消，座位和名额自动归还 |
| ev\_complete\_finished\_bookings | 每天 01:00 | 行程结束的订单变成 completed，之后才能写评价 |

&#91;embedded content: 订单状态 · 4 个状态、4 条合法变化\]

付款、取消、管理员改状态和两个定时事件，最后都只是更新 bookings 的 status 一列；变化是否合法、座位和名额怎么还，都由触发器处理，后端不用重复写这些判断。

### 后端必须用 READ COMMITTED

后端连数据库时要把事务隔离级别设成 READ COMMITTED，第 7 节的 `database.py` 已经写好。MySQL 默认的 REPEATABLE READ 下，一个事务从第一次普通 SELECT 开始，之后的普通 SELECT 都只看得到那一刻的数据。下单时后端会先读房型价格，等触发器数房间时，就看不到另一个客户刚提交的订单。

实测：一种只有 2 间的房型，两个客户同时各订 2 间。REPEATABLE READ 下两单都成功，卖出 4 间；READ COMMITTED 下第二单被拒绝。机票和套餐用 `SELECT … FOR UPDATE` 直接读最新数据，两种级别下都正确。在 Workbench 里手动测并发时，两个窗口都先执行 `SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;`。

### 触发器：04\_triggers.sql

写触发器时要注意这几点：

- 检查都放在 BEFORE INSERT 里。`SIGNAL` 一报错，这条 INSERT 和触发器里已经执行的 UPDATE 会一起撤销。
- `SIGNAL SQLSTATE '45000'` 在 MySQL 里是 1644 号错误，`MESSAGE_TEXT` 就是错误信息。后端把它原样返回给前端，所以消息用英文写。`MESSAGE_TEXT` 只能接变量或字面量，要拼接就先 `SET v_msg = CONCAT(…)`。
- `SELECT … FOR UPDATE` 锁住航班、出发日期或房型那一行。同时订同一航班的人在这里排队，前一个提交后后一个才继续。
- 酒店必须逐晚检查。例如一种房型只有 1 间，A 住 1–3 号，B 住 5–7 号，C 想住 3–5 号。把所有重叠订单加起来的写法会拒绝 C，但 C 的每一晚其实都有房。
- 归还座位时先用子查询 SUM 再 JOIN。MySQL 的多表 UPDATE 里同一行只会被更新一次，直接 JOIN 明细表会少归还。
- 触发器不能修改触发它的那张表。payments 的触发器可以改 bookings，bookings 的触发器不能再改 bookings。

```sql
USE travelgo;
DELIMITER $$

-- ---------- 1. Capacity: new rows start full, capacity edits move the free count ----------
CREATE TRIGGER trg_flights_before_insert
BEFORE INSERT ON flights FOR EACH ROW
BEGIN
  SET NEW.available_seats = NEW.total_seats;
END$$

CREATE TRIGGER trg_flights_before_update
BEFORE UPDATE ON flights FOR EACH ROW
BEGIN
  IF NEW.total_seats <> OLD.total_seats THEN
    -- the CHECK constraint stops total_seats going below the seats already sold
    SET NEW.available_seats = OLD.available_seats + (NEW.total_seats - OLD.total_seats);
  END IF;
END$$

CREATE TRIGGER trg_package_schedules_before_insert
BEFORE INSERT ON package_schedules FOR EACH ROW
BEGIN
  SET NEW.available_slots = NEW.total_slots;
END$$

CREATE TRIGGER trg_package_schedules_before_update
BEFORE UPDATE ON package_schedules FOR EACH ROW
BEGIN
  IF NEW.total_slots <> OLD.total_slots THEN
    SET NEW.available_slots = OLD.available_slots + (NEW.total_slots - OLD.total_slots);
  END IF;
END$$

-- ---------- 2. Booking a flight: lock the flight row, check, take the seats ----------
CREATE TRIGGER trg_flight_bookings_before_insert
BEFORE INSERT ON flight_bookings FOR EACH ROW
BEGIN
  DECLARE v_available INT;
  DECLARE v_active BOOLEAN;
  DECLARE v_depart DATETIME;

  SELECT available_seats, is_active, depart_time
    INTO v_available, v_active, v_depart
    FROM flights
   WHERE flight_id = NEW.flight_id
     FOR UPDATE;                       -- concurrent bookings of this flight wait here

  IF v_active IS NULL OR v_active = FALSE OR v_depart <= NOW() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This flight is not available for booking';
  END IF;
  IF v_available < NEW.num_passengers THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough seats left on this flight';
  END IF;

  UPDATE flights
     SET available_seats = available_seats - NEW.num_passengers
   WHERE flight_id = NEW.flight_id;
END$$

-- ---------- 3. Booking a package departure: same idea with slots ----------
CREATE TRIGGER trg_package_bookings_before_insert
BEFORE INSERT ON package_bookings FOR EACH ROW
BEGIN
  DECLARE v_available INT;
  DECLARE v_start DATE;
  DECLARE v_active BOOLEAN;

  SELECT s.available_slots, s.start_date, p.is_active
    INTO v_available, v_start, v_active
    FROM package_schedules s
    JOIN tour_packages p ON p.package_id = s.package_id
   WHERE s.schedule_id = NEW.schedule_id
     FOR UPDATE OF s;                  -- lock only the schedule row

  IF v_active IS NULL OR v_active = FALSE OR v_start <= CURDATE() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This departure is not available for booking';
  END IF;
  IF v_available < NEW.num_people THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Not enough slots left on this departure';
  END IF;

  UPDATE package_schedules
     SET available_slots = available_slots - NEW.num_people
   WHERE schedule_id = NEW.schedule_id;
END$$

-- ---------- 4. Booking hotel rooms: check every night of the stay ----------
CREATE TRIGGER trg_hotel_bookings_before_insert
BEFORE INSERT ON hotel_bookings FOR EACH ROW
BEGIN
  DECLARE v_total INT;
  DECLARE v_active BOOLEAN;
  DECLARE v_night DATE;
  DECLARE v_booked INT;
  DECLARE v_msg VARCHAR(128);

  IF NEW.check_in < CURDATE() THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Check-in date is in the past';
  END IF;

  SELECT rt.total_rooms, h.is_active
    INTO v_total, v_active
    FROM room_types rt
    JOIN hotels h ON h.hotel_id = rt.hotel_id
   WHERE rt.room_type_id = NEW.room_type_id
     FOR UPDATE OF rt;                 -- concurrent bookings of this room type wait here

  IF v_active IS NULL OR v_active = FALSE THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This hotel is not available for booking';
  END IF;

  SET v_night = NEW.check_in;
  WHILE v_night < NEW.check_out DO
    SELECT COALESCE(SUM(hb.num_rooms), 0)
      INTO v_booked
      FROM hotel_bookings hb
      JOIN bookings b ON b.booking_id = hb.booking_id
     WHERE hb.room_type_id = NEW.room_type_id
       AND b.status <> 'cancelled'
       AND hb.check_in <= v_night
       AND hb.check_out > v_night;

    IF v_booked + NEW.num_rooms > v_total THEN
      SET v_msg = CONCAT('Not enough rooms left on ', DATE_FORMAT(v_night, '%Y-%m-%d'));
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
    END IF;
    SET v_night = v_night + INTERVAL 1 DAY;
  END WHILE;
END$$

-- ---------- 5. Booking status: only allowed moves ----------
CREATE TRIGGER trg_bookings_before_update
BEFORE UPDATE ON bookings FOR EACH ROW
BEGIN
  DECLARE v_msg VARCHAR(128);
  IF NEW.status <> OLD.status AND NOT (
       (OLD.status = 'pending'   AND NEW.status IN ('confirmed', 'cancelled'))
    OR (OLD.status = 'confirmed' AND NEW.status IN ('completed', 'cancelled'))
  ) THEN
    SET v_msg = CONCAT('Booking status cannot change from ', OLD.status, ' to ', NEW.status);
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_msg;
  END IF;
END$$

-- ---------- 6. Cancelling gives seats and slots back (hotel rooms are computed live) ----------
CREATE TRIGGER trg_bookings_after_update
AFTER UPDATE ON bookings FOR EACH ROW
BEGIN
  IF NEW.status = 'cancelled' AND OLD.status <> 'cancelled' THEN
    UPDATE flights f
      JOIN (SELECT flight_id, SUM(num_passengers) AS n
              FROM flight_bookings
             WHERE booking_id = NEW.booking_id
             GROUP BY flight_id) x ON x.flight_id = f.flight_id
       SET f.available_seats = f.available_seats + x.n;

    UPDATE package_schedules s
      JOIN (SELECT schedule_id, SUM(num_people) AS n
              FROM package_bookings
             WHERE booking_id = NEW.booking_id
             GROUP BY schedule_id) x ON x.schedule_id = s.schedule_id
       SET s.available_slots = s.available_slots + x.n;
  END IF;
END$$

-- ---------- 7. Payments: only for pending bookings, exact amount ----------
CREATE TRIGGER trg_payments_before_insert
BEFORE INSERT ON payments FOR EACH ROW
BEGIN
  DECLARE v_status VARCHAR(20);
  DECLARE v_total DECIMAL(12,2);

  SELECT status, total_amount
    INTO v_status, v_total
    FROM bookings
   WHERE booking_id = NEW.booking_id
     FOR UPDATE;                       -- two payments for one booking cannot overlap

  IF v_status IS NULL OR v_status <> 'pending' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This booking is not waiting for payment';
  END IF;
  IF NEW.amount <> v_total THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payment amount must equal the booking total';
  END IF;
END$$

-- ---------- 8. A successful payment confirms the booking ----------
CREATE TRIGGER trg_payments_after_insert
AFTER INSERT ON payments FOR EACH ROW
BEGIN
  IF NEW.status = 'success' THEN
    UPDATE bookings SET status = 'confirmed' WHERE booking_id = NEW.booking_id;
  END IF;
END$$

-- ---------- 9. Reviews: only after a completed trip with that package ----------
CREATE TRIGGER trg_reviews_before_insert
BEFORE INSERT ON reviews FOR EACH ROW
BEGIN
  IF NOT EXISTS (
    SELECT 1
      FROM bookings b
      JOIN package_bookings pb ON pb.booking_id = b.booking_id
      JOIN package_schedules s ON s.schedule_id = pb.schedule_id
     WHERE b.user_id = NEW.user_id
       AND s.package_id = NEW.package_id
       AND b.status = 'completed'
  ) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'You can review a package only after completing a trip with it';
  END IF;
END$$

DELIMITER ;
```

### 存储过程：05\_procedures.sql

`sp_cancel_booking` 只做检查和改状态，归还座位交给触发器。它不自己 `START TRANSACTION` 或 `COMMIT`，由后端的会话提交，这样和 ORM 的事务不冲突。客户只能在第一项行程开始前取消，管理员不受这个限制。

```sql
USE travelgo;
DELIMITER $$

CREATE PROCEDURE sp_cancel_booking(
  IN p_booking_id INT,
  IN p_user_id    INT,
  IN p_is_admin   BOOLEAN
)
BEGIN
  DECLARE v_owner INT;
  DECLARE v_status VARCHAR(20);
  DECLARE v_first_day DATE;

  SELECT user_id, status
    INTO v_owner, v_status
    FROM bookings
   WHERE booking_id = p_booking_id
     FOR UPDATE;

  IF v_owner IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Booking not found';
  END IF;
  IF NOT p_is_admin AND v_owner <> p_user_id THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'You can only cancel your own bookings';
  END IF;
  IF v_status NOT IN ('pending', 'confirmed') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only pending or confirmed bookings can be cancelled';
  END IF;

  IF NOT p_is_admin THEN
    SELECT MIN(start_date) INTO v_first_day
      FROM v_booking_items
     WHERE booking_id = p_booking_id;
    IF v_first_day <= CURDATE() THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'The trip has started; please contact the agency to cancel';
    END IF;
  END IF;

  -- the status triggers check the move and give seats and slots back
  UPDATE bookings SET status = 'cancelled' WHERE booking_id = p_booking_id;
END$$

DELIMITER ;
```

### 视图：03\_views.sql

`v_booking_items` 把三种明细合成一张表，其他视图、存储过程和事件都在用它。`v_package_stats` 可以当作只读模型映射到 ORM（第 7 节）。

```sql
USE travelgo;

-- All items of all bookings in one shape: used by revenue reports and trip dates
CREATE OR REPLACE VIEW v_booking_items AS
SELECT fb.booking_id, 'flight' AS item_type, fb.subtotal,
       DATE(f.depart_time) AS start_date, DATE(f.arrive_time) AS end_date
  FROM flight_bookings fb
  JOIN flights f ON f.flight_id = fb.flight_id
UNION ALL
SELECT hb.booking_id, 'hotel', hb.subtotal, hb.check_in, hb.check_out
  FROM hotel_bookings hb
UNION ALL
SELECT pb.booking_id, 'package', pb.subtotal, s.start_date, s.end_date
  FROM package_bookings pb
  JOIN package_schedules s ON s.schedule_id = pb.schedule_id;

-- Revenue per month and product type (confirmed + completed bookings only)
CREATE OR REPLACE VIEW v_monthly_revenue AS
SELECT DATE_FORMAT(b.created_at, '%Y-%m') AS month,
       i.item_type,
       COUNT(DISTINCT b.booking_id) AS bookings,
       SUM(i.subtotal) AS revenue
  FROM bookings b
  JOIN v_booking_items i ON i.booking_id = b.booking_id
 WHERE b.status IN ('confirmed', 'completed')
 GROUP BY DATE_FORMAT(b.created_at, '%Y-%m'), i.item_type;

-- One row per package: rating, reviews, people sold, revenue
CREATE OR REPLACE VIEW v_package_stats AS
SELECT p.package_id, p.title, p.destination_id, d.city, d.country,
       p.duration_days, p.base_price, p.image_url, p.is_active,
       COALESCE(r.avg_rating, 0)   AS avg_rating,
       COALESCE(r.review_count, 0) AS review_count,
       COALESCE(s.people_sold, 0)  AS people_sold,
       COALESCE(s.revenue, 0)      AS revenue
  FROM tour_packages p
  JOIN destinations d ON d.destination_id = p.destination_id
  LEFT JOIN (SELECT package_id, ROUND(AVG(rating), 1) AS avg_rating, COUNT(*) AS review_count
               FROM reviews GROUP BY package_id) r ON r.package_id = p.package_id
  LEFT JOIN (SELECT ps.package_id, SUM(pb.num_people) AS people_sold, SUM(pb.subtotal) AS revenue
               FROM package_bookings pb
               JOIN package_schedules ps ON ps.schedule_id = pb.schedule_id
               JOIN bookings b ON b.booking_id = pb.booking_id
              WHERE b.status IN ('confirmed', 'completed')
              GROUP BY ps.package_id) s ON s.package_id = p.package_id;

-- Seats sold and load factor per flight
CREATE OR REPLACE VIEW v_flight_load AS
SELECT f.flight_id, a.code AS airline_code, f.flight_no,
       o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.total_seats,
       f.total_seats - f.available_seats AS seats_sold,
       ROUND((f.total_seats - f.available_seats) * 100 / f.total_seats, 1) AS load_factor_pct
  FROM flights f
  JOIN airlines a     ON a.airline_id = f.airline_id
  JOIN destinations o ON o.destination_id = f.origin_id
  JOIN destinations d ON d.destination_id = f.dest_id;
```

### 事件：06\_events.sql

事件只更新订单状态，归还库存仍由触发器完成。演示时不想等 30 分钟，可以把某个订单的 `created_at` 改早 31 分钟，再手动执行一次事件里的 UPDATE。

```sql
USE travelgo;
SET GLOBAL event_scheduler = ON;

-- Unpaid bookings hold seats for 30 minutes at most
CREATE EVENT ev_cancel_unpaid_bookings
ON SCHEDULE EVERY 5 MINUTE
DO
  UPDATE bookings
     SET status = 'cancelled'
   WHERE status = 'pending'
     AND created_at < NOW() - INTERVAL 30 MINUTE;

-- Confirmed bookings whose last item has ended become completed (opens reviews)
CREATE EVENT ev_complete_finished_bookings
ON SCHEDULE EVERY 1 DAY STARTS (CURRENT_DATE + INTERVAL 1 DAY + INTERVAL 1 HOUR)
DO
  UPDATE bookings b
     SET b.status = 'completed'
   WHERE b.status = 'confirmed'
     AND (SELECT MAX(i.end_date) FROM v_booking_items i WHERE i.booking_id = b.booking_id) < CURDATE();
```

## 7. 后端设计

后端分三层：路由收参数、调服务，服务里写业务规则和事务，模型只描述表。全部用异步写法：接口函数是 `async def`，数据库用 SQLAlchemy 的 `AsyncSession` 加 aiomysql 驱动，等数据库返回的时候服务器可以先处理别的请求。本节代码已在 FastAPI 0.143、SQLAlchemy 2.0.54、aiomysql 0.3.2 上跑通第 11 节的接口测试和并发测试。

| 层 | 目录 | 负责 | 不负责 |
| --- | --- | --- | --- |
| 路由 | `app/routers/` | 路径、参数、权限依赖，调用服务 | 写 SQL、管事务 |
| 服务 | `app/services/` | 业务规则、`commit` 和 `rollback` | HTTP 细节（只抛 `HTTPException`） |
| 模型 | `app/models/` | 一个类对应一张表或视图 | 建表 |
| 请求和响应 | `app/schemas/` | Pydantic 模型，校验输入、决定输出字段 | — |
| 公共 | `app/core/` | 配置、数据库连接、认证、错误处理 | — |

### ORM 约定

- 用 SQLAlchemy 2.0 写法：`Mapped[...]` 和 `mapped_column` 定义字段，查询用 `select()`。
- 所有数据库操作都要 `await`：`await db.scalar()`、`await db.scalars()`、`await db.get()`、`await db.execute()`、`await db.flush()`、`await db.commit()`、`await db.refresh()`。只有 `db.add()` 不用。
- 异步会话不能懒加载。要用关系属性（比如 `schedule.package`），就在查询时用 `joinedload()` 或 `selectinload()` 一起查出来，否则报 `MissingGreenlet`。
- 会话设了 `expire_on_commit=False`，提交后对象上的值还能直接读。但触发器改过的列（剩余座位、名额、付款后的订单状态）在内存里是旧值，要用新值先 `await db.refresh(obj)`。
- 会话关掉 autoflush。INSERT 只在 `flush()` 或 `commit()` 时发出，触发器报错也只会出现在这两处。
- 一个请求一个会话，由 `get_db` 提供。不要在 `asyncio.gather()` 里让几个任务共用同一个会话。
- 接口函数里不能有阻塞调用。bcrypt 这类耗 CPU 的函数用 `run_in_threadpool()` 放进线程；不用 `time.sleep()` 和 `requests`。
- 不调用 `Base.metadata.create_all()`，表只由 SQL 脚本建。
- 视图映射成只读模型（下面的 `PackageStats`），只用来查，不要 `add`。
- 第 10 节里用到递归 CTE 和窗口函数的报表，直接用 `text()` 执行原 SQL。报告要交 SQL 原文，这样代码和报告是同一份。
- 想看 ORM 实际发出的 SQL，把 `database.py` 里的 `echo` 改成 `True`，终端会打印每一条。
- 金额在 Python 里用 `Decimal`，在 JSON 里输出成数字：响应模型的金额字段用下面的 `Money` 类型。Pydantic 默认会把 Decimal 输出成字符串。

### core/config.py 与 core/database.py

```python
# app/core/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    jwt_secret: str
    jwt_expire_minutes: int = 1440
    upload_dir: str = "static/uploads"


settings = Settings()
```

```python
# app/core/database.py
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

engine = create_async_engine(
    settings.database_url,             # mysql+aiomysql://..., see .env.example
    isolation_level="READ COMMITTED",  # needed by the hotel-room trigger, see section 6
    pool_pre_ping=True,
    echo=False,                        # True prints every SQL statement the ORM sends
)
SessionLocal = async_sessionmaker(
    engine,
    autoflush=False,
    expire_on_commit=False,  # keep loaded values after commit; reading expired ones would need I/O
)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with SessionLocal() as db:
        yield db  # leaving the block closes the session and rolls back anything not committed
```

### 模型写法（节选）

其余模型照同样的写法，字段和第 5 节一一对应。订单和旅客是多对多，用 `secondary` 指向中间表：

```python
# app/models/__init__.py (excerpt)
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, Numeric, String, Table, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

booking_travelers = Table(
    "booking_travelers",
    Base.metadata,
    Column("booking_id", ForeignKey("bookings.booking_id"), primary_key=True),
    Column("traveler_id", ForeignKey("travelers.traveler_id"), primary_key=True),
)


class Booking(Base):
    __tablename__ = "bookings"
    booking_id: Mapped[int] = mapped_column(primary_key=True)
    booking_code: Mapped[str] = mapped_column(String(20), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    status: Mapped[str] = mapped_column(
        Enum("pending", "confirmed", "completed", "cancelled"), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="bookings")
    flights: Mapped[list["FlightBooking"]] = relationship(back_populates="booking")
    hotels: Mapped[list["HotelBooking"]] = relationship(back_populates="booking")
    packages: Mapped[list["PackageBooking"]] = relationship(back_populates="booking")
    travelers: Mapped[list["Traveler"]] = relationship(secondary=booking_travelers)
    payments: Mapped[list["Payment"]] = relationship(back_populates="booking")


class FlightBooking(Base):
    __tablename__ = "flight_bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    booking_id: Mapped[int] = mapped_column(ForeignKey("bookings.booking_id"))
    flight_id: Mapped[int] = mapped_column(ForeignKey("flights.flight_id"))
    num_passengers: Mapped[int]
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    booking: Mapped["Booking"] = relationship(back_populates="flights")
    flight: Mapped["Flight"] = relationship()


class Traveler(Base):
    __tablename__ = "travelers"
    traveler_id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    passport_no: Mapped[str] = mapped_column(String(20), unique=True)
    date_of_birth: Mapped[date] = mapped_column(Date)


class PackageStats(Base):
    """Read-only: maps the view v_package_stats."""
    __tablename__ = "v_package_stats"
    package_id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]
    destination_id: Mapped[int]
    city: Mapped[str]
    duration_days: Mapped[int]
    base_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    is_active: Mapped[bool]
    avg_rating: Mapped[Decimal] = mapped_column(Numeric(3, 1))
    review_count: Mapped[int]
    people_sold: Mapped[int]
```

### 认证：core/security.py

密码用 bcrypt 哈希，登录后发 JWT。路由里写 `user: CurrentUser` 就要求登录，写 `admin: AdminUser` 就要求管理员。bcrypt 只接受 72 字节以内的密码，注册时把长度限制在 8–64 位。

bcrypt 每次哈希或校验要花 0.3 秒左右的 CPU。在 `async def` 里直接调用，这 0.3 秒里整个服务都不能处理别的请求，所以用 `run_in_threadpool()` 放进线程。实测同时 10 个登录：放线程里共 1.4 秒，其间另一个请求 0.05 秒就返回；直接调用共 2.9 秒，那个请求要等 2.6 秒。

```python
from datetime import datetime, timedelta, timezone
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models import User


# bcrypt spends about 0.3 s of CPU on purpose. Called directly it would freeze the
# event loop and every other request, so it runs in a worker thread instead.
async def hash_password(password: str) -> str:
    hashed = await run_in_threadpool(bcrypt.hashpw, password.encode(), bcrypt.gensalt())
    return hashed.decode()


async def verify_password(password: str, password_hash: str) -> bool:
    return await run_in_threadpool(bcrypt.checkpw, password.encode(), password_hash.encode())


def create_token(user: User) -> str:
    payload = {
        "sub": str(user.user_id),  # PyJWT requires "sub" to be a string
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


bearer = HTTPBearer(auto_error=False)
DB = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    db: DB, cred: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> User:
    if cred is None:
        raise HTTPException(401, "Please log in")
    try:
        payload = jwt.decode(cred.credentials, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Login expired, please log in again")
    user = await db.get(User, int(payload["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(401, "Account not found or disabled")
    return user


async def require_admin(user: Annotated[User, Depends(get_current_user)]) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admins only")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
AdminUser = Annotated[User, Depends(require_admin)]
```

### 错误处理：core/errors.py

所有 MySQL 错误在这里统一翻译成 HTTP 错误，路由和服务里不用再写 try/except。前端只看返回的 `detail`：

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

# MySQL error number -> (HTTP status, message shown to the user; None = use MySQL's own text)
MYSQL_ERRORS = {
    1644: (409, None),  # SIGNAL from a trigger or stored procedure
    1062: (409, "This value already exists"),
    1451: (409, "This record is used by other data and cannot be deleted; deactivate it instead"),
    1452: (400, "A referenced record does not exist"),
    3819: (400, None),  # CHECK constraint, message names the constraint
    1213: (409, "Please try again"),  # deadlock
    1205: (409, "Please try again"),  # lock wait timeout
}

CHECK_MESSAGES = {
    "chk_flights_time": "Arrival must be after departure",
    "chk_flights_route": "Origin and destination must be different",
    "chk_flights_seats": "Total seats cannot be lower than the seats already sold",
    "chk_schedules_slots": "Total slots cannot be lower than the slots already sold",
    "chk_hb_dates": "Check-out must be after check-in",
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DBAPIError)
    async def mysql_error(request: Request, exc: DBAPIError):
        errno, text = (exc.orig.args + (None, None))[:2] if exc.orig else (None, None)
        status, message = MYSQL_ERRORS.get(errno, (500, "Database error"))
        if errno == 3819:
            message = next((m for name, m in CHECK_MESSAGES.items() if name in str(text)), text)
        return JSONResponse(status_code=status, content={"detail": message or text, "mysql_errno": errno})
```

### 下单、付款、取消：services/booking\_service.py

下单是系统里最重要的事务。后端负责这些数据库不管的规则：

- 至少有一项航班、酒店或套餐；至少一位旅客，护照号不重复。
- 价格只从数据库读，前端传来的价格不用。机票和套餐的数量等于旅客人数。
- 住宿 1–30 晚，房间数 × 每间人数要住得下全部旅客。
- 旅客按护照号复用；同一护照号姓名或生日不同，就拒绝。
- 明细按 id 从小到大插入。两个订单包含同样两个航班时，都先锁小的再锁大的，不会互相等待死锁。

```python
import secrets
from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import (Booking, Flight, FlightBooking, HotelBooking, PackageBooking,
                        PackageSchedule, Payment, RoomType, Traveler, User)
from app.schemas.booking import BookingCreate, PaymentCreate


def new_booking_code() -> str:
    return f"BK{date.today():%Y%m%d}{secrets.token_hex(3).upper()}"  # e.g. BK20261017A3F9C2


async def create_booking(db: AsyncSession, user: User, data: BookingCreate) -> Booking:
    if not (data.flights or data.hotels or data.packages):
        raise HTTPException(400, "A booking needs at least one flight, hotel or package")
    people = len(data.travelers)
    if len({t.passport_no for t in data.travelers}) != people:
        raise HTTPException(400, "Each traveler needs a different passport number")

    try:
        booking = Booking(booking_code=new_booking_code(), user_id=user.user_id)
        db.add(booking)

        # Travelers: reuse the row with the same passport, or create a new one
        for t in data.travelers:
            traveler = await db.scalar(select(Traveler).where(Traveler.passport_no == t.passport_no))
            if traveler is None:
                traveler = Traveler(**t.model_dump())
            elif (traveler.full_name.lower(), traveler.date_of_birth) != (t.full_name.lower(), t.date_of_birth):
                raise HTTPException(409, f"Passport {t.passport_no} is registered with different details")
            booking.travelers.append(traveler)

        total = Decimal("0")
        # Prices come from the database, quantities from the traveler count.
        # Sorting by id makes every booking lock rows in the same order (avoids deadlocks).
        for item in sorted(data.flights, key=lambda i: i.flight_id):
            flight = await db.get(Flight, item.flight_id)
            if flight is None:
                raise HTTPException(404, f"Flight {item.flight_id} not found")
            subtotal = flight.price * people
            booking.flights.append(FlightBooking(
                flight_id=flight.flight_id, num_passengers=people, subtotal=subtotal))
            total += subtotal

        for item in sorted(data.hotels, key=lambda i: i.room_type_id):
            room = await db.get(RoomType, item.room_type_id)
            if room is None:
                raise HTTPException(404, f"Room type {item.room_type_id} not found")
            nights = (item.check_out - item.check_in).days
            if not 1 <= nights <= 30:
                raise HTTPException(400, "A hotel stay must be 1 to 30 nights")
            if room.capacity * item.num_rooms < people:
                raise HTTPException(400, f"{item.num_rooms} {room.name} room(s) cannot fit {people} travelers")
            subtotal = room.price_per_night * nights * item.num_rooms
            booking.hotels.append(HotelBooking(
                room_type_id=room.room_type_id, check_in=item.check_in, check_out=item.check_out,
                num_rooms=item.num_rooms, subtotal=subtotal))
            total += subtotal

        for item in sorted(data.packages, key=lambda i: i.schedule_id):
            # An async session cannot lazy-load schedule.package later, so load it now
            schedule = await db.get(PackageSchedule, item.schedule_id,
                                    options=[joinedload(PackageSchedule.package)])
            if schedule is None:
                raise HTTPException(404, f"Departure {item.schedule_id} not found")
            subtotal = schedule.package.base_price * people
            booking.packages.append(PackageBooking(
                schedule_id=schedule.schedule_id, num_people=people, subtotal=subtotal))
            total += subtotal

        booking.total_amount = total
        await db.flush()   # the INSERTs run here; the triggers check and take seats, rooms and slots
        await db.commit()  # everything above is saved together, or nothing is
    except Exception:
        await db.rollback()
        raise              # HTTPException goes out as is; MySQL errors are translated in core/errors.py
    await db.refresh(booking)  # created_at is filled in by MySQL
    return booking


async def pay_booking(db: AsyncSession, user: User, booking_id: int, data: PaymentCreate) -> Booking:
    booking = await db.get(Booking, booking_id)
    if booking is None or booking.user_id != user.user_id:
        raise HTTPException(404, "Booking not found")
    db.add(Payment(booking_id=booking.booking_id, amount=booking.total_amount,
                   method=data.method, status=data.result))
    await db.commit()          # trigger checks the booking; a successful payment confirms it
    await db.refresh(booking)  # the trigger changed bookings.status, so reload it
    return booking


async def cancel_booking(db: AsyncSession, user: User, booking_id: int) -> None:
    await db.execute(text("CALL sp_cancel_booking(:booking_id, :user_id, :is_admin)"),
                     {"booking_id": booking_id, "user_id": user.user_id, "is_admin": user.role == "admin"})
    await db.commit()
```

### 请求模型与路由：schemas/booking.py、routers/bookings.py、main.py

```python
# app/schemas/booking.py
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

# Decimal inside Python, a plain number in JSON
Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class TravelerIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    passport_no: str = Field(min_length=5, max_length=20)
    date_of_birth: date


class FlightItemIn(BaseModel):
    flight_id: int


class HotelItemIn(BaseModel):
    room_type_id: int
    check_in: date
    check_out: date
    num_rooms: int = Field(ge=1, le=10)


class PackageItemIn(BaseModel):
    schedule_id: int


class BookingCreate(BaseModel):
    flights: list[FlightItemIn] = []
    hotels: list[HotelItemIn] = []
    packages: list[PackageItemIn] = []
    travelers: list[TravelerIn] = Field(min_length=1, max_length=9)


class PaymentCreate(BaseModel):
    method: Literal["card", "ewallet", "transfer"]
    result: Literal["success", "failed"] = "success"  # simulated gateway outcome


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    booking_id: int
    booking_code: str
    status: str
    total_amount: Money
    created_at: datetime
```

```python
# app/routers/bookings.py
from fastapi import APIRouter, status

from app.core.security import DB, CurrentUser
from app.schemas.booking import BookingCreate, BookingOut, PaymentCreate
from app.services import booking_service

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
async def create_booking(data: BookingCreate, user: CurrentUser, db: DB):
    return await booking_service.create_booking(db, user, data)


@router.post("/{booking_id}/payments", response_model=BookingOut)
async def pay(booking_id: int, data: PaymentCreate, user: CurrentUser, db: DB):
    return await booking_service.pay_booking(db, user, booking_id, data)


@router.post("/{booking_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel(booking_id: int, user: CurrentUser, db: DB):
    await booking_service.cancel_booking(db, user, booking_id)
```

```python
# app/main.py
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import engine
from app.core.errors import register_error_handlers
from app.routers import auth, bookings, catalog


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield                   # the server runs here
    await engine.dispose()  # then the pooled MySQL connections are closed cleanly


app = FastAPI(title="TravelGo API", lifespan=lifespan)
register_error_handlers(app)
app.include_router(auth.router)
app.include_router(catalog.router)
app.include_router(bookings.router)

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)  # folder is git-ignored, create it
app.mount("/static", StaticFiles(directory="static"), name="static")  # uploaded images
```

其余路由（认证、商品、评价、后台）照 `bookings.py` 的写法，接口清单见第 8 节。路由函数都写成 async def，调用服务函数时加 await。后台路由统一在参数里写 `admin: AdminUser`。

## 8. API 接口清单

共 69 个接口，全部以 `/api` 开头，请求和响应都是 JSON。后端写好后，`http://localhost:8000/docs` 会自动生成同样的清单，前端可以直接在上面试。

通用约定：

- 权限分三种：公开、客户、管理员。需要登录的接口在请求头带 `Authorization: Bearer <token>`。
- 列表接口支持 `?page=1&size=20`，返回 `{"items": [...], "total": 135, "page": 1, "size": 20}`。
- 日期写 `2026-11-05`，时间写 `2026-11-05T08:00:00`（WIB，不带时区），金额是数字。
- 出错时返回 `{"detail": "错误信息"}`，前端直接把 `detail` 显示给用户。422 是 FastAPI 自动返回的参数格式错误，它的 `detail` 是一个数组。

| 状态码 | 含义 | 例子 |
| --- | --- | --- |
| 200 / 201 / 204 | 成功 / 已创建 / 成功但无内容 | 取消订单返回 204 |
| 400 | 输入不符合业务规则 | 住宿超过 30 晚 |
| 401 | 没登录或登录过期 | 前端跳回登录页 |
| 403 | 没有权限 | 客户访问后台接口 |
| 404 | 数据不存在 | 订单号不对 |
| 409 | 和已有数据冲突 | 座位不足、邮箱已注册、订单状态不对 |
| 422 | 参数格式不对 | 日期写成 05/11/2026 |

### 认证与个人资料

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| POST | /api/auth/register | 公开 | 注册客户：email、password（8–64 位）、full\_name、phone |
| POST | /api/auth/login | 公开 | 返回 access\_token 和 user（含 role） |
| GET | /api/auth/me | 客户 / 管理员 | 当前用户 |
| PUT | /api/users/me | 客户 / 管理员 | 修改 full\_name、phone |
| PUT | /api/users/me/password | 客户 / 管理员 | old\_password、new\_password |

### 前台查询

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| GET | /api/destinations | 公开 | 全部目的地，给下拉框用 |
| GET | /api/destinations/popular?limit=8 | 公开 | 热门目的地（Q14） |
| GET | /api/airlines | 公开 | 航空公司，给筛选用 |
| GET | /api/flights/search | 公开 | Q1。参数 origin\_id、dest\_id、date、passengers、airline\_ids、min\_price、max\_price、sort（price / depart） |
| GET | /api/flights/{flight\_id} | 公开 | 航班详情 |
| GET | /api/hotels/search | 公开 | Q2，只返回有空房的酒店。参数 destination\_id、check\_in、check\_out、rooms、min\_star |
| GET | /api/hotels/{hotel\_id} | 公开 | 酒店详情 |
| GET | /api/hotels/{hotel\_id}/rooms?check\_in&check\_out | 公开 | Q3，每种房型在这几晚的剩余房间 |
| GET | /api/packages | 公开 | Q4，含平均分。参数 destination\_id、min\_price、max\_price、min\_days、max\_days、sort、page、size |
| GET | /api/packages/featured?limit=6 | 公开 | 首页推荐，按评分和销量 |
| GET | /api/packages/{package\_id} | 公开 | 详情 + 今天以后的出发日期和剩余名额 |
| GET | /api/packages/{package\_id}/reviews | 公开 | 评价列表，分页 |

### 客户：订单与评价

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| POST | /api/bookings | 客户 | 下单，返回 201 和 pending 订单 |
| GET | /api/bookings/my?status | 客户 | 我的订单（Q9），分页 |
| GET | /api/bookings/{booking\_id} | 本人或管理员 | 订单详情：明细、旅客、付款记录、能否取消和评价 |
| POST | /api/bookings/{booking\_id}/payments | 本人 | 模拟付款：method、result（success / failed） |
| POST | /api/bookings/{booking\_id}/cancel | 本人或管理员 | 调用 sp\_cancel\_booking，返回 204 |
| POST | /api/reviews | 客户 | package\_id、rating（1–5）、comment；资格由触发器检查 |

### 后台（全部要求管理员）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | /api/admin/dashboard | Q17 统计卡片、近 12 个月收入、收入构成、最新 5 单、Q18 低库存 |
| GET、POST | /api/admin/destinations | 列表、新增 |
| PUT、DELETE | /api/admin/destinations/{id} | 修改、删除（被引用时 409） |
| GET、POST | /api/admin/airlines | 列表、新增 |
| PUT、DELETE | /api/admin/airlines/{id} | 修改、删除 |
| GET、POST | /api/admin/flights | 列表（含已售座位，可按航班号、航司、日期筛选）、新增 |
| PUT | /api/admin/flights/{id} | 修改；改 total\_seats 时触发器会调整剩余座位 |
| PATCH | /api/admin/flights/{id}/status | `{"is_active": false}` 停用或启用 |
| DELETE | /api/admin/flights/{id} | 没有订单才能删，否则 409 |
| GET、POST | /api/admin/hotels | 列表、新增 |
| GET、PUT | /api/admin/hotels/{id} | 详情（含房型）、修改 |
| PATCH | /api/admin/hotels/{id}/status | 停用或启用 |
| POST | /api/admin/hotels/{id}/room-types | 新增房型 |
| PUT、DELETE | /api/admin/room-types/{id} | 修改、删除房型 |
| GET、POST | /api/admin/packages | 列表、新增 |
| GET、PUT | /api/admin/packages/{id} | 详情（含出发日期）、修改 |
| PATCH | /api/admin/packages/{id}/status | 停用或启用 |
| POST | /api/admin/packages/{id}/schedules | 新增出发日期 |
| PUT、DELETE | /api/admin/schedules/{id} | 修改、删除出发日期 |
| POST | /api/admin/uploads | 上传图片（multipart，字段名 file，2 MB 以内，jpg / png / webp），返回 `{"url": "/static/uploads/<uuid>.jpg"}` |
| GET | /api/admin/bookings | 订单列表，可按 status、date\_from、date\_to 筛选，q 搜订单号或客户名 |
| GET | /api/admin/bookings/{id} | 订单详情 |
| PATCH | /api/admin/bookings/{id}/status | `{"status": "confirmed"}` 或 `"completed"`；取消走 cancel 接口 |
| GET | /api/admin/bookings/export.csv | 按当前筛选条件导出 CSV |
| GET | /api/admin/users | 用户列表（含订单数），可搜索 |
| GET | /api/admin/users/{id} | 用户详情和订单历史 |
| PATCH | /api/admin/users/{id}/status | `{"is_active": false}`；不能停用自己 |
| GET | /api/admin/reviews | 评价列表，可按 package\_id、rating 筛选 |
| DELETE | /api/admin/reviews/{id} | 删除评价 |
| GET | /api/admin/reports/monthly-revenue?from=2026-01&to=2026-12 | Q12 |
| GET | /api/admin/reports/top-packages?limit=5 | Q13 |
| GET | /api/admin/reports/top-destinations?limit=5 | Q14 |
| GET | /api/admin/reports/flight-load?date\_from&date\_to | Q15 |
| GET | /api/admin/reports/hotel-occupancy?month=2026-11 | Q16 |
| GET | /api/admin/reports/top-customers?limit=10 | Q19 |

### 示例：登录

```json
POST /api/auth/login
{ "email": "andi@example.com", "password": "Customer@123" }

200
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": { "user_id": 2, "full_name": "Andi Wijaya", "role": "customer" }
}
```

### 示例：搜索机票

```json
GET /api/flights/search?origin_id=1&dest_id=2&date=2026-11-05&passengers=2&sort=price

200
[
  {
    "flight_id": 5, "airline": "Garuda Indonesia", "flight_no": "GA874",
    "origin": "CGK", "destination": "NRT",
    "depart_time": "2026-11-05T08:00:00", "arrive_time": "2026-11-05T15:30:00",
    "price": 6500000, "available_seats": 178
  }
]
```

### 示例：下单

前端不传价格和人数。机票和套餐的人数等于 travelers 的个数，酒店只传房间数。

```json
POST /api/bookings
{
  "flights":  [ { "flight_id": 5 } ],
  "hotels":   [ { "room_type_id": 2, "check_in": "2026-11-05", "check_out": "2026-11-10", "num_rooms": 1 } ],
  "packages": [],
  "travelers": [
    { "full_name": "Andi Wijaya", "passport_no": "B1234567", "date_of_birth": "1990-04-12" },
    { "full_name": "Rina Putri",  "passport_no": "C3456789", "date_of_birth": "1998-11-03" }
  ]
}

201
{ "booking_id": 6, "booking_code": "BK20261017A3F9C2", "status": "pending",
  "total_amount": 25500000, "created_at": "2026-10-17T09:12:00" }

409
{ "detail": "Not enough seats left on this flight", "mysql_errno": 1644 }
```

### 示例：订单详情

「我的订单」详情页和付款成功页都用这个结构。`can_cancel` 和 `can_review` 由后端算好，前端只管显示或隐藏按钮。

```json
GET /api/bookings/6

200
{
  "booking_id": 6, "booking_code": "BK20261017A3F9C2", "status": "confirmed",
  "total_amount": 25500000, "created_at": "2026-10-17T09:12:00", "can_cancel": true,
  "flights": [ { "flight_id": 5, "flight_no": "GA874", "airline": "Garuda Indonesia",
                 "origin": "CGK", "destination": "NRT",
                 "depart_time": "2026-11-05T08:00:00", "arrive_time": "2026-11-05T15:30:00",
                 "num_passengers": 2, "subtotal": 13000000 } ],
  "hotels":  [ { "hotel_id": 1, "hotel_name": "Shinjuku Grand Hotel", "room_type": "Deluxe",
                 "check_in": "2026-11-05", "check_out": "2026-11-10", "num_rooms": 1, "subtotal": 12500000 } ],
  "packages": [],
  "travelers": [ { "full_name": "Andi Wijaya", "passport_no": "B1234567", "date_of_birth": "1990-04-12" },
                 { "full_name": "Rina Putri", "passport_no": "C3456789", "date_of_birth": "1998-11-03" } ],
  "payments": [ { "payment_id": 7, "method": "card", "status": "failed", "amount": 25500000, "paid_at": "2026-10-17T09:15:00" },
                 { "payment_id": 8, "method": "ewallet", "status": "success", "amount": 25500000, "paid_at": "2026-10-17T09:16:00" } ]
}
```

套餐明细的每一项多一个 `can_review` 字段：订单是 completed，并且这位客户还没评过这个套餐，就是 true。

## 9. 前端设计

前台和后台在同一个 Vue 项目里，靠路由和两套布局区分。界面文字用英文，金额显示成 Rp 8.500.000，时间后面标 WIB。下面的公共代码已用 Vue 3.5、Vue Router 5、Pinia 4、Element Plus 2.14、Vite 8 构建通过，路由守卫在浏览器里测过。

### 项目搭建（第 7 周，两人一起）

```bash
npm create vue@latest frontend     # 选 Router 和 Pinia，不选 TypeScript
cd frontend
npm install element-plus axios dayjs echarts vue-echarts
```

```js
// src/main.js
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(createPinia()) // before the router: the route guard uses the auth store
app.use(router)
app.use(ElementPlus)
app.mount('#app')
```

### 路由与权限

前台页面套在 `CustomerLayout`（顶部导航），后台页面套在 `AdminLayout`（左侧菜单）。需要登录的页面在 `meta` 里标 `requiresAuth`，后台标 `role: 'admin'`，子路由会继承。未登录访问会跳到 `/login?redirect=原地址`，客户访问后台会回到首页。

```js
// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import CustomerLayout from '@/layouts/CustomerLayout.vue'
import AdminLayout from '@/layouts/AdminLayout.vue'

const customer = (file) => () => import(`@/views/customer/${file}.vue`)
const admin = (file) => () => import(`@/views/admin/${file}.vue`)
const login = { requiresAuth: true }

const routes = [
  { path: '/login', component: customer('Login') },
  { path: '/register', component: customer('Register') },
  {
    path: '/',
    component: CustomerLayout,
    children: [
      { path: '', component: customer('Home') },
      { path: 'flights', component: customer('FlightSearch') },
      { path: 'hotels', component: customer('HotelSearch') },
      { path: 'hotels/:id', component: customer('HotelDetail') },
      { path: 'packages', component: customer('PackageList') },
      { path: 'packages/:id', component: customer('PackageDetail') },
      { path: 'checkout', component: customer('Checkout'), meta: login },
      { path: 'my-bookings', component: customer('MyBookings'), meta: login },
      { path: 'my-bookings/:id', component: customer('BookingDetail'), meta: login },
      { path: 'my-bookings/:id/review/:packageId', component: customer('WriteReview'), meta: login },
      { path: 'profile', component: customer('Profile'), meta: login },
    ],
  },
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAuth: true, role: 'admin' }, // children inherit this
    children: [
      { path: '', component: admin('Dashboard') },
      { path: 'destinations', component: admin('Destinations') },
      { path: 'hotels', component: admin('Hotels') },
      { path: 'hotels/:id', component: admin('HotelEdit') },
      { path: 'flights', component: admin('Flights') },
      { path: 'packages', component: admin('Packages') },
      { path: 'packages/:id', component: admin('PackageEdit') },
      { path: 'bookings', component: admin('Bookings') },
      { path: 'bookings/:id', component: admin('BookingDetail') },
      { path: 'users', component: admin('Users') },
      { path: 'users/:id', component: admin('UserDetail') },
      { path: 'reviews', component: admin('Reviews') },
      { path: 'reports', component: admin('Reports') },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.meta.role === 'admin' && !auth.isAdmin) {
    return '/'
  }
})

export default router
```

### 请求封装：api/http.js

所有请求都走这个 Axios 实例。它自动带 token，直接返回响应内容，并把后端的 `detail` 弹出来。页面里不用再写错误提示，`catch` 里只处理自己的收尾，比如关掉 loading。

```js
// src/api/http.js
import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'
import { useAuthStore } from '@/stores/auth'

const http = axios.create({ baseURL: '/api', timeout: 15000 })

// attach the token to every request
http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) config.headers.Authorization = `Bearer ${auth.token}`
  return config
})

// return the body directly; show every error in one place
http.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    if (status === 401) {
      useAuthStore().logout()
      router.push({ path: '/login', query: { redirect: router.currentRoute.value.fullPath } })
    }
    // 422 from FastAPI has a list in detail
    ElMessage.error(Array.isArray(detail) ? 'Please check the highlighted fields' : detail || 'Network error')
    return Promise.reject(error)
  },
)

export default http
```

```js
// src/api/bookings.js (one file like this per area: auth, catalog, bookings, admin)
import http from './http'

export const createBooking = (body) => http.post('/bookings', body)
export const payBooking = (id, method, result = 'success') => http.post(`/bookings/${id}/payments`, { method, result })
export const cancelBooking = (id) => http.post(`/bookings/${id}/cancel`)
export const getBooking = (id) => http.get(`/bookings/${id}`)
export const myBookings = (params) => http.get('/bookings/my', { params })

// the export needs the token, so a plain <a href> does not work: fetch it as a blob
export async function downloadBookingsCsv(params) {
  const blob = await http.get('/admin/bookings/export.csv', { params, responseType: 'blob' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'bookings.csv'
  link.click()
  URL.revokeObjectURL(url)
}
```

### 状态：stores/auth.js 与 stores/cart.js

登录状态和购物车都存在 localStorage，刷新页面不会丢。购物车有一个统一的人数：一个订单里的旅客走全部行程，所以人数不同的项目不能放进同一个购物车。购物车里的价格只用来预览，提交时不发给后端。

```js
// src/stores/auth.js
import { defineStore } from 'pinia'
import http from '@/api/http'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null'),
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
    isAdmin: (state) => state.user?.role === 'admin',
  },
  actions: {
    async login(email, password) {
      const data = await http.post('/auth/login', { email, password })
      this.token = data.access_token
      this.user = data.user
      localStorage.setItem('token', this.token)
      localStorage.setItem('user', JSON.stringify(this.user))
    },
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },
  },
})
```

```js
// src/stores/cart.js
import { defineStore } from 'pinia'

const KEY = 'cart'
const empty = () => ({ people: 0, flights: [], hotels: [], packages: [] })

export const useCartStore = defineStore('cart', {
  state: () => JSON.parse(localStorage.getItem(KEY) || 'null') ?? empty(),
  getters: {
    count: (s) => s.flights.length + s.hotels.length + s.packages.length,
    // preview only: the backend recalculates the real total from database prices
    estimate: (s) =>
      s.flights.reduce((sum, f) => sum + f.price * s.people, 0) +
      s.hotels.reduce((sum, h) => sum + h.price_per_night * h.nights * h.num_rooms, 0) +
      s.packages.reduce((sum, p) => sum + p.price * s.people, 0),
  },
  actions: {
    // one booking = one group of travelers on every item
    canUsePeople(n) {
      return this.count === 0 || this.people === n
    },
    add(kind, item, people) {
      if (!this.canUsePeople(people)) return false
      const key = { flights: 'flight_id', hotels: null, packages: 'schedule_id' }[kind]
      if (key && this[kind].some((x) => x[key] === item[key])) return false // already in the trip
      this.people = people
      this[kind].push(item)
      this.save()
      return true
    },
    remove(kind, index) {
      this[kind].splice(index, 1)
      if (this.count === 0) this.people = 0
      this.save()
    },
    toRequest(travelers) {
      return {
        flights: this.flights.map((f) => ({ flight_id: f.flight_id })),
        hotels: this.hotels.map(({ room_type_id, check_in, check_out, num_rooms }) =>
          ({ room_type_id, check_in, check_out, num_rooms })),
        packages: this.packages.map((p) => ({ schedule_id: p.schedule_id })),
        travelers,
      }
    },
    clear() {
      Object.assign(this, empty())
      this.save()
    },
    save() {
      localStorage.setItem(KEY, JSON.stringify(this.$state))
    },
  },
})
```

```js
// src/utils/format.js
import dayjs from 'dayjs'

const rupiah = new Intl.NumberFormat('id-ID', { style: 'currency', currency: 'IDR', maximumFractionDigits: 0 })

export const money = (value) => rupiah.format(value)                         // Rp 8.500.000
export const formatDate = (value) => dayjs(value).format('DD MMM YYYY')       // 05 Nov 2026
export const formatTime = (value) => dayjs(value).format('DD MMM, HH:mm') + ' WIB'
export const duration = (from, to) => {                                       // 7h 30m
  const minutes = dayjs(to).diff(dayjs(from), 'minute')
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`
}
```

### 前台页面规格

| 页面 | 内容 | 交互和规则 |
| --- | --- | --- |
| 首页 | 顶部导航（Flights、Hotels、Packages、购物车角标、登录或用户菜单）；三合一搜索框；8 个热门目的地卡片；6 个推荐套餐卡片 | 搜索时把条件放进 URL 参数再跳转，结果页刷新不丢；点目的地跳到 `/packages?destination_id=` |
| 登录 / 注册 | 邮箱、密码；注册多姓名和电话 | 前端先校验邮箱格式和密码 8–64 位；登录后有 `redirect` 就回去，没有就客户去首页、管理员去 `/admin` |
| 机票搜索结果 | 可修改的搜索条；左侧筛选：航司、价格、起飞时段；结果卡片：航司、航班号、起降时间、时长、每人价格、剩余座位 | 剩余少于 5 个标红；Select 加入行程，人数和购物车不一致时弹窗提示 |
| 酒店搜索 | 城市、入住、退房、房间数；结果卡片：图、星级、起价、剩余房间 | 只显示有空房的酒店；退房早于入住或超过 30 晚时不发请求 |
| 酒店详情 | 图片、介绍、地址；日期选择；房型表：可住人数、每晚价格、剩余、数量、小计 | 改日期就重新请求房型；剩余为 0 的行禁用；小计 = 晚数 × 每晚价格 × 房间数；住不下全部旅客时提示 |
| 套餐列表 | 筛选：目的地、价格、天数；排序：评分、价格、销量；卡片 | 分页 |
| 套餐详情 | 大图、标题、评分；行程（按天分段）；出发日期单选，显示剩余名额；评价列表 | 名额为 0 的日期禁用；总价 = 每人价格 × 人数 |
| 结账与付款 | 三步：确认行程（可删除项目）、填旅客（每人姓名、护照号、生日）、付款（方式单选和演示用的「模拟失败」开关） | 第一次点 Pay 先调 `createBooking` 再调 `payBooking`；付款失败订单仍是 pending，可以重试；下单成功就 `cart.clear()`；409 时显示原因并留在本页；提示 30 分钟内不付款会自动取消 |
| 我的订单 | 按状态的标签页；卡片：订单号、日期、状态标签、总额、包含的项目 | 状态颜色：pending 橙、confirmed 绿、completed 灰、cancelled 红 |
| 订单详情 | 明细、旅客、付款记录；按钮：去付款、取消、打印、写评价 | 按钮是否出现看 `status`、`can_cancel`、`can_review`；取消前弹确认框；打印用 `window.print()` 加打印样式 |
| 写评价 | 1–5 星、评论（最多 1000 字） | 提交后回到订单详情 |
| 个人资料 | 姓名、电话；修改密码 | 改密码要先输旧密码 |

### 后台页面规格

| 模块 | 内容 | 交互和规则 |
| --- | --- | --- |
| Dashboard | 4 个统计卡片；近 12 个月收入图（机票、酒店、套餐三条线）；收入构成饼图；最新 5 单；低库存列表 | 只调一个接口 `/api/admin/dashboard`；低库存点进对应航班或套餐 |
| 目的地 | 表格 + 弹窗表单（城市、国家、机场代码 3 位大写、介绍、图片链接） | 删除前确认；被引用时显示 409 的提示 |
| 酒店与房型 | 酒店表格（名称、城市、星级、房型数、启用开关）；编辑页：酒店表单 + 房型子表 | 启用开关调 PATCH status；房型在弹窗里增改 |
| 航班 | 两个标签页：航班、航空公司。航班表格可按航班号、航司、日期筛选；列：航班号、航线（CGK → NRT）、起降时间、价格、已售 / 总座位、启用开关 | 前端也检查：出发地和目的地不同、到达晚于出发、价格和座位大于 0；有订单的航班删除会 409，提示改用停用 |
| 套餐与出发日期 | 套餐表格；编辑页：表单（标题、目的地、天数、价格、简介、行程、图片）+ 出发日期子表（开始、结束、总名额、剩余名额只读） | 结束日期默认 = 开始日期 + 天数 − 1；图片用 el-upload 传到 `/api/admin/uploads`，要在 headers 里带 token |
| 订单 | 筛选：状态、日期范围、订单号或客户名；表格；导出 CSV；详情页：客户、明细、旅客、付款 | 详情页只显示状态图允许的按钮（确认、完成、取消）；导出用 `downloadBookingsCsv` |
| 用户 | 表格：姓名、邮箱、电话、订单数、注册日期、启用开关；详情页：订单历史 | 不能停用自己，后端也会拦 |
| 评价 | 表格：套餐、客户、星级、评论、日期；按套餐和星级筛选 | 删除前确认 |
| 报表 | 月份范围选择；月收入表和柱状图；畅销套餐 Top 5；热门目的地 Top 5；航班满座率；酒店月入住率；客户消费排行 | 每块调一个接口，见第 8 节 |

通用做法：加载中用 `v-loading`，没有数据用 `el-empty`；删除、取消、停用前都用 `ElMessageBox.confirm` 确认；金额一律用 `money()`，时间一律用 `formatTime()`。

## 10. 报表与查询

报告要求至少 10 条体现系统功能的查询，这里有 19 条，每条都对应一个页面，全部在测试数据上跑过。把它们放进 `database/report_queries.sql`，报告附录直接用。参数写成 `@变量`，在 Workbench 里可以直接运行；后端用 `text()` 执行时，把 `@x` 换成 `:x`。

| 编号 | 用途 | 用在哪里 | SQL 要点 |
| --- | --- | --- | --- |
| Q1 | 机票搜索 | 机票搜索结果 | 四表 JOIN；日期用范围条件，EXPLAIN 显示走 `idx_flights_search` |
| Q2 | 有空房的酒店 | 酒店搜索 | 递归 CTE 生成每一晚；GROUP BY + MAX |
| Q3 | 每种房型的剩余房间 | 酒店详情 | 同上，按房型统计 |
| Q4 | 套餐列表和评分 | 套餐列表 | 视图 v\_package\_stats |
| Q5 | 套餐的出发日期 | 套餐详情 | WHERE + ORDER BY |
| Q6 | 下单 | 结账 | 事务里的多条 INSERT，触发器检查库存 |
| Q7 | 付款 | 结账 | INSERT，触发器把订单改成 confirmed |
| Q8 | 取消订单 | 订单详情 | CALL 存储过程 |
| Q9 | 我的订单 | 我的订单 | 视图 + GROUP\_CONCAT + COUNT(DISTINCT) |
| Q10 | 后台改航班 | 航班管理 | UPDATE，触发器调整剩余座位 |
| Q11 | 停用套餐、删除目的地 | 套餐、目的地管理 | UPDATE；DELETE 被外键拒绝（1451） |
| Q12 | 按类型的月收入 | 报表、Dashboard | 视图 + CASE WHEN 行转列 |
| Q13 | 畅销套餐 Top 5 | 报表 | ORDER BY + LIMIT |
| Q14 | 热门目的地 Top 5 | 首页、报表 | UNION ALL 派生表 + COUNT(DISTINCT) |
| Q15 | 航班满座率 | 报表 | 视图 v\_flight\_load |
| Q16 | 酒店月入住率 | 报表 | 两个派生表；LEAST / GREATEST 算落在本月的晚数 |
| Q17 | Dashboard 统计卡片 | Dashboard | 四个标量子查询 |
| Q18 | 低库存提醒 | Dashboard | UNION ALL |
| Q19 | 客户消费排行 | 报表 | 窗口函数 RANK() |

### Q1 机票搜索

日期写成「大于等于当天、小于第二天」。如果写 `DATE(depart_time) = @day`，字段外面套了函数，索引就用不上了。

```sql
SET @origin = 1, @dest = 2, @day = '2026-11-05', @people = 2;
SELECT f.flight_id, a.name AS airline, f.flight_no,
       o.airport_code AS origin, d.airport_code AS destination,
       f.depart_time, f.arrive_time, f.price, f.available_seats
  FROM flights f
  JOIN airlines a     ON a.airline_id = f.airline_id
  JOIN destinations o ON o.destination_id = f.origin_id
  JOIN destinations d ON d.destination_id = f.dest_id
 WHERE f.origin_id = @origin
   AND f.dest_id = @dest
   AND f.depart_time >= @day
   AND f.depart_time <  @day + INTERVAL 1 DAY
   AND f.is_active = TRUE
   AND f.available_seats >= @people
 ORDER BY f.price;
```

### Q2 有空房的酒店

`nights` 把入住到退房前一天的每一晚列出来，`nightly` 算每种房型每晚已订几间，`peak` 取最忙的一晚。跟触发器一样是逐晚算的。

```sql
SET @destination = 2, @check_in = '2026-11-05', @check_out = '2026-11-10', @rooms = 1;
WITH RECURSIVE nights AS (
  SELECT CAST(@check_in AS DATE) AS night
  UNION ALL
  SELECT night + INTERVAL 1 DAY FROM nights WHERE night + INTERVAL 1 DAY < @check_out
),
nightly AS (
  SELECT hb.room_type_id, n.night, SUM(hb.num_rooms) AS rooms_booked
    FROM nights n
    JOIN hotel_bookings hb ON hb.check_in <= n.night AND hb.check_out > n.night
    JOIN bookings b        ON b.booking_id = hb.booking_id AND b.status <> 'cancelled'
   GROUP BY hb.room_type_id, n.night
),
peak AS (
  SELECT room_type_id, MAX(rooms_booked) AS max_booked
    FROM nightly
   GROUP BY room_type_id
)
SELECT h.hotel_id, h.name, h.star_rating,
       MIN(rt.price_per_night) AS price_from,
       SUM(rt.total_rooms - COALESCE(p.max_booked, 0)) AS rooms_left
  FROM hotels h
  JOIN room_types rt ON rt.hotel_id = h.hotel_id
  LEFT JOIN peak p   ON p.room_type_id = rt.room_type_id
 WHERE h.destination_id = @destination
   AND h.is_active = TRUE
   AND rt.total_rooms - COALESCE(p.max_booked, 0) >= @rooms
 GROUP BY h.hotel_id, h.name, h.star_rating
 ORDER BY price_from;
```

### Q3 每种房型的剩余房间

```sql
SET @hotel = 1, @check_in = '2026-11-05', @check_out = '2026-11-10';
WITH RECURSIVE nights AS (
  SELECT CAST(@check_in AS DATE) AS night
  UNION ALL
  SELECT night + INTERVAL 1 DAY FROM nights WHERE night + INTERVAL 1 DAY < @check_out
),
nightly AS (
  SELECT hb.room_type_id, n.night, SUM(hb.num_rooms) AS rooms_booked
    FROM nights n
    JOIN hotel_bookings hb ON hb.check_in <= n.night AND hb.check_out > n.night
    JOIN bookings b        ON b.booking_id = hb.booking_id AND b.status <> 'cancelled'
   GROUP BY hb.room_type_id, n.night
)
SELECT rt.room_type_id, rt.name, rt.capacity, rt.price_per_night,
       rt.total_rooms - COALESCE(MAX(nl.rooms_booked), 0) AS rooms_left
  FROM room_types rt
  LEFT JOIN nightly nl ON nl.room_type_id = rt.room_type_id
 WHERE rt.hotel_id = @hotel
 GROUP BY rt.room_type_id, rt.name, rt.capacity, rt.price_per_night, rt.total_rooms
 ORDER BY rt.price_per_night;
```

### Q4–Q8、Q10–Q11、Q13、Q15：简单查询和增删改

Q6 是 ORM 在一个事务里发出的语句，放进报告用来说明「要么全部成功，要么全部撤销」。

```sql
-- Q4 package list with ratings
SELECT package_id, title, city, duration_days, base_price, avg_rating, review_count
  FROM v_package_stats
 WHERE is_active = TRUE AND base_price BETWEEN @min_price AND @max_price
   AND duration_days BETWEEN @min_days AND @max_days
 ORDER BY avg_rating DESC, people_sold DESC;

-- Q5 upcoming departures of a package
SELECT schedule_id, start_date, end_date, available_slots
  FROM package_schedules
 WHERE package_id = @package AND start_date > CURDATE()
 ORDER BY start_date;

-- Q6 create a booking: what the ORM sends in one transaction
START TRANSACTION;
INSERT INTO bookings (booking_code, user_id, total_amount) VALUES ('BK20261017A3F9C2', 2, 25500000);
SET @bk = LAST_INSERT_ID();
INSERT INTO travelers (full_name, passport_no, date_of_birth) VALUES ('Rina Putri', 'C3456789', '1998-11-03');
INSERT INTO booking_travelers (booking_id, traveler_id) VALUES (@bk, 1), (@bk, LAST_INSERT_ID());
INSERT INTO flight_bookings (booking_id, flight_id, num_passengers, subtotal) VALUES (@bk, 5, 2, 13000000);
INSERT INTO hotel_bookings (booking_id, room_type_id, check_in, check_out, num_rooms, subtotal)
VALUES (@bk, 2, '2026-11-05', '2026-11-10', 1, 12500000);
COMMIT;

-- Q7 pay: the trigger confirms the booking
INSERT INTO payments (booking_id, amount, method, status) VALUES (@bk, 25500000, 'ewallet', 'success');

-- Q8 cancel: the procedure checks, the trigger returns the seats
CALL sp_cancel_booking(@bk, 2, FALSE);

-- Q10 admin edits a flight: the trigger moves available_seats with total_seats
UPDATE flights SET price = 6800000, total_seats = 200 WHERE flight_id = 5;

-- Q11 deactivate a package; delete a destination (error 1451 while flights or hotels use it)
UPDATE tour_packages SET is_active = FALSE WHERE package_id = 3;
DELETE FROM destinations WHERE destination_id = 5;

-- Q13 best-selling packages
SELECT title, city, people_sold, revenue, avg_rating
  FROM v_package_stats
 ORDER BY people_sold DESC, revenue DESC
 LIMIT 5;

-- Q15 flight load factor
SELECT flight_no, origin, destination, depart_time, total_seats, seats_sold, load_factor_pct
  FROM v_flight_load
 WHERE depart_time BETWEEN @date_from AND @date_to
 ORDER BY load_factor_pct DESC;
```

### Q9 我的订单

```sql
SET @user = 3;
SELECT b.booking_id, b.booking_code, b.created_at, b.status, b.total_amount,
       GROUP_CONCAT(DISTINCT i.item_type ORDER BY i.item_type) AS item_types,
       MIN(i.start_date) AS trip_start, MAX(i.end_date) AS trip_end,
       COUNT(DISTINCT bt.traveler_id) AS travelers
  FROM bookings b
  JOIN v_booking_items i    ON i.booking_id = b.booking_id
  JOIN booking_travelers bt ON bt.booking_id = b.booking_id
 WHERE b.user_id = @user
 GROUP BY b.booking_id
 ORDER BY b.created_at DESC;
```

### Q12 按类型的月收入

```sql
SELECT month,
       SUM(CASE WHEN item_type = 'flight'  THEN revenue ELSE 0 END) AS flights,
       SUM(CASE WHEN item_type = 'hotel'   THEN revenue ELSE 0 END) AS hotels,
       SUM(CASE WHEN item_type = 'package' THEN revenue ELSE 0 END) AS packages,
       SUM(revenue) AS total
  FROM v_monthly_revenue
 WHERE month BETWEEN '2026-01' AND '2026-12'
 GROUP BY month
 ORDER BY month;
```

### Q14 热门目的地

一个订单只要有航班飞往、酒店位于或套餐去往某个城市，就算这个城市一次。返程航班会把雅加达也算进去。

```sql
SELECT d.city, d.country, COUNT(DISTINCT x.booking_id) AS bookings
  FROM (
        SELECT fb.booking_id, f.dest_id AS destination_id
          FROM flight_bookings fb JOIN flights f ON f.flight_id = fb.flight_id
        UNION ALL
        SELECT hb.booking_id, h.destination_id
          FROM hotel_bookings hb
          JOIN room_types rt ON rt.room_type_id = hb.room_type_id
          JOIN hotels h      ON h.hotel_id = rt.hotel_id
        UNION ALL
        SELECT pb.booking_id, p.destination_id
          FROM package_bookings pb
          JOIN package_schedules s ON s.schedule_id = pb.schedule_id
          JOIN tour_packages p     ON p.package_id = s.package_id
       ) x
  JOIN bookings b     ON b.booking_id = x.booking_id AND b.status IN ('confirmed', 'completed')
  JOIN destinations d ON d.destination_id = x.destination_id
 GROUP BY d.destination_id, d.city, d.country
 ORDER BY bookings DESC
 LIMIT 5;
```

### Q16 酒店月入住率

入住率 = 本月卖出的间夜数 ÷ 本月可卖的间夜数。跨月的住宿只算落在本月的那几晚。

```sql
SET @month_start = '2026-07-01';
SET @month_end = @month_start + INTERVAL 1 MONTH;
SELECT h.name,
       cap.room_nights AS room_nights_available,
       COALESCE(sold.room_nights, 0) AS room_nights_sold,
       ROUND(COALESCE(sold.room_nights, 0) * 100 / cap.room_nights, 1) AS occupancy_pct
  FROM hotels h
  JOIN (SELECT hotel_id, SUM(total_rooms) * DATEDIFF(@month_end, @month_start) AS room_nights
          FROM room_types GROUP BY hotel_id) cap ON cap.hotel_id = h.hotel_id
  LEFT JOIN (SELECT rt.hotel_id,
                    SUM(hb.num_rooms * DATEDIFF(LEAST(hb.check_out, @month_end),
                                                GREATEST(hb.check_in, @month_start))) AS room_nights
               FROM hotel_bookings hb
               JOIN room_types rt ON rt.room_type_id = hb.room_type_id
               JOIN bookings b    ON b.booking_id = hb.booking_id AND b.status IN ('confirmed', 'completed')
              WHERE hb.check_in < @month_end AND hb.check_out > @month_start
              GROUP BY rt.hotel_id) sold ON sold.hotel_id = h.hotel_id
 ORDER BY occupancy_pct DESC;
```

### Q17–Q19 Dashboard 和排行

```sql
-- Q17 dashboard numbers
SELECT (SELECT COUNT(*) FROM bookings WHERE created_at >= CURDATE()) AS bookings_today,
       (SELECT COALESCE(SUM(total_amount), 0) FROM bookings
         WHERE status IN ('confirmed', 'completed')
           AND created_at >= DATE_FORMAT(CURDATE(), '%Y-%m-01')) AS revenue_this_month,
       (SELECT COUNT(*) FROM users WHERE role = 'customer') AS customers,
       (SELECT COUNT(*) FROM bookings WHERE status = 'pending') AS pending_bookings;

-- Q18 low stock
SELECT 'flight' AS kind, CONCAT(f.flight_no, ' ', DATE_FORMAT(f.depart_time, '%Y-%m-%d')) AS item,
       f.available_seats AS left_count
  FROM flights f
 WHERE f.depart_time > NOW() AND f.is_active = TRUE AND f.available_seats < 5
UNION ALL
SELECT 'package', CONCAT(p.title, ' ', s.start_date), s.available_slots
  FROM package_schedules s
  JOIN tour_packages p ON p.package_id = s.package_id
 WHERE s.start_date > CURDATE() AND p.is_active = TRUE AND s.available_slots < 3
 ORDER BY left_count;

-- Q19 customer ranking (window function)
SELECT u.full_name, COUNT(*) AS bookings, SUM(b.total_amount) AS spent,
       RANK() OVER (ORDER BY SUM(b.total_amount) DESC) AS spend_rank
  FROM users u
  JOIN bookings b ON b.user_id = u.user_id
 WHERE b.status IN ('confirmed', 'completed')
 GROUP BY u.user_id, u.full_name;
```

## 11. 测试与演示

下面的数据库用例和接口用例写这份文档时都已跑通。代码写好后每周五重跑一遍。演示按本节的脚本走，大约 12 分钟。

### 数据库测试（放在 database/tests/）

| 编号 | 操作 | 预期结果 |
| --- | --- | --- |
| T1 | 新增航班和出发日期 | 剩余座位和名额等于总数 |
| T2 | 2 座航班先订 2 座，再订 1 座 | 第二次报 1644：Not enough seats left on this flight |
| T3 | 订已经起飞的航班 | 1644：This flight is not available for booking |
| T4 | 取消订单 | 座位和名额回到原数 |
| T5 | cancelled 改回 confirmed；pending 直接改成 completed | 1644，消息写明从哪个状态到哪个状态 |
| T6 | 付款失败，金额不对，付款成功，再付一次 | 失败后仍是 pending；金额不对 1644；成功后 confirmed；再付 1644 |
| T7 | 只有 1 间的房型：A 住 1–3 号，B 住 5–7 号，C 住 3–5 号，D 住 2–4 号 | C 成功；D 失败，消息说出哪一晚满了；取消 A 后 D 成功 |
| T8 | 行程没完成就评价；完成后评价；再评一次；评 6 星 | 1644；成功；1062；3819 |
| T9 | 把总座位改大；把总名额改得比已售还少 | 剩余座位同步增加；3819 |
| T10 | 删除有订单的航班 | 1451 |
| T11 | 到达早于出发；出发地等于目的地；同一订单订同一航班两次 | 3819；3819；1062 |
| T12 | 用别人的身份调 sp\_cancel\_booking；本人取消；取消两次 | 1644；成功并归还座位；1644 |
| T13 | 把一个 pending 订单的 created\_at 改早 31 分钟后执行事件的 UPDATE；对行程已结束的 confirmed 订单执行完成事件 | 自动取消并归还座位；变成 completed |
| T14 | 两个窗口同时抢最后 1 个座位、最后 1 间房 | 一个成功，一个 1644。酒店要在 READ COMMITTED 下测 |

T14 在 Workbench 里这样做：开两个查询标签页，都先执行 `SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED; START TRANSACTION;`。第一个标签页插入订单和明细但不提交，第二个标签页做同样的插入会卡住。第一个 `COMMIT` 后，第二个立刻报错。这一步也适合在演示时做。

### 接口测试

| 接口 | 操作 | 预期结果 |
| --- | --- | --- |
| 注册 | 同一邮箱注册两次 | 第二次 409 |
| 登录 | 密码错误 | 401 |
| 需要登录的接口 | 不带 token | 401 |
| 后台接口 | 用客户的 token | 403 |
| 下单 | 机票 + 酒店，2 位旅客 | 201，总额 = 6,500,000 × 2 + 2,500,000 × 5 晚 = 25,500,000 |
| 下单 | 5 位旅客订只剩 4 座的航班 | 409，数据库里不留任何新数据，旅客表也不多行 |
| 下单 | 同一护照号、不同姓名 | 409 |
| 下单 | 没有任何项目；房间住不下全部旅客 | 400 |
| 付款 | 失败，成功，再付 | pending，confirmed，409 |
| 取消 | 别人取消；本人取消 | 409；204，座位归还 |
| 登录 | 同时发 10 个登录请求 | 全部 200，用时远少于 10 × 0.3 秒；其间别的请求照常返回 |

接口测试放在 `backend/tests/`，在 backend 目录下运行 `python -m tests.test_api`（先重跑 `init_all.sql`，测试会注册固定的邮箱）。测试用 httpx 的 `AsyncClient` 直接调用 app，不用先启动服务器。整个测试放在一个 `asyncio.run()` 里：连接池里的连接属于创建它的事件循环，换一个循环再用会报 `attached to a different loop`。

```python
# backend/tests/test_api.py (excerpt)
import asyncio

import httpx
from sqlalchemy import text

from app.core.database import engine
from app.main import app

results = []


def check(label, r, expect):
    ok = r.status_code == expect
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {label}: {r.status_code} {r.text[:150]}")
    return r

...

async def main():
    # ASGITransport calls the app in this process: no server needed, and every request
    # runs on this one event loop, which is also the loop the connection pool belongs to
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        new_user = {"email": "dewi@example.com", "password": "Customer@123", "full_name": "Dewi"}
        check("register new customer", await c.post("/api/auth/register", json=new_user), 201)
        check("duplicate email -> 409", await c.post("/api/auth/register", json=new_user), 409)
        ...
    await engine.dispose()
    print(f"\n{sum(results)}/{len(results)} passed")


asyncio.run(main())
```

`tests/test_race.py` 用两个协程同时订同一房型的最后 2 间，复现第 6 节的超卖：REPEATABLE READ 下卖出 4 间，READ COMMITTED 下第二单收到 1644 被拒绝。

### 演示脚本（12 月 15 日）

1. Shakira：客户注册并登录，在首页搜索 CGK → NRT 的机票，加入行程；再加一个酒店房型和一个套餐。
2. Shakira：结账时填 2 位旅客，先用「模拟失败」付一次，再付成功，展示订单号和「我的订单」里的 confirmed。
3. Shakira：取消一个订单，切到后台航班页，给大家看已售座位减少了。
4. Ahmed：管理员登录，讲 Dashboard 和报表页：月收入、畅销套餐、航班满座率。
5. Ahmed：新增一个航班并改总座位；删除一个有订单的航班，展示 409 提示；把一个订单标记为 completed。
6. Shakira：用刚才的客户给这个套餐写评价。
7. Yilin：在 Workbench 里演示超卖保护（5 人订 4 座航班被拒）和 T14 的两窗口抢座位；讲 ERD、规范化、触发器和存储过程。
8. 全组：回答提问。可能被问到：为什么把规则放在触发器里、为什么用 READ COMMITTED、酒店为什么逐晚检查、为什么订单和旅客是多对多。

演示前一天要做的事：

- [ ] 重跑 `init_all.sql`，确认未来的航班和套餐都在 12 月 16 日以后
- [ ] 准备一个只剩 4 座的航班和一个只有 1 间的房型
- [ ] Workbench 提前打开两个查询标签页，贴好 T14 的语句
- [ ] 后端 `echo` 设为 False，终端不刷屏
- [ ] 录一段完整操作视频，电脑或网络出问题时播放

## 12. 开发进度

按提案第 3 节的周次排：第 7–11 周每人每周做一块，第 12 周起全组联调、写报告、彩排。

&#91;embedded content: 开发进度 · 第 7–14 周，每人每周一行\]

- 和提案比只调整了一处：触发器和存储过程从第 10 周提前到第 7 周，跟建表一起做（第 6 节的代码已经测好），因为第 9 周的下单要靠它们防超卖。
- 前端页面和它用到的接口排在同一周。接口还没写好时，先按第 8 节的请求和返回示例写页面，接口好了再接上。
- 前端按前台、后台分给 Shakira 和 Ahmed。第 14 周是提案里没有的，留给彩排和录备份视频，以防演示当天出问题。
