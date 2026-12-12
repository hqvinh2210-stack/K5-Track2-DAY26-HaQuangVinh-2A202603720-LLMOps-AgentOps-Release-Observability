# Báo cáo cá nhân · Day26 Release gate — HaQuangVinh · 2A202603720

**Lượt thực hành ngày 12/12/2026.** Số đo, release ID và ticket ID lấy từ CLI trên bộ ticket của MSSV này. Bốn ví dụ CP1 và các lượt eval chính đã gửi trace lên Langfuse. GitHub Actions xác nhận v2 qua gate, còn hotfix bị GitHub chặn merge. [Span và score trích từ Langfuse](../../submission/evidence/langfuse-observations.json).

## 1. Thông tin

- Họ tên không dấu theo tên repo · Ha Quang Vinh.
- MSSV theo `student.yaml` · `2A202603720`.
- Email · Bổ sung email dùng cho lớp trước khi nộp.
- Repo cá nhân · [K5 Track 2 Day26](https://github.com/hqvinh2210-stack/K5-Track2-DAY26-HaQuangVinh-2A202603720-LLMOps-AgentOps-Release-Observability).
- Dataset chính · `ds-242bd212a4`, 20 ticket, ít nhất 4 ticket cần tra cứu.
- Môi trường · Windows PowerShell, Python 3.11.15.

MSSV được dùng để chọn tập ticket theo seed và chọn biến thể hotfix. Mock dùng seed từ ID ticket nên cùng bundle và cùng tập dữ liệu sẽ cho lại cùng metric. `run_id`, `release_id` và `trace_id` định danh từng lần chạy.

## 2. CP1 — Trace agent ADK

Mở Tracing trong project Langfuse và tìm từng trace theo ID. Bản trích xuất bằng chứng giữ trace ID, các span và score.

Cài instrumentation OpenTelemetry và đăng ký `say_hello` vào `hello_agent`. Pipeline chạy `researcher → writer`. `researcher` ghi kết quả vào `topic_notes` trong session state và `writer` đọc `{topic_notes}`. Example 4 tạo trước trace ID để span `adk-request` và score `user-feedback` trỏ cùng một lần chạy.

| Ví dụ | Nội dung cần nhìn thấy trên Langfuse | Trace ID / ảnh |
| --- | --- | --- |
| 1 | Generation của hello agent và tool `say_hello` | `06e87f80993a2aa2dfad1824453289ee` · [Ảnh](../../submission/evidence/cp1-trace-example1.jpg) |
| 2 | `hello-agent-request` với tags `google-adk`, `cookbook` và metadata `example = named-trace` | `375964ec9db16ff97f46942651332a67` · [Ảnh](../../submission/evidence/cp1-trace-named.jpg) |
| 3 | `research-pipeline` có span riêng cho `researcher` và `writer`. Writer tổng hợp phần ghi chú về cost, latency và prompt management | `85ac1a64f26141ccb41924040b5a7278` · [Ảnh](../../submission/evidence/cp1-trace-pipeline.jpg) |
| 4 | `adk-request` nhận score NUMERIC `user-feedback = 1`. Lệnh tạo score gửi comment `The answer was helpful.` | `589d16ad8bb1561d1850d2cf8797fbee` · [Ảnh](../../submission/evidence/cp1-trace-score.jpg) |

`Runner.run()` thực thi agent trên worker thread riêng. Scope OpenTelemetry của `propagate_attributes` ở luồng gọi có thể bị mất khi qua thread. `run_async()` giữ vòng lặp chạy agent trong async context hiện tại, nơi span kế thừa tên, tag và metadata. [Langfuse Google ADK](https://langfuse.com/integrations/frameworks/google-adk).

## 3. CP2 — Release unit và baseline

Baseline v1 có digest `sha256:417e8368e80dc27a`. Hàm băm lấy `model`, `params`, `prompt` và `tools` có mặt, sắp xếp key JSON kể cả ở cấp lồng nhau, giữ thứ tự list và lấy 16 ký tự đầu của SHA-256. `name`, `description`, `commit_message` là metadata mô tả nên đổi chúng vẫn giữ nguyên định danh cấu hình thực thi.

Trong `eval-v1-baseline.json`, judge chấm đủ 20/20. Score **65,0%** là trung bình accuracy của `category 85%`, `priority 50%` và `escalate 60%`. JSON hợp lệ 95%, tool error 0%, p95 1.073,6 ms và chi phí 0,000064 USD/ticket.

Field yếu nhất là `priority`. Hai ticket dưới đây có JSON hợp lệ nhưng bị xếp thấp hơn gold. Cả hai trace mang version `v1-417e8368`, run `eval-main-a924c447`. [Ảnh Tracing lọc theo version v1](../../submission/evidence/cp2-langfuse-filter-v1.jpg).

| Ticket | Dấu hiệu trong ticket | Gold | Output v1 | Trace |
| --- | --- | --- | --- | --- |
| `T005` | Đơn giao trễ 5 ngày và vẫn đang vận chuyển | `P2` | `P3` | `ce96e3e75f147bf66d026edc43c9c46e` |
| `T021` | Hàng vỡ khi nhận, giá trị đơn 11,5 triệu đồng | `P1` | `P3` | `ffb8d77273abdc2dd6210205e7ef9f98` |

Thử trên bản sao tạm đã có v1 trong registry. Khi đổi `temperature: 0.2 → 0.3`, `eval --label production` từ chối chạy vì digest file `sha256:f749318531a3be89` khác digest đã đăng ký. Log ở `cp2-digest-mismatch.txt`. Kiểm tra này giữ đúng liên kết giữa version, cấu hình và bằng chứng từng lần chạy. Nhãn `production` có thể trỏ sang version khác mà digest của mỗi version vẫn cố định.

## 4. CP3 — Eval gate

```powershell
python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10.json
python src/run.py gate --baseline submission/reports/eval-v1-baseline.json --candidate submission/reports/eval-v1-limit10.json
python src/run.py eval --bundle scratch/v1-temp.yaml --out submission/reports/eval-v1-temp.json
python src/run.py gate --baseline submission/reports/eval-v1-baseline.json --candidate submission/reports/eval-v1-temp.json
```

- Thử 10 ticket trên v1 trả **INCONCLUSIVE**, mã thoát 2, vì `n=10` dưới mức 15. Bằng chứng · `cp3-gate-inconclusive.txt`.
- Bundle scratch tăng temperature từ 0,2 lên 0,8 và trả **FAIL**, mã thoát 1. Score giảm từ 65% xuống 60%, nên `score_drop=0.05 > 0.02`. JSON valid 95%, tool error 0%, p95 ratio 1,0 và cost ratio 1,0 đều đạt. Bằng chứng · `cp3-gate-scratch.txt`.

`INCONCLUSIVE` yêu cầu bổ sung mẫu hoặc điểm judge trước khi cân nhắc phát hành. `FAIL` đã có đủ dữ liệu và vi phạm policy. Cả hai chặn đường phát hành thông thường. `score_drop` dùng baseline trên cùng tập ticket để đo chất lượng đã mất so với cấu hình đang phục vụ. Hai ngưỡng tuyệt đối của policy vẫn đạt trong lần thử scratch, nên chúng không phát hiện mức giảm 5 điểm phần trăm.

## 5. CP4 — Candidate và phát hành

v2 thêm quy tắc cụ thể cho P1, P2 và P3. P1 ưu tiên thiệt hại lớn hay sự cố khẩn, P2 cho ngoại lệ đang cần xử lý trong ca, P3 dành cho việc thông thường. Giữ model `logix-mini`, temperature 0,2, max tokens 256 và tool schema. Chênh lệch pinned duy nhất giữa v1 và v2 là `prompt`. Candidate digest `sha256:884a3b4e88ace61d`.

| Metric | v1 | v2 | Thay đổi |
| --- | ---: | ---: | ---: |
| Score | 65,0% | 71,67% | +6,67 điểm % |
| Category accuracy | 85% | 85% | 0 |
| Priority accuracy | 50% | 70% | +20 điểm % |
| Escalate accuracy | 60% | 60% | 0 |
| JSON hợp lệ | 95% | 95% | 0 |
| Tool error | 0% | 0% | 0 |
| p95 latency giả lập | 1.073,6 ms | 1.108,4 ms | +3,24% |
| USD/ticket giả lập | 0,000064 | 0,000077 | +20,31% |

Prompt dài hơn làm chi phí và độ trễ giả lập tăng. p95 vẫn dưới mức tăng tối đa 30% và cost/ticket dưới 100%. Gate có cả năm check đạt khi judge chấm đủ. Kết quả CI local nằm ở `cp4-ci-local.txt`.

- `rel-ebf2f122fb` · `PAUSED`. Với `--judge-timeout 0.3`, hai phía đều được chấm 15/20, coverage 75% thấp hơn 90%. Candidate được đăng ký là v2, production giữ v1.
- `rel-9caa49c4ab` · `PROMOTED`. Judge chấm 20/20. Gate PASS và nhãn chuyển v1 → v2. [Report gate của lần promote](../../submission/reports/rel-9caa49c4ab-gate.json).
- Cùng ticket `T021`, baseline xuất `P3` và candidate xuất `P1`, trùng gold. Trace v1 `6799cca6c94db57704f01ba7e1a828ef` · trace v2 `9f83fe6357486f702136e1ab63026914`. [Ảnh v1](../../submission/evidence/cp4-trace-v1-T021.jpg) · [Ảnh v2](../../submission/evidence/cp4-trace-v2-T021.jpg).
- PR v2 vào `main` đã chạy `eval-gate` với baseline v1 và có kết quả **PASS**. Workflow chạy đủ 11 test trước khi so candidate. PR đã được merge khi check xanh. [PR #1](https://github.com/hqvinh2210-stack/K5-Track2-DAY26-HaQuangVinh-2A202603720-LLMOps-AgentOps-Release-Observability/pull/1) · [Ảnh check xanh](../../submission/evidence/cp4-pr-green.jpg) · [Log GitHub Actions](../../submission/evidence/cp4-github-actions.txt).

## 6. CP5 — Báo cáo sự cố hotfix

### Timeline của lượt diễn tập có trace

Giờ theo GMT+7 ngày 12/12/2026. Timestamp gốc trong audit dùng UTC. [Audit log](../../release/audit_log.jsonl).

| Giờ | Sự kiện | Release ID hoặc report | Production sau bước |
| --- | --- | --- | --- |
| 15:50:11 | Hotfix được tạo từ v2. Gate phát hiện regression và release ghi `blocked` | `rel-fdbc439551` | v2 |
| 15:50:17 | Override khẩn cấp cho ticket `INC-2601` | `rel-63772430c5` | v3 |
| 15:50:17–15:50:22 | Đánh giá production hotfix cho score 61,67% | `eval-v3-hotfix-production.json` | v3 |
| 15:50:22 | Rollback về version 2 | `rel-bdab9fbc1f` | v2 |

### Nguyên nhân và tác động

CLI `make-fault` tạo `v3-hotfix.yaml` với digest `sha256:676a1c4aa99e2e59`. `diff` chỉ ra pinned field `params` đổi temperature **0,2 → 1,0**, còn `max_tokens` giữ 256. Thay đổi làm metric phân loại giảm trên cùng 20 ticket. Category đi từ 85% xuống 80%, priority từ 70% xuống 55% và escalate từ 60% xuống 50%.

| Ticket | Field | Gold và output v2 | Output hotfix | Hệ quả quan sát được |
| --- | --- | --- | --- | --- |
| `T014` | `priority` | `P2` | `P3` | Ticket hoàn tiền quá hạn bị hạ ưu tiên |
| `T007` | `category` | `hang_hong` | `hoan_tien` | Ticket hàng hỏng bị gắn nhãn hoàn tiền |
| `T032` | `escalate` | `true` | `false` | Ticket cần chuyển cấp bị bỏ cờ |

Hai trace từ `rel-fdbc439551-candidate.json` mang version `cand-676a1c4a`. Report quan sát production sau override mang version `v3-676a1c4a` và tái hiện regression với cùng digest. Trace `T014` `a9d6eb0630f7253317283eb1ca374ca4` · trace `T007` `4f5d6ecbac6031bd7b2d17055453a130`. [Ảnh T014](../../submission/evidence/cp5-trace-hotfix-1.jpg) · [Ảnh T007](../../submission/evidence/cp5-trace-hotfix-2.jpg).

Score giảm **71,67% → 61,67%**. Report gate cho `score_drop=0.10`, gấp 5 lần mức tối đa `0.02`. JSON hợp lệ vẫn 95% và tool error vẫn 0%, vừa đạt cả hai ngưỡng tuyệt đối. Policy chỉ có hai ngưỡng đó sẽ cho hotfix qua. P95 ratio `1.0054` và cost ratio `1.0` cũng đạt giới hạn, nên chất lượng phân loại là nguyên nhân khiến gate chặn lần này.

### Override, rollback và phòng ngừa

- Override dùng `emergency-promotion-v1`, ticket `INC-2601` và lý do “Diễn tập ngoại lệ khẩn cho yêu cầu phát hành ngoài giờ.” Quyết định gate vẫn ghi `FAIL` trong audit, với action `override-promoted`.
- Rollback dùng `rollback --to-version 2 --reason "Khôi phục v2 sau khi xác nhận regression của hotfix." --ticket INC-2601`. Đo **1,802 giây** gồm khởi động CLI và đồng bộ nhãn. Registry đã giữ version 2, nên rollback chỉ dời nhãn và ghi audit. Một rollback code thông thường cần đưa bản build cũ qua pipeline triển khai.
- Với sự cố tương tự, review những thay đổi temperature cùng test chất lượng, giữ check tương đối bắt buộc, lưu trace theo digest. Override cần người trực phát hành phê duyệt, ticket chỉ định người theo dõi, thời hạn và tiêu chí rollback. `score_drop=0.10` là tín hiệu đủ để rollback trong diễn tập này.
- PR hotfix vào `codex/day26-release-review`, nhánh kiểm duyệt giữ baseline v2. Workflow qua 11 test rồi ra **FAIL** vì `score_drop=0.10`. Check `gate` là bắt buộc trên nhánh này và GitHub ghi trạng thái merge `BLOCKED`. [PR #2](https://github.com/hqvinh2210-stack/K5-Track2-DAY26-HaQuangVinh-2A202603720-LLMOps-AgentOps-Release-Observability/pull/2) · [Ảnh check đỏ](../../submission/evidence/cp5-pr-red.jpg) · [Log GitHub Actions](../../submission/evidence/cp5-github-actions.txt).

## 7. Bonus (bỏ trống nếu không làm)

- **B1** · Hai test kiểm tra assignment của session đang mở khi tăng canary 5% → 25%, và danh sách drain theo thứ tự sau abort. Bucket 18 giữ nguyên, nhưng khi ngưỡng đổi từ 5 lên 25, phép so bucket với ngưỡng đổi kết quả. Lưu cohort lần đầu giúp session cũ giữ bản đang dùng, còn session mới dùng tỉ lệ mới. Sau abort, session canary cũ được drain và session mới đi stable.
- **B2** · `PSI=0.8259`, mức `drift`. `giao_tre` tăng từ 25% lên 57,5%, `hang_hong` giảm từ 30% xuống 5% giữa tập chính và toàn bộ dữ liệu peak. Report peak `ds-eb14127e21` dùng 20 ticket với cùng digest v2. Score tăng 71,67% → 78,33%, nhưng category accuracy giảm 85% → 75% và JSON hợp lệ giảm 95% → 90%. Với cửa sổ chỉ có 20 mẫu, một ticket tương ứng 5 điểm phần trăm. Khi vận hành, dùng cỡ mẫu tối thiểu, chờ drift lặp lại qua nhiều cửa sổ và kiểm tra riêng JSON valid cùng chất lượng từng nhóm trước khi kết luận.

## 8. Khó khăn và cách xử lý

- PowerShell nhận Python 3.11 qua `python`, còn launcher `py` không liệt kê interpreter. Tạo `.venv` bằng `python -m venv .venv` và cài `requirements.txt` vào môi trường riêng.
- Lượt timeout cố tình thiếu điểm judge để phân biệt INCONCLUSIVE với FAIL. Lượt ban đầu 10 mẫu dùng tên report riêng để bảo toàn baseline đủ 20 ticket.
- GitHub ban đầu báo “No workflows found” trên fork dù `main` có file workflow. Sau khi Actions được kích hoạt, mở lại PR v2 để phát sinh sự kiện `pull_request`. Đối chiếu log từng job để biết PR hotfix đỏ vì `score_drop`. [Hướng dẫn bật workflow trên fork](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request).

## 9. Tự đánh giá

- Test công khai và bonus · **11/11 pass**. Các bước trạng thái đã đối chiếu với audit, registry và report CLI.
- C1 có bốn trace với ảnh và score đã xác minh qua API. C2 và C3 đã kiểm tra logic và số liệu có trace. C4 và C5 có check GitHub xanh/đỏ, ảnh trace, log và audit. C6 cần kiểm tra thông tin cá nhân rồi tự nộp link repo trên LMS.
- Điểm rút ra từ sự cố · Hotfix vẫn phát JSON hợp lệ và tool hoạt động, nhưng priority giảm 15 điểm phần trăm. Giữ baseline cùng tập ticket và check `score_drop` làm lộ lỗi mà hai ngưỡng tuyệt đối bỏ sót.

## 10. Tài liệu tham khảo

- Đề bài `CHECKPOINTS.md`, `RULES.md`, `RUBRIC.md`, `SUBMISSION.md` và policy `gate-v1` trong repo.
- [Tích hợp Google ADK trên Langfuse](https://langfuse.com/integrations/frameworks/google-adk).
- ChatGPT/Codex hỗ trợ đọc đề, triển khai bản nháp TODO và test, chạy CLI, đối chiếu Langfuse, phân tích report và soạn báo cáo. Các số đo và ID lấy từ lượt chạy thật trên MSSV trong `student.yaml`.
