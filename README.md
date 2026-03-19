# browser-llm-bridge

本地 OpenAI 兼容桥接服务：优先通过**代码调用后端接口**，浏览器仅用于承载登录会话；必要时可回退到 DOM 交互模式。

## 当前版本

v0.2 提供：
- `GET /health`
- `GET /v1/models`
- `POST /v1/chat/completions`（仅 `stream=false`）
- `api_first` 模式：浏览器只负责登录态，实际请求走代码调用
- `dom_only` 模式：保留原有页面输入/点击方式

## 快速开始

```bash
cd /root/projects/apps/browser-llm-bridge
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

> 首次使用 Playwright 需要安装浏览器依赖：

```bash
playwright install chromium
```

若你在内网环境无法下载浏览器，可直接复用本地浏览器可执行文件：

1. 在 `.env` 里设置：
```env
BROWSER_EXECUTABLE_PATH=C:\\OpenClaw\\browsers\\chromium-1208\\chrome-win64\\chrome.exe
```
2. 启动时会优先使用该本地浏览器，不再依赖 `playwright install` 下载产物。

启动：

```bash
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8787
```

## 测试

```bash
curl http://127.0.0.1:8787/health
```

```bash
curl http://127.0.0.1:8787/v1/models \
  -H 'Authorization: Bearer dev-local-key'
```

```bash
# Linux/macOS/Git-Bash (single quotes)
curl http://127.0.0.1:8787/v1/chat/completions \
  -H 'Authorization: Bearer dev-local-key' \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "browser-qwen",
    "messages": [
      {"role": "user", "content": "你好，做个自我介绍"}
    ],
    "stream": false
  }'
```

```powershell
# PowerShell (use double-quoted JSON string)
$body = '{"model":"browser-qwen","messages":[{"role":"user","content":"你好，做个自我介绍"}],"stream":false}'
Invoke-RestMethod -Uri "http://127.0.0.1:8787/v1/chat/completions" `
  -Method Post `
  -Headers @{ Authorization = "Bearer dev-local-key" } `
  -ContentType "application/json" `
  -Body $body
```

```cmd
:: Windows CMD
curl http://127.0.0.1:8787/v1/chat/completions ^
  -H "Authorization: Bearer dev-local-key" ^
  -H "Content-Type: application/json" ^
  -d "{\"model\":\"browser-qwen\",\"messages\":[{\"role\":\"user\",\"content\":\"你好，做个自我介绍\"}],\"stream\":false}"
```

## 模式说明

### 1) `BRIDGE_MODE=api_first`（推荐）
- 浏览器仅用于承载登录上下文（cookie/session 由浏览器内部处理）
- 代码通过页面上下文 `fetch` 调用 `CHAT_API_URL`
- 不做凭据导出/复用
- 若 API 调用失败，会自动回退到 DOM 模式（可关闭：把 `BRIDGE_MODE` 改成 `dom_only`）

### 2) `BRIDGE_MODE=dom_only`
- 使用页面输入框 + 发送按钮 + 回答选择器的传统方式

## 重要说明

- 这是本机单用户桥接服务，不建议公网暴露。
- 页面结构依赖选择器，若 UI 变动需更新 `.env` 里的 selector。
- `stream=true` 还未实现。
- `api_first` 需要你提供可调用的 `CHAT_API_URL` 及对应请求/响应映射（`CHAT_API_BODY_TEMPLATE`、`CHAT_API_RESPONSE_PATHS`）。
