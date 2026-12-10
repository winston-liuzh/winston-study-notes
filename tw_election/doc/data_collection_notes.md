# 数据拉取笔记

记录台湾选举数据的来源、路径规律、处理流程与已知坑，便于以后复现和更新。

---

## 1. 两个数据源

### A. 官方批量包（1994–2024，含投开票所）

| 项 | 内容 |
|---|---|
| 索引文件 | `https://data.cec.gov.tw/選舉資料庫/voteData.csv`（内含压缩包链接与更新日期） |
| 数据包 | `https://data.cec.gov.tw/選舉資料庫/votedata.zip`，约 105 MB |
| 元数据 | `https://data.gov.tw/api/v2/rest/dataset/13119` |
| 当前状态 | Last-Modified 2026-01-26，**不含 2026-11-28 选举** |

- 包内 1137 个条目，按 `voteData/<届次>/<类别>/` 分目录，每类 5 个文件：
  - `elbase.csv` 行政区代码→名称
  - `elcand.csv` 候选人（性别/政党/年龄/学历/现任/当选）
  - `elctks.csv` 得票（全国→县市→选区→乡镇→村里→投开票所各层）
  - `elprof.csv` 概况（有效票/无效票/投票数/选举人数/人口/投票率）
  - `elpaty.csv` 政党代码
- 字段定义见 `doc/format_spec.txt`（从包内 `選舉資料庫格式.odt` 抽取）。
- 另有 `立委補選(2019年後)`、`鄉鎮市長及議員補選(2023年後)` 用宽表格式（`cand.csv` + `prof.csv`），字段不同、已单独适配。
- `2018_2021公投_2022修憲複決` 为公投格式（`rfarea/rfprof/rftckt`），**未纳入主库**。

### B. 互动资料库（db.cec.gov.tw，含 2026）

站点是 Nuxt SPA，数据以静态 JSON 提供。路径规律（已实测）：

```
主题配置  /static/elections/configs/ELC_subjects.json
选举清单  /static/elections/list/ELC_{subject}.json
数据文件  /static/elections/data/{tickets|profiles|areas}/ELC/{subject}/{legis}/{themeId}/{level}/{codes}.json
```

- `codes` 为 5 段行政代码拼接：`prv(2)_city(3)_area(2)_dept(3)_li(4)`，全国层用 `00_000_00_000_0000`
- `level`：`C`=县市层，`D`=乡镇/选区层（`L` 村里、`T` 投开票所目前未开放，实测 404）
- `subject` 代码：`C1` 直辖市长、`C2` 县市长、`T1` 直辖市议员、`T2` 县市议员、`D2` 乡镇市长、`D1` 原住民区长、`R2` 乡镇市民代表、`R1` 区民代表、`V0` 村里长；`L0` 立委、`P0` 总统（2026 尚无）
- `themeId` 不固定（如 2026 直辖市长为 `30c6d409ffd4adbb8c006ce93b1527a1`），**必须从 `list/ELC_{subject}.json` 里按 `session=115` 取**，不要硬编码
- `tickets` 行内已含候选人属性：`cand_id/cand_name/cand_sex/cand_birthyear/cand_edu/party_code/party_name/is_current/is_victor`
- `profiles` 行含：`valid_ticket/invalid_ticket/vote_ticket/votable_population/population/cand_num/elected_num` 及三个比率

**网络注意**：本机走系统代理 `127.0.0.1:7890`。`curl` 必须显式 `--proxy http://127.0.0.1:7890`；PowerShell 的 `Invoke-WebRequest` 会自动走系统代理。

---

## 2. 处理流程

### 批量包（历史数据）

```powershell
# 1. 下载（索引里的链接）
curl.exe -L --proxy http://127.0.0.1:7890 -o raw/cec_bulk/votedata.zip "https://data.cec.gov.tw/%E9%81%B8%E8%88%89%E8%B3%87%E6%96%99%E5%BA%AB/votedata.zip"
# 2. 解包（文件名是 Big5，需 cp437→cp950 还原）
python scripts/extract_zip.py
# 3. 入库
python scripts/build_db.py --rebuild
# 4. 校验
python scripts/validate.py
```

> `extract_zip.py`、`build_db.py` 目前从磁盘丢失，需重建（见第 5 节）。

### 2026 数据（互动资料库）

```powershell
python scripts/fetch_2026_full.py   # 拉 list → 逐主题拉 C 层 + 各县 D 层
python scripts/load_2026.py         # 写入 tw_election.db
python scripts/validate.py          # 校验
```

- 抓取只下钻到 `C`、`D` 两层：得票与候选人信息已完整，但没有村里/投开票所明细
- 入库约定：`race_id = 2026/{subject}/{legis}`，`election_id = 2026-115年地方公職人員選舉`
- 截至 2026-12-10：`R1`（区民代表）、`R2`（乡镇市民代表）、`V0`（村里长）只有概况、**没有候选人得票**，票数为空

---

## 3. 已踩过的坑

| 问题 | 表现 | 处理 |
|---|---|---|
| 文件名编码 | zip 内文件名乱码 | zipfile 默认按 cp437 解码，需 `encode('cp437').decode('cp950')` |
| Excel 撇号 | 代码变成 `'01`、`'000` | 读入时统一 `lstrip("'")` |
| 千分位 | `1,205` 被解析成 0 | 数值解析先去掉逗号 |
| 直轄市代码变迁 | 2002 年前台北市记 `01`、高雄市记 `02`；2010 后改户役政代码 `63`/`64` | 跨年分析必须走 `dim_area.first_year/last_year`，不能直接按代码拼 |
| 源数据整行重复 | 如 2002 直辖市议员某村票数正好 2 倍 | 入库后按全字段去重 |
| 重复目录 | `2008 12任總統` 与 `20080322-總統` 是同一场 | 作为两个 race 保留，汇总时注意 |
| 源数据不一致 | 8 处（1998 议员票数缺口、2010 村里长投票数字段异常等） | 记入 `data_conflicts`，分析时以有效票/官方投票率为准 |
| 公投格式 | `rfarea/rfprof/rftckt` 与候选人格式不同 | 暂未入库 |

---

## 4. 数据库与常用命令

- 库文件：`db/tw_election.db`（约 3.4 GB，189 个场次，得票 1029 万行）
- 结构查看：`python scripts/show_schema.py`（**该脚本也已丢失**）
- 校验报告：`doc/validation_report.md`
- 场次清单：`catalog/races.csv`

常用 SQL：

```sql
-- 某场选举县市级各候选人得票
SELECT c.name, c.party_name, SUM(v.votes) votes
FROM fact_votes v JOIN dim_candidate c
  ON c.race_id=v.race_id AND c.cand_area_key=v.cand_area_key AND c.seq=v.seq
WHERE v.race_id=? AND v.level='county'
GROUP BY c.name, c.party_name ORDER BY votes DESC;

-- 历年投票率
SELECT r.year, p.electors, p.total, p.r_turnout
FROM fact_profile p JOIN dim_race r ON r.race_id=p.race_id
WHERE p.level='county' AND p.county=? ORDER BY r.year;
```

---

## 5. 待办

1. **重建丢失脚本**：`extract_zip.py`、`build_db.py`、`show_schema.py`、`inspect_zip.py`、`probe_schema.py`，以及 `doc/README.md`
2. 官方 `votedata.zip` 更新后重跑批量流程，把 2026 补到村里/投开票所粒度
3. 补 2026 的代表、村里长得票（官方接口目前未发布）
4. 公投数据单独建表入库
