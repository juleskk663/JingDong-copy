# 首页个性化推荐算法设计

## 提示词

请为我设计一个算法，在首页的商品推送上根据用户最近搜索的品类，最近消费的品类，购物车中的品类进行推荐。

请你自己阅读我的项目编写，并且记录 ai 交互记录。

## AI 回复（基于项目现状）

### 1. 现状梳理

| 模块 | 当前实现 | 与推荐的关系 |
| --- | --- | --- |
| 首页 `pages/index/index.vue` | `GET /products?page=1&page_size=20`，无登录也可访问 | **未个性化**，按 `Product.id desc` 排序 |
| 搜索 `pages/search/*` | 关键词存 **本地** `uni.getStorageSync('search_history')`，最多 10 条 | 后端**无**搜索记录，**无** category_id |
| 商品列表 `GET /products` | 支持 `category_id` / `keyword` / `sort=sold` 等 | 可作为召回池 |
| 购物车 `GET /cart` | `CartItem` + `Product`，返回 `available`/`status` | 可统计品类，需排除失效商品 |
| 订单 | 状态机 `pending_pay→pending_ship→pending_receive→completed` | **消费品类**建议取 `completed`（确认收货） |
| 分类 seed | 推荐、手机数码、美妆服饰、家电、食品生鲜 | `Product.category_id` 已关联 |

**结论**：推荐逻辑应放在**后端**统一计算；搜索需补一条「上报 + 关键词映射品类」链路，否则只能依赖本地 history 且无法跨端。

---

### 2. 算法目标

输入：用户 `user_id`（未登录走冷启动）  
输出：首页「为你推荐」商品列表 `N=20` 条，均为 `status=on_sale`。

核心思路：**先算品类兴趣分 → 按品类配额召回商品 → 品类内按热度排序 → 去重与多样性控制**。

---

### 3. 三类信号与权重

#### 3.1 时间衰减（通用）

\[
decay(\Delta t) = e^{-\Delta t / \tau}
\]

| 信号 | 半衰期 τ | 基础权重 w | 说明 |
| --- | --- | --- | --- |
| 搜索品类 S | 7 天 | 1.0 | 意图信号，弱于成交 |
| 消费品类 C | 30 天 | 2.5 | 以 `completed` 订单为准 |
| 购物车品类 B | 无衰减（快照） | 3.0 | 准购买，当前车中有效商品 |

#### 3.2 搜索品类 S（需新增）

**数据来源（建议）**：

1. 新增表 `search_logs(user_id, keyword, created_at)`
2. 用户端 `pages/search/result.vue` 搜索成功时 `POST /search/logs { keyword }`
3. 映射品类：对 keyword 查 `products.title.contains(keyword)` 的**命中商品**，按 `category_id` 计数归一化

\[
S_k = \sum_{e \in \text{search events}} decay(t_e) \cdot share_k(keyword_e)
\]

其中 `share_k(keyword)` = 该关键词命中商品中属于品类 k 的占比。

**过渡方案（不改后端时）**：登录用户可将本地 `search_history` 批量上报一次；未登录 S=0。

#### 3.3 消费品类 C（可直接查库）

SQL 思路：

```sql
-- 已完成订单 → order_items → products.category_id
SELECT p.category_id, SUM(oi.quantity * oi.price), o.completed_at
FROM orders o
JOIN order_items oi ON oi.order_id = o.id
JOIN products p ON p.id = oi.product_id
WHERE o.user_id = :uid AND o.status = 'completed'
ORDER BY o.completed_at DESC
LIMIT 50
```

\[
C_k = \sum_{j} w_C \cdot decay(t_j) \cdot \frac{amount_{j,k}}{\sum amount_j}
\]

若用户仅有已支付未收货订单，可选用 `paid_at` 且权重 ×0.5 作为弱信号（可选）。

#### 3.4 购物车品类 B（可直接查库）

```sql
SELECT p.category_id, SUM(ci.quantity)
FROM cart_items ci
JOIN products p ON p.id = ci.product_id
WHERE ci.user_id = :uid AND p.status = 'on_sale'
GROUP BY p.category_id
```

\[
B_k = w_B \cdot \frac{qty_k}{\sum qty}
\]

与现有 `serialize_cart_item` 一致：**下架/失效不计入**。

#### 3.5 品类兴趣融合

\[
CatScore(k) = 0.25 \cdot norm(S_k) + 0.45 \cdot norm(C_k) + 0.30 \cdot norm(B_k)
\]

对 S/C/B 向量分别做 min-max 或 L1 归一化后再融合。

---

### 4. 商品召回与排序

#### 4.1 选 Top 品类

取 `CatScore` 前 **K=4** 个品类（全库仅 5 个分类，K 不宜过大）。

#### 4.2 品类配额

首页 `N=20`：

| 排位 | 品类配额 |
| --- | --- |
| Top1 | 8 件 |
| Top2 | 6 件 |
| Top3 | 4 件 |
| Top4 | 2 件 |

#### 4.3 品类内商品分

\[
ProdScore(p) = CatScore(category(p)) \times (1 + 0.3 \cdot norm(sold_p))
\]

- 仅 `Product.status == 'on_sale'`
- 排除：已在购物车中的 `product_id`（可选，避免重复）
- 排除：用户最近 7 天 `completed` 已购的同款（可选）

同分：`sold DESC, id DESC`（与现有 `sort=sold` 一致）。

#### 4.4 多样性

- 同一品类相邻商品不超过 **3** 个（简单重排）
- 同一商家 `merchant_id` 上限 **40%**（8/20）

---

### 5. 冷启动与未登录

| 场景 | 策略 |
| --- | --- |
| 未登录 | 全站热销：`order_by(Product.sold.desc())`，与搜索页「搜索推荐」一致 |
| 登录但三无信号 | 70% 热销 + 30% 新上架（`id desc`） |
| 仅有购物车 | 提高 γ，Top 品类直接来自 B |
| 仅有搜索 | 提高 α，Top 品类来自 S |

---

### 6. 接口设计（建议）

```
GET /api/v1/products/recommend?page_size=20
Authorization: Bearer <token>   # 可选；无 token 走冷启动
```

响应复用现有 `ProductOut` 列表，额外可选字段：

```json
{
  "code": 0,
  "data": {
    "items": [ /* ProductOut[] */ ],
    "strategy": "personalized | hot",
    "top_categories": [
      { "category_id": 2, "name": "手机数码", "score": 0.82 }
    ]
  }
}
```

**前端改动**：`pages/index/index.vue` 将 `api.products()` 改为 `api.productsRecommend()`；登录态 `onShow` 刷新。

**新增（搜索上报）**：

```
POST /api/v1/search/logs
{ "keyword": "蛋白粉" }
```

---

### 7. 数据表（建议）

```text
search_logs
  id, user_id, keyword, created_at
  INDEX (user_id, created_at)
```

`ensure_schema` 或迁移脚本补表；消费/购物车**无需新表**。

---

### 8. 伪代码（后端 services/recommend.py）

```python
def recommend_for_user(db, user_id, n=20):
    S = category_scores_from_search(db, user_id)      # 新
    C = category_scores_from_orders(db, user_id)      # status=completed
    B = category_scores_from_cart(db, user_id)        # on_sale only

    if not any([S, C, B]):
        return hot_products(db, n), "hot"

    cat_score = fuse(S, C, B, alpha=0.25, beta=0.45, gamma=0.30)
    top_cats = top_k(cat_score, k=4)
    quotas = [8, 6, 4, 2]

    picked = []
    seen_ids = set()
    for (cat_id, _), quota in zip(top_cats, quotas):
        products = (
            db.query(Product)
            .filter(Product.category_id == cat_id, Product.status == "on_sale")
            .order_by(Product.sold.desc(), Product.id.desc())
            .limit(quota * 3)  # 多取一些再过滤
        )
        for p in products:
            if p.id in seen_ids:
                continue
            if len([x for x in picked if x.category_id == cat_id]) >= quota:
                break
            picked.append(p)
            seen_ids.add(p.id)

    picked = diversify_by_merchant(picked, max_ratio=0.4)
    if len(picked) < n:
        picked += hot_products(db, n - len(picked), exclude=seen_ids)
    return picked[:n], "personalized"
```

---

### 9. 演示路径（实现后）

1. `user01` 搜索「蛋白粉」→ 上报搜索 log → 首页应偏「食品生鲜/健身相关」
2. 下单并完成收货（手机类商品）→ 首页增加「手机数码」权重
3. 购物车保留「家电」商品 → 首页家电类占比上升
4. 退出登录 → 首页恢复全站热销

---

## 我的思考

- 项目已有 `category_id`、`sold`、购物车 `available`、订单 `completed`，**消费与购物车信号可立刻落地**。
- 搜索目前只有本地 keyword，要做「搜索品类」必须补 `search_logs` + 关键词→品类映射；这是唯一前置依赖。
- 算法先用**规则 + 加权 + 配额**，不引入 ML，符合课程/演示项目复杂度；后续可替换为协同过滤。
- 首页现用 `GET /products` 全量 id 排序，改推荐接口影响面小，商家/分类页逻辑不变。

## 下一步动作

1. 后端：`search_logs` 表 + `POST /search/logs` + `GET /products/recommend`
2. 用户端：搜索结果页上报 keyword；首页改调推荐接口
3. 可选 pytest：构造 user 搜索/下单/加购后，断言 recommend 返回品类分布
4. 文档：在 `docs/api-convention.md` 补充推荐接口说明
