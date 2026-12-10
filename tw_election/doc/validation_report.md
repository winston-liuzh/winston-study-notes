# 数据校验报告

生成时间: 2026-12-10 20:40:46  
数据库: `db/tw_election.db`  
覆盖年份: 0–2026

## 规模

| 表 | 行数 |
|---|---|
| dim_election | 70 |
| dim_race | 189 |
| dim_candidate | 94,968 |
| dim_area | 140,806 |
| fact_votes | 10,288,272 |
| fact_profile | 1,397,970 |

## 校验结果

| 校验项 | 通过 | 失败 |
|---|---|---|
| L1 层级加总一致 | 34 | 0 |
| L2 得票合计=有效票 | 174 | 3 |
| L3 票据守恒/投票率 | 792 | 5 |

冲突总数: **8**，明细见 `data_conflicts`。

## 前 20 条冲突

| race_id | 校验项 | 级别 | 详情 |
|---|---|---|---|
| voteData/1998直轄市議員::區域 | L2_得票与有效票 | high | level=village votes=2235418 valid=2256436 diff=-21018 |
| voteData/1998縣市議員::區域 | L2_得票与有效票 | high | level=district votes=7129550 valid=7156011 diff=-26461 |
| voteData/2010鄉鎮市民代表 | L2_得票与有效票 | high | level=district votes=3486340 valid=3485328 diff=1012 |
| voteData/2002縣市議員::區域 | L3_票数守恒 | high | level=district valid+invalid=6992079 total=6981393 |
| voteData/2004   11任總統 | L3_票数守恒 | high | level=village valid+invalid=13251735 total=13253058 |
| voteData/20091205-縣市長縣市議員及鄉鎮長::鄉鎮市長 | L3_票数守恒 | high | level=village valid+invalid=3993620 total=3993752 |
| voteData/2010村里長 | L3_票数守恒 | high | level=district valid+invalid=3878579 total=4494167 |
| voteData/立委補選::雲林縣2 | L3_票数守恒 | high | level=village valid+invalid=127483 total=85972 |