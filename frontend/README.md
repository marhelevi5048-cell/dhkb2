# 前端应用

基于 Vue3 + TypeScript + Vite + Ant Design Vue 构建的文献资源库管理界面。

## 环境要求

- Node.js 18+
- pnpm（推荐）

## 快速启动

```bash
cp .env.example .env
pnpm install
pnpm dev
```

访问：http://localhost:5173

## 构建生产包

```bash
pnpm build
```

## 页面路由

| 路径 | 页面 |
|------|------|
| `/` | 平台总览（统计卡片） |
| `/documents` | 文献列表（搜索/筛选/操作） |
| `/documents/upload` | 文献上传（拖拽上传+元数据表单） |
| `/documents/:id` | 文献详情（元数据/文件信息/解析任务/PDF预览） |
| `/parsing/tasks` | 解析任务列表 |
| `/system` | 系统状态（健康检查） |

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `VITE_API_BASE_URL` | 后端 API 地址 | `http://localhost:8000` |
