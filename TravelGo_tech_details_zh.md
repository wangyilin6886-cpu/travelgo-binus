# TravelGo 技术细节说明

> 本文讲**为什么这样设计**、**并发和异常情况下怎么保证数据正确**。
> 表结构、接口清单、页面规格见同目录的 `TravelGo_dev_doc_zh.md`；本文引用的代码都可以在仓库里按文件名找到。

---

## 目录

1. [整体架构与分工原则](#1-整体架构与分工原则)
2. [数据库层](#2-数据库层)
3. [并发控制（重点）](#3-并发控制重点)
4. [后端层](#4-后端层)
5. [前端层](#5-前端层)
6. [安全措施汇总](#6-安全措施汇总)
7. [测试方法](#7-测试方法)
8. [已知限制](#8-已知限制)

---

## 1. 整体架构与分工原则

```
浏览器 (Vue 3 + Element Plus + Pinia)
   │  http://localhost:5173，Vite 把 /api、/static 转发到 8000
   ▼
FastAPI (async) + SQLAlchemy 2.0 + aiomysql      ← 连接池，一个请求一个会话 / 一个事务
   │  账号 travelgo_app，隔离级别 READ COMMITTED
   ▼
MySQL 8  (16 张表 · 12 触发器 · 1 存储过程 · 4 视图 · 2 事件)
```

**核心原则：业务规则只写一份，放在离数据最近的地方。**

| 规则类型 | 放在哪 | 例子 |
|---|---|---|
| 库存、订单状态流转、付款、评价资格 | MySQL 触发器 / 存储过程 | 座位够不够、`cancelled` 不能改回 `confirmed` |
| 单行数据合法性 | MySQL CHECK / UNIQUE / FK | 价格 > 0、退房晚于入住、同一邮箱只注册一次 |
| 数据库表达不了的规则、权限、数据拼装 | FastAPI 后端 | 至少订一项、护照号不重复、价格从库里读、谁能看哪个订单 |
| 交互体验（可被绕过） | Vue 前端 | 路由守卫、按钮禁用、表单校验、购物车人数一致 |

好处：
- 不管请求从哪里来（前端、`/docs`、Workbench 手动插入、定时事件），规则都会执行，**绕不过去**。
- 后端不重复写检查，只负责把 MySQL 的报错翻译成 HTTP 错误（见 4.3）。
- 前端的检查只是为了让用户少走弯路，不承担正确性。

---

## 2. 数据库层

### 2.1 约束分层

`database/01_schema.sql` 中约束命名有统一前缀，报错时一眼能看出是哪类：

| 前缀 | 类型 | 违反时 MySQL 错误码 |
|---|---|---|
| `uq_` | UNIQUE | 1062 |
| `chk_` | CHECK | 3819 |
| `fk_` | FOREIGN KEY | 1451/1452（root）、1216/1217（普通账号） |

几个值得说的约束：

- **`chk_flights_seats`**：`available_seats BETWEEN 0 AND total_seats`。剩余座位永远不会变成负数，这是防超卖的**最后一道防线**——即使触发器有 bug，CHECK 也会拒绝。
- **`chk_schedules_slots`**：套餐名额同理。
- **`uq_reviews_user_package`**：每人每个套餐只能评价一次，并发提交两次评价时第二次由它拒绝。
- **`uq_travelers_passport`**：一个护照号只对应一位旅客，多个订单共用。
- **外键的 `ON DELETE` 策略**：
  - 订单明细 → 订单：`CASCADE`（删订单连明细一起删）。
  - 订单明细 → 航班/房型/出发日期：`RESTRICT`（被订过的商品不能删，只能停用 `is_active = FALSE`，历史订单才查得到）。
  - 房型 → 酒店、出发日期 → 套餐：`CASCADE`。

### 2.2 索引

只建了和查询路径对应的索引，不盲目加：

| 索引 | 服务的查询 |
|---|---|
| `idx_flights_search (origin_id, dest_id, depart_time)` | 机票搜索：等值 + 等值 + 范围，正好是最左前缀 |
| `idx_hb_room_dates (room_type_id, check_in, check_out)` | 酒店触发器逐晚数房间、酒店搜索算空房 |
| `idx_schedules_package (package_id, start_date)` | 套餐详情列出各期 |
| `idx_bookings_user (user_id, created_at)` | 我的订单（按时间倒序） |
| `idx_bookings_status (status, created_at)` | 超时取消事件、后台按状态筛选 |
| `idx_payments_booking (booking_id, status)` | 订单详情的付款记录 |

### 2.3 库存的两种模型

| 商品 | 库存怎么存 | 原因 |
|---|---|---|
| 航班座位、套餐名额 | **冗余计数列** `available_seats` / `available_slots`，下单扣、取消还 | 一个航班只有一个"日期"，一个数字就能表示 |
| 酒店房间 | **不存**，每次按晚实时统计 `hotel_bookings` | 房间按"晚"卖，每晚剩余不同，存计数要按 房型×日期 建一张大表 |

酒店必须**逐晚**检查：房型只有 1 间，A 住 1–3 号，B 住 5–7 号，C 想住 3–5 号。如果把和 C 重叠的订单直接加总会得到 2 间而拒绝 C，但 3、4 号这两晚其实都空着。所以触发器从入住晚循环到退房前一晚，每晚单独统计。

### 2.4 触发器、存储过程、事件的协作

订单状态机（`trg_bookings_before_update` 强制执行）：

```
            付款成功                行程结束(事件)
 pending ───────────► confirmed ───────────► completed
    │                     │
    │ 客户取消/超时(事件)   │ 客户/管理员取消
    ▼                     ▼
 cancelled ◄──────────────┘
```

**所有改变订单状态的入口最后都只是 `UPDATE bookings SET status = ...`**：

| 入口 | 执行者 |
|---|---|
| 付款成功 | `trg_payments_after_insert` |
| 客户/管理员取消 | `sp_cancel_booking` |
| 管理员改状态 | 后台接口直接 UPDATE |
| 30 分钟未付款 | 事件 `ev_cancel_unpaid_bookings` |
| 行程结束 | 事件 `ev_complete_finished_bookings` |

因此"状态变化是否合法"只写在 `trg_bookings_before_update` 一处，"取消后归还座位名额"只写在 `trg_bookings_after_update` 一处，五种入口自动共享。

**归还时先 SUM 再 JOIN**：MySQL 多表 UPDATE 中同一目标行只更新一次。如果直接 JOIN 明细表，同一航班有多行明细时只会加回其中一行。所以先在子查询里 `GROUP BY flight_id` 汇总，再 JOIN 回航班表。

**存储过程里不写 `START TRANSACTION / COMMIT`**：事务边界由后端会话控制，过程只是事务里的一步，这样和 ORM 的提交/回滚不冲突。

### 2.5 视图

| 视图 | 用途 |
|---|---|
| `v_booking_items` | 把机票/酒店/套餐三种明细统一成 `(booking_id, item_type, start_date, end_date)`，供"我的订单"、取消判断、完成事件使用 |
| `v_monthly_revenue` | 按月、按类型统计收入（报表） |
| `v_package_stats` | 套餐销量和平均评分 |
| `v_flight_load` | 航班上座率 |

`v_booking_items` 是复用最多的：存储过程用它取"最早开始日期"判断能否取消，完成事件用它取"最晚结束日期"判断行程是否结束。

### 2.6 规避 ERROR 1442

MySQL 不允许触发器修改"正在被当前语句读取"的表。例如 `INSERT INTO payments ... SELECT ... FROM bookings` 会触发 `trg_payments_after_insert` 去 UPDATE bookings，报 1442。种子数据恢复时的做法：先把要插入的数据 SELECT 进临时表，再从临时表 INSERT。

---

## 3. 并发控制（重点）

### 3.1 用到的三个机制

| 机制 | 作用 | 在哪用 |
|---|---|---|
| **行锁** `SELECT ... FOR UPDATE` | 读的同时锁住那一行，直到事务提交；其他事务想锁同一行必须排队 | 订机票、订套餐、订酒店（锁房型）、付款、取消、后台改房型 |
| **事务原子性** | 一个订单最多插 7 张表，要么全成功、要么全回滚 | 下单 |
| **隔离级别 READ COMMITTED** | 每条普通 SELECT 都能看到别的事务**已提交**的最新数据 | 后端连接（`core/database.py`） |

### 3.2 场景一：两人同时抢最后的座位（机票 / 套餐）

`trg_flight_bookings_before_insert`：

```sql
SELECT available_seats, is_active, depart_time INTO ...
  FROM flights WHERE flight_id = NEW.flight_id
   FOR UPDATE;                      -- ① 锁住航班行
IF v_available < NEW.num_passengers THEN
  SIGNAL SQLSTATE '45000' ...;      -- ② 不够就报错
END IF;
UPDATE flights SET available_seats = available_seats - NEW.num_passengers ...;  -- ③ 扣座位
```

时间线（航班剩 2 座，A、B 各订 2 人）：

```
A: INSERT flight_bookings → 触发器 FOR UPDATE 拿到锁 → 读到 2 → 扣成 0
B: INSERT flight_bookings → 触发器 FOR UPDATE ……等待 A 的锁……
A: COMMIT（释放锁）
B: 拿到锁，FOR UPDATE 是"当前读"，读到最新值 0 → SIGNAL → 回滚 → HTTP 409
```

**结果：一个 201，一个 409 "Not enough seats left on this flight"。** `FOR UPDATE` 总是读最新提交的版本，所以在任何隔离级别下都正确。

套餐用 `FOR UPDATE OF s`，只锁出发日期那一行、不锁套餐表，别人订同一套餐的其他期不用排队。

### 3.3 场景二：两人同时抢最后一间房（酒店）——为什么必须 READ COMMITTED

酒店没有计数列，触发器的做法是：

1. `SELECT ... FROM room_types ... FOR UPDATE OF rt`：锁房型行，当成"排队用的锁"。
2. 普通 `SELECT SUM(num_rooms) FROM hotel_bookings ...`：逐晚统计已订间数。

第 2 步是**普通读（快照读）**，能看到什么取决于隔离级别：

- **REPEATABLE READ（MySQL 默认）**：快照在事务里**第一次普通 SELECT** 时就定下来了。而后端在 INSERT 之前就读过房型价格（`db.get(RoomType, ...)`），快照已经建立。B 在第 1 步排队等到 A 提交后，第 2 步看到的仍是旧快照，**看不到 A 刚提交的订单** → 最后一间房被卖两次。
- **READ COMMITTED**：每条 SELECT 都重新取快照。B 拿到锁时 A 已经提交，第 2 步能看到 A 的订单 → 拒绝。

实测（开发文档第 6 节）：一种只有 2 间的房型，两人同时各订 2 间——REPEATABLE READ 下两单都成功（卖出 4 间），READ COMMITTED 下第二单被拒。

所以 `core/database.py` 里写死：

```python
engine = create_async_engine(settings.database_url, isolation_level="READ COMMITTED", ...)
```

> **为什么不直接锁 `hotel_bookings` 里的行？** 要锁的是"还不存在的行"（别人即将插入的订单），只能靠间隙锁，行为复杂且容易死锁。锁一行确定存在的 `room_types` 作为互斥锁，简单可控。

### 3.4 场景三：避免死锁——按编号顺序加锁

一个订单可以包含多个航班。如果：

```
订单 A：先锁航班 5，再锁航班 8
订单 B：先锁航班 8，再锁航班 5
```

两边会互相等待对方放锁（死锁）。`services/booking_service.py` 在组装明细时一律排序：

```python
for item in sorted(data.flights, key=lambda i: i.flight_id): ...
for item in sorted(data.hotels, key=lambda i: (i.room_type_id, i.check_in)): ...
for item in sorted(data.packages, key=lambda i: i.schedule_id): ...
```

所有事务都按"小编号先锁"的同一顺序拿锁，就不会形成环。万一仍发生死锁（1213）或等锁超时（1205），`core/errors.py` 统一返回 409 "Please try again"。

### 3.5 场景四：同一订单的付款与取消 / 重复付款

`trg_payments_before_insert` 和 `sp_cancel_booking` 第一步都是 `SELECT ... FROM bookings WHERE booking_id = ? FOR UPDATE`，两者对同一订单**串行执行**：

| 并发组合 | 结果 |
|---|---|
| 付款 + 付款（双击 Pay） | 第二次等第一次提交后读到 `confirmed` → "This booking is not waiting for payment"（409） |
| 付款先 + 取消后 | 取消读到 `confirmed`，正常取消并归还库存 |
| 取消先 + 付款后 | 付款读到 `cancelled` → 409，不会出现"已取消但已付款" |
| 付款 + 超时事件 | 事件的 `UPDATE ... WHERE status = 'pending'` 会等付款提交，再按最新状态判断条件，已经是 `confirmed` 就跳过 |

### 3.6 场景五：后台改库存 vs 客户下单

- **改航班总座位**：不需要后端加锁。`trg_flights_before_update` 用 `OLD.available_seats + (NEW.total_seats - OLD.total_seats)` 计算，UPDATE 本身会锁行并基于最新值计算；改得比已售还少时 `chk_flights_seats` 拒绝。
- **改房型总间数**：检查"已订最多的那一晚有几间"写在 Python 里（`admin_catalog_service.update_room_type`），检查和修改之间有空档。所以先 `get_or_404(..., for_update=True)` 锁住房型行，和下单触发器抢的是**同一把锁**：
  - 别人先下单 → 我们等他提交，数到的已订数包括他那一单；
  - 我们先锁住 → 他的触发器等我们提交，读到新的总间数。

### 3.7 场景六：新旅客并发

两个订单同时用同一个**新**护照号：两边都查不到这个旅客、都要插入，第二个撞上 `uq_travelers_passport` → 1062 → 409，整单回滚，客户重试即可（重试时会复用已有旅客）。

### 3.8 事务边界总结

```
请求进入 → get_db() 开会话（隐式开始事务）
         → service 里 db.add(...) 攒着（autoflush=False，不发 SQL）
         → await db.flush()   ← 所有 INSERT 发出，触发器在这里执行、加锁、可能 SIGNAL
         → await db.commit()  ← 生效，释放所有行锁
         ✗ 任何异常 → await db.rollback()，插入的行和触发器扣的库存全部撤销
请求结束 → 会话关闭，连接还回池；没提交的自动回滚
```

锁从触发器执行时持有到 commit，所以下单事务里**不做任何耗时操作**（没有外部调用、没有 sleep），把持锁时间压到最短。

---

## 4. 后端层

### 4.1 异步与阻塞

FastAPI + aiomysql 全异步：等 MySQL 返回时事件循环去处理别的请求。但**耗 CPU 或阻塞的操作会卡住整个事件循环**，所以：

| 操作 | 处理方式 | 位置 |
|---|---|---|
| bcrypt 哈希/校验（每次约 0.3 s CPU） | `run_in_threadpool` | `core/security.py` |
| 写上传的图片文件 | `run_in_threadpool` | `services/upload_service.py` |

实测：10 个登录同时到达，放线程池共 1.4 s；直接调用 2.9 s，而且期间其他请求全部卡住。

### 4.2 会话配置的取舍（`core/database.py`）

| 配置 | 值 | 原因 |
|---|---|---|
| `isolation_level` | `READ COMMITTED` | 见 3.3 |
| `pool_pre_ping` | `True` | 连接闲置太久被 MySQL 断开后，借出前先 ping，避免 "server has gone away" |
| `autoflush` | `False` | SQL 只在显式 `flush()/commit()` 时发出，触发器报错的位置可预测，方便统一回滚 |
| `expire_on_commit` | `False` | 提交后还能读对象属性；异步会话里隐式重新查询会报 `MissingGreenlet` |

**副作用**：触发器改过的列（付款后的订单状态、扣过的座位）内存里还是旧值，所以 `pay_booking` 之后要 `await db.refresh(booking)`。

**不用懒加载**：异步会话不能隐式查询，订单详情用 5 条显式 JOIN 的 `select()` 分别取机票、酒店、套餐、旅客、付款，再拼成字典。

### 4.3 统一错误翻译（`core/errors.py`）

一个全局 `@app.exception_handler(DBAPIError)`，按 MySQL 错误码映射：

| MySQL | HTTP | detail |
|---|---|---|
| 1644（触发器 SIGNAL） | 409 | 触发器写的英文原文，如 "Not enough seats left on this flight" |
| 3819（CHECK） | 400 | 按约束名查 `CHECK_MESSAGES`，换成可读提示 |
| 1062（UNIQUE） | 409 | "This value already exists" |
| 1451 / 1217（被引用不能删） | 409 | 提示改为停用 |
| 1452 / 1216（引用不存在） | 400 | "A referenced record does not exist" |
| 1213 / 1205（死锁 / 锁超时） | 409 | "Please try again" |
| 其他 | 500 | "Database error" |

> 同一种外键错误有两个编号：MySQL 只对有权查看外键细节的账号（如 root）报 1451/1452，对 `travelgo_app` 这种普通账号报 1216/1217，两套都要映射，否则后端会返回 500。

路由和 service 里因此几乎不用写 `try/except`，前端 `http.js` 直接把 `detail` 弹给用户。

### 4.4 后端自己负责的规则（`services/booking_service.py`）

- 订单至少包含一项。
- 同一订单里护照号不重复、同一航班 / 同一期不重复（数据库也有 UNIQUE，这里给更明确的提示）。
- **价格一律从数据库读**，前端传什么价格都不用——前端请求体里根本没有价格字段。
- 房间住得下：`capacity × num_rooms ≥ 人数`。
- 同一护照号已存在时，姓名和生日必须一致，否则 409（防止冒用）。
- 订单号 `BK + 日期 + secrets.token_hex(3)`，不可预测，不能按顺序猜别人的订单。

### 4.5 权限（`core/deps.py`）

```
HTTPBearer 取令牌 → decode_token 验签名和过期 → 回数据库查用户（存在且 is_active）→ CurrentUser
                                                            └→ role == 'admin' → AdminUser
```

- 即使令牌有效，也**每次回库确认**：账号被停用后旧令牌立即失效，角色以数据库为准、不信令牌里的 `role`。
- 后台整组路由挂在 `APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])` 上，新加的后台接口不会漏掉权限检查。
- 访问别人的订单返回 **404 而不是 403**，不暴露"这个编号的订单存在"。

### 4.6 输入校验

- Pydantic 做格式校验（长度、范围、正则），不合格时 FastAPI 自动返回 422。
- `StringConstraints` 的执行顺序是 strip → pattern → to_upper，所以机场代码等字段的正则要同时接受小写（`[A-Za-z]`），校验通过后再转大写。
- 跨字段规则（如退房晚于入住、到达晚于起飞）交给数据库 CHECK，避免两处规则不一致。

### 4.7 原生 SQL 的写法

报表和列表这类带视图、`GROUP_CONCAT` 的查询用 `text()` 写原生 SQL，和 `report_queries.sql` 保持同一份：

- 全部用 `:name` 参数绑定，没有字符串拼接 → 无 SQL 注入。
- 可选筛选用 `(:status IS NULL OR b.status = :status)`，一条 SQL 覆盖"筛选/不筛选"。
- LIKE 搜索先 `escape_like()` 转义 `%`、`_`、`\`，用户输入的 `%` 只代表它自己。
- 排序带唯一列兜底（如 `ORDER BY created_at DESC, booking_id DESC`），分页结果稳定。

---

## 5. 前端层

### 5.1 请求封装（`api/http.js`）

一个 Axios 实例，两个拦截器：

- **请求拦截**：自动加 `Authorization: Bearer <token>`。
- **响应拦截**：
  - 成功直接返回 `response.data`。
  - 失败统一 `ElMessage.error(detail)`；422 给概括提示；没响应提示 "Cannot reach the server"。
  - **401** → 清登录状态 → 跳 `/login?redirect=<当前页>`。登录接口本身的 401（密码错误）例外，避免 redirect 越套越长。
  - 传 `{ silent: true }` 的请求不弹提示，由页面自己处理。

开发时 Vite 代理 `/api`、`/static` 到 8000，浏览器看来是同源，**不需要配置 CORS**。

### 5.2 状态管理（Pinia）

| Store | 内容 | 持久化 |
|---|---|---|
| `auth` | token、用户信息、`isAdmin` | localStorage，刷新不掉登录 |
| `cart`（页面上叫 My trip） | 选中的机票、房型、套餐期次，统一人数 `people` | localStorage |

购物车的设计要点：
- **统一人数**：一个订单的旅客走完全部行程，人数不同的项目不能混在一起；加入时人数不一致会弹窗询问是否清空重来（`utils/trip.js`）。
- **价格只用来预览**：`toRequest()` 只发编号、日期、间数，不发价格。
- **去重**：同一航班、同一期、同一房型+同日期不能重复加入，和后端规则一致。

### 5.3 路由守卫（`router/index.js`）

- `meta.requiresAuth` 未登录 → 去登录页并带上 `redirect`。
- `meta.role === 'admin'` 非管理员 → 回首页。
- `meta.guestOnly` 已登录 → 送去首页或后台。

> 守卫只改善体验，用户可以改 localStorage 绕过；真正的权限检查在后端 `deps.py`。

页面组件全部懒加载（`() => import(...)`），访问到才下载，首屏更快。

### 5.4 结账流程的并发与幂等（`views/customer/Checkout.vue`）

```
点 Pay（按钮 :loading="paying"，请求期间不能再点）
  ├─ 还没有 booking → createBooking()  ← 一次事务，触发器检查库存
  │      成功 → 记下 booking，清空购物车
  │      409（座位刚被抢走）→ 弹出原因，留在本页，购物车不清
  └─ payBooking(booking_id)
         success → 订单 confirmed → 跳订单详情
         failed  → 订单仍 pending → 留在本页，可换方式重付（不会重复下单）
```

三层防护防止重复下单 / 重复付款：
1. 前端：`paying` 期间按钮不可点。
2. 前端：已有 `booking` 时重试只付款、不再下单。
3. 数据库：同一订单的两次付款被行锁串行化，第二次被触发器拒绝（3.5）。

### 5.5 "前端显示"与"后端判定"一致

例如订单详情的"取消"按钮：后端返回 `can_cancel`（规则与 `sp_cancel_booking` 相同），前端据此决定显不显示；真正点击时存储过程再检查一次。前端不自己推算业务规则，避免两边不一致。

---

## 6. 安全措施汇总

| 风险 | 措施 | 位置 |
|---|---|---|
| 密码泄露 | bcrypt 加盐慢哈希；密码长度 8–64（bcrypt 只看前 72 字节） | `core/security.py` |
| 令牌伪造 | HS256 签名、`exp` 过期、`algorithms` 白名单；密钥放 `.env` | `core/security.py`、`core/config.py` |
| 停用账号继续使用 | 每次请求回库检查 `is_active` | `core/deps.py` |
| 越权访问订单 | 只返回自己的订单，别人的返回 404 | `booking_service.get_own_booking` |
| 篡改价格 | 请求不含价格，后端从库里算 | `booking_service.create_booking` |
| SQL 注入 | ORM / `text()` 参数绑定；LIKE 转义 | 全部 service |
| 恶意上传 | 读文件头"魔数"判断真实格式（JPG/PNG/WebP）；最多读 2 MB+1 字节；UUID 文件名防覆盖和路径穿越 | `upload_service.py` |
| CSV 注入 | `= + - @` 等开头的单元格前加单引号；加 BOM 防中文乱码 | `admin_booking_service.csv_cell` |
| 数据库权限过大 | 后端用普通账号 `travelgo_app`；触发器、过程、事件由 root 创建 | `backend/.env`、开发文档第 4 节 |

---

## 7. 测试方法

`backend/tests/`：9 个测试文件，共 **462 项检查全部通过**（`py -m tests.run_all`，约 35 秒，不需要启动后端）。

- **进程内调用**：`httpx.ASGITransport(app=app)`，请求直接交给 app，不走网络，但完整经过路由、依赖、异常处理器和真实数据库。
- **并发测试**（`test_bookings.py`）：用 `asyncio.gather` 同时发出两个下单请求：
  - 抢最后 2 个座位 → 断言状态码排序后是 `[201, 409]`；
  - 抢最后 1 间房（同时验证 READ COMMITTED 生效）→ `[201, 409]`。
- **直接核对数据库**：下单后查 `available_seats` 是否 -N，取消后是否还回来。
- **隔离**：每个文件一个子进程（连接池绑定事件循环）；测试数据用固定前缀标记（如 `ZZTB`、`ZZTF`），结束按前缀清理；运行前发现残留标记就以退出码 2 中止，避免污染种子数据。

---

## 8. 已知限制

如实列出，答辩时被问到可以直接说明：

| 限制 | 影响 | 可能的改进 |
|---|---|---|
| JWT 存在 localStorage | 若站点有 XSS，令牌可被读取 | 改为 HttpOnly Cookie + CSRF 令牌 |
| 无令牌吊销列表 | 退出登录后旧令牌在过期前仍有效（停用账号除外） | 缩短有效期 + refresh token |
| 酒店防超卖依赖 READ COMMITTED | 有人用默认隔离级别直接连库下单会失去保护 | 在触发器内改用锁定读，或维护 房型×日期 库存表 |
| 购物车价格可能过期 | 加入购物车后后台改价，预估总价与实际不符 | 结账前重新拉取价格并提示差异 |
| 上传的旧图片不删除 | `static/uploads` 会积累无用文件 | 定期清理未被引用的文件 |
| 超时取消有最多 5 分钟误差 | 事件每 5 分钟跑一次，实际占座 30–35 分钟 | 缩短事件间隔，或付款时额外检查下单时间 |
| 单机部署 | 无负载均衡、无读写分离 | 课程范围外 |
