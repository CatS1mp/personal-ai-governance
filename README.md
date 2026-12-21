# Personal AI Governance

Kho tri thức và quản trị AI cá nhân, độc lập model/nhà cung cấp.

Nguồn chuẩn: repo này. Cursor User map tới file trong repo (không copy meta/skill SoT). Không sửa Rule/Skill `external-live` từ đây.

## Dùng

```text
py -3 -m pip install -r requirements.txt
py -3 scripts/validate.py
py -3 -m unittest tests.test_governance
py -3 scripts/eval_golden.py
py -3 scripts/export_cursor.py
```

Khi tạo/sửa/gỡ chỉ dẫn bền vững: skill `instruction-governance`, rồi proposal → duyệt → registry + CHANGELOG → `python scripts/export_cursor.py` (map User Cursor tới Git).

## Data Governance Gateway Mock MVP

Tạo môi trường riêng trên Windows bằng Python 3.13 và chạy kiểm thử từ repo.

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/validate.py
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe scripts/eval_golden.py
```

Để thử duyệt thủ công, dùng client MCP local khởi chạy lệnh dưới đây qua stdio với thư mục làm việc là repo. Cấu hình client cho phép chờ ít nhất 130 giây. SDK client trong suite đã được kiểm thử với giá trị này.

```powershell
.venv\Scripts\python.exe -m data_governance.gateway serve
```

Gọi `review_demo` với `scenario` (enum A1, gồm plan synthetic). Gọi `review_plan` / `review_execution` / `review_instruction` với `contract` **hoặc** `{request_id, confirmation}` (xor). `review_plan` = `minimized_plan_review` (P1), `review_execution` = `minimized_execution_review` (P2), `review_instruction` = `minimized_instruction_review` (P3). Kind sai tool → `denied`. MCP server name: `data-governance`. Enum không phải kế hoạch thật. `contract` = requirement/scope/bước/cờ; Gateway từ chối flag credential/L0/prod, leak (path/key/SQL/PII), field cấm, thiếu requirement/bước. Payload `contract` P1 luôn **manual**. P2 và P3 auto khi mode `synthetic-auto` và gói đã qua schema/leak/flag; `--approval-mode manual` vẫn Chat APPROVE. Lần 1 tool trả `approval_required`, `request_id`, `payload`. User gõ `APPROVE` trên chat; Agent gọi lại `request_id` + `confirmation: APPROVE`. Yếu hơn CLI: Agent chuyển tiếp `APPROVE`, Gateway **không** xác thực user. Chat APPROVE là chỉ dẫn, không phải authentication. Approval gửi dữ liệu ≠ cho thực thi kế hoạch. `synthetic-auto` không áp contract P1; P2/P3 auto khi gói hợp lệ. P3: user duyệt nội dung sẽ lưu trước; Gateway **không** xác minh consent đó. Jev `no_objection` không cấp quyền ghi Rule/Skill/Case. Jev trên `contract` trả thêm `sufficiency` (`reviewable`|`insufficient_context`) và `focus` (tên field, id bước/verification/principle của gói đó, hoặc `none`). Enum A1 chỉ `decision`. `--approval-mode` mặc định `manual`. User MCP: `--provider jev --approval-mode synthetic-auto` — sáu enum plan không chờ terminal; `synthetic_baseline` / `synthetic_edge` / contract P1 chờ duyệt; P2/P3 auto khi gói hợp lệ. Tool không đổi được mode. Trong một terminal riêng, lấy request ID từ `<request-id>.request.json` trong `%LOCALAPPDATA%\PersonalAIGovernance\gateway`. Dùng cùng `--state-dir` nếu đổi thư mục.

```powershell
Get-ChildItem "$env:LOCALAPPDATA\PersonalAIGovernance\gateway" -Filter '*.request.json'
.venv\Scripts\python.exe -m data_governance.gateway approve <request-id>
```

Kiểm tra payload tổng hợp và đích `mock-local` rồi gõ `APPROVE`. Yêu cầu chờ tối đa 120 giây. Một server giữ khóa ghi trong mỗi thư mục trạng thái. Server xử lý một yêu cầu tại một thời điểm, tối đa 10 lượt gọi provider mỗi phiên và 5 lượt trong 60 giây trượt. Timeout 5 giây vẫn tính quota. Restart đặt lại quota. Audit `audit.jsonl` chỉ lưu metadata, giữ tối đa 1 MiB và dừng dispatch khi đầy. Việc xử lý file đã đầy thuộc người vận hành.

Demo cùng tài khoản Windows chỉ xác minh luồng chức năng. Agent có quyền ghi thư mục trạng thái có thể tự tạo bản duyệt. Gateway kiểm soát lời gọi qua tool của nó. Shell, trình duyệt, host và MCP khác có thể dùng đường mạng riêng. Mock chạy trong process và trả ý kiến tư vấn từ dữ liệu tổng hợp. PROP-20261217-01: hoãn ổ khóa OS; Agent không được bỏ duyệt trừ khi user cho phép trong phiên.

Jev (TypeSafe) mặc định tắt. Test dùng máy giả, không gọi API. Khi bạn tự bật, tạo file một dòng `%LOCALAPPDATA%\PersonalAIGovernance\credentials\typesafe_api_key` rồi:

```powershell
.venv\Scripts\python.exe -m data_governance.gateway --provider jev serve
```

Cùng `--provider jev` khi `approve`. Cùng tài khoản Windows, Agent có thể đọc file key nếu phiên được phép đọc. Không commit file đó.

Smoke 2026-12-18: một lần `synthetic_baseline` qua Gateway, audit `ok` / `attempt=1`.

P1 Synthetic Workflow **hoàn thành**. Jev **không** có quyền thực thi. Hook **fail-open**. Gateway **không** bắt buộc Agent gọi. Enum plan **không** phải kế hoạch thật. Cấu hình User MCP/`hooks.json` nằm ngoài Git.

### Cursor MCP (User Scope)

Gateway đăng ký một lần trong `%USERPROFILE%\.cursor\mcp.json`, dùng cho mọi project. Source code vẫn là repo này. Cursor đang `--provider jev --approval-mode synthetic-auto`. MCP mở cửa `review_demo`, `review_plan`, `review_execution`, `review_instruction`; Agent không bị bắt buộc gọi Gateway. Reload MCP sau khi đổi tool. Mock PASS rồi Jev PASS 2026-12-18 (`synthetic_baseline`). Sáu plan enum Group C PASS 2026-12-19 trên User MCP.

Duyệt terminal riêng, cùng `--provider` với serve:

```powershell
Get-ChildItem "$env:LOCALAPPDATA\PersonalAIGovernance\gateway" -Filter *.request.json
.\.venv\Scripts\python.exe -m data_governance.gateway --provider jev approve <request-id>
```

Rollback mock: trong block `data-governance-gateway` đổi `"jev"` thành `"mock"`, reload MCP. Bản sao `mcp.json.bak-*` trong `%USERPROFILE%\.cursor`, không đưa vào Git. Không xóa codegraph, stitch, github. Xóa hẳn Gateway: xóa đúng block `data-governance-gateway`.

## Chưa làm (V2, cố ý bỏ MVP)

Không tạo file/module cho các mục này cho đến khi có nhu cầu thật.

| Mục | Là gì | Làm khi |
|---|---|---|
| Client 2 | Adapter host khác (Claude Code, Codex, ChatGPT…) | Dùng thêm một AI và cần đồng bộ chỉ dẫn |
| Promptfoo | Eval tự chạy, so sánh có/không rule | Có 10–30 task thật để đo rule có ích |
| Compiler | Chọn Rule/Skill/Case theo task, cắt context | Chỉ dẫn nhiều, nhồi hết vào context |
| Server | API/SQLite/MCP query kho | Nhiều máy/app, không chỉ mở Git repo |

Cùng nhóm sau: Rulesync, model gateway, multi-agent, vector DB.

## Cấu trúc

| Path | Việc |
|---|---|
| `governance/constitution.md` | Invariant L0 |
| `rules/meta-governance.md` | Meta rule (xuất alwaysApply) |
| `skills/instruction-governance/` | Meta skill |
| `governance/registry.yaml` | Chỉ mục SoT |
| `governance/proposals/` | Đề xuất chưa hiệu lực |
