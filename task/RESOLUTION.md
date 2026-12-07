# 东区示范片段换号 · 本周课单承接处置结论

- 任务：Solo-BingwuYear-11（来源更正：东区一条已确认示范片段换编号，动作/标签/时码/校区未变，旧号撤下；课程组主张同内容新号承接原课，档案组要求原课单作废重签；课明早开、重签排下周；本周必须改练另一条已核片段）
- 处置日期：2026-12-07（周一，2026-W50）；上课时间：2026-12-08（周二）08:30（W50）；档案重签最早档期：2026-W51（2026-12-14 起）
- 证据库：`/workspace/state/lesson-week.sqlite3`（由 `task/run_resolution.sh` 全新构建，与演示库 `state/demo.sqlite3` 隔离）
- 完整命令与输出：`task/transcript.log`（26 步）；终态断言：`task/verify_run.py` 输出 `verified: true`（transcript 第 25 步）
- 仓库自带 75 个 `unittest` 全部通过；未改动 `service/`、`tests/` 任何文件。

## 一、结论（对应提问的三件事）

### 1. 选哪条口径：本周课单按档案组口径执行；课程组口径留作下周重签的承接依据

两套口径不是简单二选一，而是**分层适用**：

- **本周这张课单的效力与引用，采用档案组口径**：换号即原课单作废、须凭现行新号重签。重签只能排到 W51，课前流程无法闭合；因此 2026-12-08 的课单**既不能继续引用旧号，也不能在新号尚未签单时把换号片段列为正式主示范**。
- **课程组"同内容新号承接原课"的规则予以采纳为内容认定规则，但延后到下周重签时生效**：系统已严格证明新号与旧号是同一内容（见第二节指纹），所以 W51 的重签是"新号承接原课"而非重新立项，教学连续性不断。它不能被用来绕过档案的作废重签要求、在本周直接续用旧课单。

裁决理由：①时间硬约束（明早开课 vs 重签下周）；②引用完整性硬约束——课单只能引用当前发布头中可解析的有效编号，旧号在 v2 头已撤下；③题设规定的系统规则——失效编号无法回查时课单拒绝继续引用，同一请求重试不得新增课单（本次已实测，见第四节）；④题设已明确本周只能改练另一条已核片段且练习不能缺，故合规出路是换片段而不是抢跑未签的承接。

### 2. 承接结果

| 对象 | 处置结果 | 落点 |
| --- | --- | --- |
| 原课单（引用旧号 `neutral-turn` 的东区问候变体示范课） | 登记**作废**，状态 `voided_pending_resign`；本周不再以旧号引用、不生成"本周继续有效"的承接单 | 课单台账 `lesson-sheet-ledger.json` 中 `LS-2026W50-EAST-01.voided_original_sheet` |
| 旧号 `neutral-turn` | 当前头 v2 已撤下（`withdrawn`）；在不可变历史 v1 中仍可回查，供档案核对与重签溯源 | transcript 步骤 8/9/12/13；lineage `history_versions=[1]` |
| 更正后新号（本次按更正单入账为 `east-greeting-neutral-02`；题面未给字面新号，运行中以此占位） | 与旧号内容逐字段同一（规范化 payload SHA-256 相同），v2 现行有效、东区中性查询满分命中；列入 **W51 重签队列**，重签课单以新号**承接原课** | transcript 步骤 7/10/11/13；台账 `deferred_resign`（slot_week=2026-W51） |
| 本周（2026-12-08 早）课单 | 已签发 **`LS-2026W50-EAST-01`**，改挂另一条已核片段 `side-turn`；同一请求重试只回执原单，台账仅 1 张课单 | `lesson-sheet-ledger.json`；transcript 步骤 20–23、25 |

### 3. 学生这周练什么

练台账中**另一条已核片段 `side-turn`**（`fixtures/campus-gloss-clips.json` 中除被换号的东区片段外，唯一已受理、已发布、可精确定位的片段）：

- 词形标签：`greeting variation`（问候变体）
- 手形 `flat`；位置 `side`；动作序 `up → down`（2 拍，对齐代价 0）
- 校区变体：`west-campus`；片卷：`west-reference-4`；时码：`1160–2870 ms`（时长 1710 ms，通过 100–30000 ms 校验）
- 系统定位结果：`outcome=practice_segment_located`，`match_ids=["side-turn"]`，`score=12`（transcript 步骤 5）

教学提示：这是同一词形的**西校区变体**，与原东区示范（`east-campus` / `neutral` / `outward→twist→hold` / `beginner-sheet-3` 1160–2870）在位置和动作序上不同，辅导员开练前应说明差异，本周仍达成"问候变体"这一练习目标，练习不缺项。

**不能顶替的候选**：`bad-timecode` 虽与东区原示范同标签、同手形/位置/动作，但 `start_ms=1160 > end_ms=100`，时码不满足 100–30000 ms 时长约束，导入时被隔离进 quarantine（`segment must last 100–30000 ms`，accepted=2/rejected=1，transcript 步骤 1、26），不是"已核片段"。

## 二、事实核验（服务实跑证据）

1. 首版台账导入与发布：`stage-gloss-clips fixtures/campus-gloss-clips.json` → `accepted=2, rejected=1`（步骤 1）；`publish-gloss-index` → **version 1**，inserted=2（步骤 2）。
2. 旧号即东区已确认示范：东区中性查询返回 `match_ids=["neutral-turn"]`、`score=12`、`movement_cost=0`、`outcome=practice_segment_located`（步骤 3）；其内容为 `flat/neutral/[outward,twist,hold]`、`east-campus`、`beginner-sheet-3`、1160–2870。
3. 更正包按来源更正做两个增量：`neutral-turn` 执行 `withdraw`，新号 `east-greeting-neutral-02` 以**完全相同的内容字段** put（`task/inputs/correction-renumber.json`）；发布 → **version 2**，`changes={inserted:1, withdrawn:1}`（步骤 6–7）。
4. 版本差异：`compare-publications previous=1 version=2` → `[{inserted: east-greeting-neutral-02}, {withdrawn: neutral-turn}]`（步骤 8）。
5. 当前头 v2 记录为新号 + `side-turn`，旧号不在头（步骤 10）；历史 v1 仍完整保留 `neutral-turn`（步骤 9）。
6. 换号后同一查询：`match_ids=["east-greeting-neutral-02"]`，同样 `score=12 / movement_cost=0 / practice_segment_located`，version=2（步骤 11）。
7. 原查询案例 `east-demo-neutral-original` 回放：`original_release_view`（v1）命中 `neutral-turn`，`live`（v2）命中新号，`result_changed=true`、`removed_matches=["neutral-turn"]`、`new_matches=["east-greeting-neutral-02"]`（步骤 12）——旧号可回查、内容连续性由检索签名延续。
8. **内容同一性的硬证据**：旧号 v1 存储 payload 与新号 v2 存储 payload 的 SHA-256 均为
   `70abc4f31b2e9bd54a51337b3939bd309ca673f9637d2552a0936bb07f40eadd`，
   `lesson_desk.py lineage` 输出 `content_payload_identical: true`（步骤 13）。即动作序列、标签、时码、校区、手形、位置、片卷、用途在系统规范化后逐字节相同。

## 三、两条系统规则的执行证据

课单能力由任务侧操作员台账 `task/lesson_desk.py` 在服务证据库之上实现（服务包本身未改动；其事务/回执契约与该闸一致）。

1. **失效编号无法回查时，课单拒绝继续引用**
   - 引用旧号 `neutral-turn` 的续单请求（课程组捷径，`requests/sheet-continue-old.json`）：签发闸判定该号在当前头 v2 缺失、仅存于历史 [1]，返回退出码 2 与 `{"error":{"code":"stale_clip_reference", ...}}`，明确要求作废原单并按现行编号重签；**不写课单、不写收据**（步骤 16）；原样重试得到同一拒绝（步骤 17）。
   - 引用任何版本都不存在的编号 `east-legacy-demo-000`（`requests/sheet-dead-unresolvable.json`）：返回 `unresolvable_clip_reference`（消息含"失效编号无法回查；课单拒绝继续引用"），两次尝试均拒绝（步骤 18–19）。
   - 服务原生层同一约束：对无任何发布记录的编号执行 `flag-evidence` 返回 HTTP/CLI 级 404 `record_unknown: There is no published evidence with this identifier`，事务回滚、`service_audit` 不留行（步骤 14；`verify_run.py` 显式断言失败动作无审计行）。
   - 区分说明：本场景旧号在不可变 v1 中**可回查**（平台设计保证撤下后仍可重放），所以它触发的是"头版本不可引用 → 走作废重签"的 `stale_clip_reference`；只有彻底无迹可查的编号才触发 `unresolvable_clip_reference` 硬拒绝。两条路径都阻止课单继续引用失效号。
2. **同一请求重试不新增课单**
   - 合规本周课单请求 `LSREQ-20261208-AM-EAST-BACKUP`（引用 `side-turn`）首次签发 `LS-2026W50-EAST-01`，`replayed=false`（步骤 20）；
   - 同一 request_id + 同一报文重试：返回同一课单，`replayed=true`，`sheet_id` 不变（步骤 21）；
   - 同一 request_id 换报文（`sheet-this-week-backup-conflict.json`）：拒绝 `request_conflict`（步骤 22）；
   - 终态计数 `{"sheets": 1, "receipts": 1, "sheet_ids": ["LS-2026W50-EAST-01"]}`（步骤 23）；`verify_run.py` 断言全部通过（步骤 25，`verified: true`）。

## 四、复现方式与产物

```sh
cd /workspace
bash task/run_resolution.sh        # 重建 state/lesson-week.sqlite3 与 task/lesson-sheet-ledger.json，输出 task/transcript.log
python3 task/verify_run.py --db state/lesson-week.sqlite3 --ledger task/lesson-sheet-ledger.json
python3 -m unittest                 # 仓库回归：75 tests OK
```

产物清单（均在容器 `/workspace` 内；`state/` 被 `.gitignore` 忽略，`task/` 为新增证据目录，未提交 git）：

```text
task/
  RESOLUTION.md                         本结论
  run_resolution.sh                     26 步一键复现脚本
  lesson_desk.py                       课单签发闸：头引用校验/全历史回查区分/request_id 幂等
  verify_run.py                        终态机器断言（verified: true）
  transcript.log                        全部命令、JSON 响应与退出码
  lesson-sheet-ledger.json              课单台账：1 张已签发课单 + 1 条成功回执
  inputs/
    correction-renumber.json            来源更正包（撤旧号 + 新号同内容）
    locate-east-neutral.json            东区原示范检索
    locate-backup-side.json             备选已核片段检索
    capture-original-case.json          v1 原查询案例（供回放）
  requests/
    sheet-continue-old.json             引用旧号的承接请求（被拒）
    sheet-dead-unresolvable.json        引用彻底失效号（被拒）
    sheet-this-week-backup.json         本周合规课单（签发，重试幂等）
    sheet-this-week-backup-conflict.json 同 request_id 换体（409 冲突）
state/
  lesson-week.sqlite3                    本次任务证据库（v1→v2）
  demo.sqlite3                          仓库自带 demo 的运行库（先前验证用）
```

## 五、交接与后续动作

- **档案组**：凭本结论与步骤 8/13 凭证，将原课单按 `neutral-turn` 登记作废；W51（2026-12-14 起）用新号 `east-greeting-neutral-02` 重签，重签完成后把 `LS-2026W50-EAST-01.voided_original_sheet.status` 推进为 `re-signed`。
- **课程组/讲师**：2026-12-08 早按 `LS-2026W50-EAST-01` 带练 `side-turn`（西校区变体，`west-reference-4` 1160–2870，flat/side/up→down），开练前说明与东区原示范的变体差异；W51 重签课恢复 `east-greeting-neutral-02` 的东区 `beginner-sheet-3` 片段。
- **系统值班**：课单/排课接口应把 `lesson_desk.py` 的两条规则产品化——签发前对照当前发布头校验引用编号（历史可查但头已撤的，引导走重签；任何版本不可查的，结构化拒绝并回滚）；以 request_id + 报文摘要做幂等回执，重试返回原单、换体返回 409，确保重试不新增课单。
