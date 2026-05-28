# FIFA Predict 2026 - 部署文档

## 前置条件

- [ ] Cloudflare 账户
- [ ] Wrangler CLI 已安装
- [ ] 已登录 wrangler (`wrangler login`)
- [ ] 域名 `fifa-predict.hawkren.online` 已在 Cloudflare 解析
- [ ] 已配置 API 密钥：
  - Tavily API Key
  - Serper.dev API Key
  - LongCat API Key

## 部署步骤

### 1. 部署 Workers

```bash
# 部署主 API Worker
wrangler deploy

# 如果环境变量未配置，请先设置
echo "YOUR_TAVILY_API_KEY" | wrangler secret put TAVILY_API_KEY
echo "YOUR_SERPER_API_KEY" | wrangler secret put SERPER_API_KEY
echo "YOUR_LONGCAT_API_KEY" | wrangler secret put LONGCAT_API_KEY
echo "YOUR_FOOTBALL_DATA_API_KEY" | wrangler secret put FOOTBALL_DATA_API_KEY
```

### 2. 配置 Cron Triggers

在 `wrangler.toml` 中添加定时任务配置：

```toml
[[triggers]]
crons = ["0 0,8,16 * * *"]  # 每8小时采集赔率
```

手动触发采集：

```bash
curl -X POST https://fifa-predict.hawkren.online/internal/collect-odds \
  -H "Content-Type: application/json" \
  -d '{"task_type": "daily"}'
```

### 3. 部署前端到 Cloudflare Pages

```bash
# 方法A：通过 Wrangler
cd src/frontend
npx wrangler pages deploy dist

# 方法B：通过 Cloudflare Dashboard
# 1. 打开 https://dash.cloudflare.com/
# 2. Workers & Pages -> Create application -> Pages
# 3. 连接 GitHub 仓库或手动上传 dist 目录
```

### 4. 配置自定义域名

```bash
# Cloudflare Dashboard -> Pages -> fifa-predict -> Custom domains
# 添加: fifa-predict.hawkren.online
```

### 5. 配置 Cloudflare Access

> ⚠️ 以下步骤需在 Cloudflare Dashboard 中手动操作

1. 打开 [Cloudflare Dashboard](https://dash.cloudflare.com/)
2. 进入 **Zero Trust** → **Access** → **Applications**
3. 点击 **Add an application** → **Self-hosted**
4. 配置应用:
   - **Application name**: `fifa-predict`
   - **Domain**: `fifa-predict.hawkren.online`
   - **Session Duration**: 24h
5. 配置策略:
   - **Policy name**: `Admin Access`
   - **Action**: Allow
   - **Email OTP**: `huangliang@hawkren.online`（或选择 `Emails` → 输入邮箱）
6. 保存并验证：访问 `https://fifa-predict.hawkren.online` 应弹出验证码页面

> 💡 可选：如只需要保护 API 而非前端页面，可将 Application domain 设为 `api.fifa-predict.hawkren.online`

### 6. 初始化数据库

```bash
# 执行远程数据库 Schema
wrangler d1 execute fifa-predict-db --file=schema.sql --remote
```

## 验证部署

部署完成后，验证以下端点：

```bash
# 1. 健康检查
curl https://fifa-predict.hawkren.online/

# 2. 统计数据
curl https://fifa-predict.hawkren.online/api/statistics

# 3. 比赛列表
curl https://fifa-predict.hawkren.online/api/matches

# 4. 前端页面
open https://fifa-predict.hawkren.online
```

## 分阶段采集策略

| 阶段 | 时间范围 | 频率 | 方式 |
|------|----------|------|------|
| 非比赛日 | 赛前7+天 | 每8小时 | Cron Trigger 自动 |
| 赛前密集期 | 比赛前1-7天 | 每4小时 | 手动触发 / GitHub Actions |
| 比赛日 | 比赛当天 | 每2小时 | 手动触发 / GitHub Actions |
| 赛后 | 比赛结束后 | 触发1次 | 手动触发 |

## 成本估算

| 服务 | 月成本 | 说明 |
|------|--------|------|
| Cloudflare Workers | 免费 | 10万请求/天 |
| Cloudflare D1 | 免费 | 5GB 存储 |
| Cloudflare KV | 免费 | 100万读取/天 |
| Cloudflare Pages | 免费 | 500次构建/月 |
| Cloudflare Access | 免费 | 50 用户 |
| Tavily API | 免费 | 1000次/月 |
| Serper.dev API | 免费 | 2500次/月 |
| LongCat API | Token Plan | 按量计费 |
| **总计** | **约 ¥0-50/月** | 仅 LLM 费用 |

## 域名配置

- 主域名: `hawkren.online`（已在 Cloudflare）
- 子域名: `fifa-predict.hawkren.online`
- DNS 记录: Cloudflare 自动管理（Pages 和 Workers）

## 注意事项

1. Workers 10ms CPU 限制：LLM 调用走外部异步，不在 Worker 内同步等待
2. D1 免费 5GB：世界杯数据约 3.5MB，完全够用
3. Cron Triggers 免费限制：最多 3 个定时任务
4. 建议使用 GitHub Actions 作为补充调度器
5. .env 文件不要提交到 git 仓库
