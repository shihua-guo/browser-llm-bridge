# browser-llm-bridge

本地 OpenAI 兼容桥接服务：通过浏览器页面对话能力，暴露 `/v1/chat/completions`。

## 当前版本

v0.1 提供：
- `GET /health`
- `GET /v1/models`
- `POST /v1/chat/completions`（仅 `stream=false`）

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

## 重要说明

- 这是本机单用户桥接服务，不建议公网暴露。
- 页面结构依赖选择器，若 UI 变动需更新 `.env` 里的 selector。
- `stream=true` 还未实现。
