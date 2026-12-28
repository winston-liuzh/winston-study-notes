# -*- coding: utf-8 -*-
"""台湾选举百科（1994–2026）配置驱动静态数据导出脚本。

直接读取干净的原始数据源（raw/cec_bulk + raw/cec_2026），避开旧 tw_election.db 的
历史字段碰撞，并输出前端零后端所需的轻量分片 JSON 到：
  notes/election/tw-election-wiki/data/

扩展指南：
  1. 未来新增选举（如 2028 总统立委、2030 地方公职）：只需在 BULK_SPECS / API2026_SPECS
     （或新增对应 loader）中追加一行配置并重跑本脚本，前端无需改代码。
  2. 行政区改制/重划：在 REGIONS / REGION_ALIASES 中维护规范 geo_id 映射，
     成绩单保留当年历史地名，跨届趋势自动按 geo_id 衔接并标出改制年份。
"""
from __future__ import annotations

import csv
import io
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = ROOT.parent
BULK = ROOT / "raw" / "cec_bulk" / "votedata" / "votedata" / "votedata"
R26 = ROOT / "raw" / "cec_2026"
OUT_DIR = REPO_ROOT / "notes" / "election" / "tw-election-wiki" / "data"

# ============================================================================
# 1. 元数据与行政区改制规范表（前端动态消费，无需硬编码）
# ============================================================================
OFFICES = [
    {"id": "president",   "name": "總統副總統",         "short": "總統",   "desc": "全國直選總統副總統（含 22 縣市分縣得票拆解）", "has_sub": True},
    {"id": "leg_party",   "name": "立委不分區（政黨票）", "short": "政黨票", "desc": "2008 起單一選區兩票制之政黨票（含 22 縣市拆解）", "has_sub": True},
    {"id": "leg_area",    "name": "立法委員（區域/原民）", "short": "立委",   "desc": "1995–2024 區域立委、山地/平地原住民立委各選區成績", "has_sub": False},
    {"id": "mayor",       "name": "直轄市／縣市長",     "short": "縣市長", "desc": "1994–2026 全台各縣市首長選舉（含鄉鎮市區拆解）", "has_sub": True},
    {"id": "council",     "name": "直轄市／縣市議員",   "short": "議員",   "desc": "1994–2026 全台各縣市區域與原住民議員選區成績", "has_sub": False},
    {"id": "town",        "name": "鄉鎮市長／原民區長", "short": "鄉鎮長", "desc": "1998–2026 全台鄉鎮市長與直轄市原住民區長選舉", "has_sub": False},
    {"id": "historic",    "name": "歷史絕版選舉",       "short": "歷史",   "desc": "1994 台灣省長／省議員、1996 國大代表、2005 任務型國代", "has_sub": True},
    {"id": "by_election", "name": "補選／重行選舉",     "short": "補選",   "desc": "2009–2025 立委、縣市長、議員與鄉鎮長缺額補選（不混入正式趨勢）", "has_sub": False},
]

REGIONS = [
    {"id": "national",   "name": "全國",   "order": 0,  "reform_year": None, "reform_note": ""},
    {"id": "taipei",     "name": "台北市", "order": 1,  "reform_year": None, "reform_note": ""},
    {"id": "new_taipei", "name": "新北市", "order": 2,  "reform_year": 2010, "reform_note": "2010 年由「台北縣」改制升格為直轄市「新北市」"},
    {"id": "taoyuan",    "name": "桃園市", "order": 3,  "reform_year": 2014, "reform_note": "2014 年由「桃園縣」改制升格為直轄市「桃園市」"},
    {"id": "taichung",   "name": "台中市", "order": 4,  "reform_year": 2010, "reform_note": "2010 年由原「台中縣＋台中市」合併升格；2010 前趨勢線為原縣市合計"},
    {"id": "tainan",     "name": "台南市", "order": 5,  "reform_year": 2010, "reform_note": "2010 年由原「台南縣＋台南市」合併升格；2010 前趨勢線為原縣市合計"},
    {"id": "kaohsiung",  "name": "高雄市", "order": 6,  "reform_year": 2010, "reform_note": "2010 年由原「高雄縣＋高雄市」合併升格；2010 前趨勢線為原縣市合計"},
    {"id": "keelung",    "name": "基隆市", "order": 7,  "reform_year": None, "reform_note": ""},
    {"id": "hsinchu_c",  "name": "新竹市", "order": 8,  "reform_year": None, "reform_note": ""},
    {"id": "hsinchu",    "name": "新竹縣", "order": 9,  "reform_year": None, "reform_note": ""},
    {"id": "miaoli",     "name": "苗栗縣", "order": 10, "reform_year": None, "reform_note": ""},
    {"id": "changhua",   "name": "彰化縣", "order": 11, "reform_year": None, "reform_note": ""},
    {"id": "nantou",     "name": "南投縣", "order": 12, "reform_year": None, "reform_note": ""},
    {"id": "yunlin",     "name": "雲林縣", "order": 13, "reform_year": None, "reform_note": ""},
    {"id": "chiayi_c",   "name": "嘉義市", "order": 14, "reform_year": None, "reform_note": ""},
    {"id": "chiayi",     "name": "嘉義縣", "order": 15, "reform_year": None, "reform_note": ""},
    {"id": "pingtung",   "name": "屏東縣", "order": 16, "reform_year": None, "reform_note": ""},
    {"id": "yilan",      "name": "宜蘭縣", "order": 17, "reform_year": None, "reform_note": ""},
    {"id": "hualien",    "name": "花蓮縣", "order": 18, "reform_year": None, "reform_note": ""},
    {"id": "taitung",    "name": "台東縣", "order": 19, "reform_year": None, "reform_note": ""},
    {"id": "penghu",     "name": "澎湖縣", "order": 20, "reform_year": None, "reform_note": ""},
    {"id": "kinmen",     "name": "金門縣", "order": 21, "reform_year": None, "reform_note": ""},
    {"id": "lienchiang", "name": "連江縣", "order": 22, "reform_year": None, "reform_note": ""},
    {"id": "taiwan_prov","name": "台灣省", "order": 23, "reform_year": 1998, "reform_note": "1998 年精省後不再舉行省長與省議員選舉"},
]

REGION_NAME_TO_ID = {
    "全國": "national", "台灣省": "taiwan_prov", "臺灣省": "taiwan_prov",
    "台北市": "taipei", "臺北市": "taipei",
    "新北市": "new_taipei", "台北縣": "new_taipei", "臺北縣": "new_taipei",
    "桃園市": "taoyuan", "桃園縣": "taoyuan",
    "台中市": "taichung", "臺中市": "taichung", "台中縣": "taichung", "臺中縣": "taichung",
    "台南市": "tainan", "臺南市": "tainan", "台南縣": "tainan", "臺南縣": "tainan",
    "高雄市": "kaohsiung", "高雄縣": "kaohsiung",
    "基隆市": "keelung", "新竹市": "hsinchu_c", "新竹縣": "hsinchu",
    "苗栗縣": "miaoli", "彰化縣": "changhua", "南投縣": "nantou", "雲林縣": "yunlin",
    "嘉義市": "chiayi_c", "嘉義縣": "chiayi", "屏東縣": "pingtung", "宜蘭縣": "yilan",
    "花蓮縣": "hualien", "台東縣": "taitung", "臺東縣": "taitung",
    "澎湖縣": "penghu", "金門縣": "kinmen", "連江縣": "lienchiang",
}
REGION_MAP_NAME = {r["id"]: r["name"] for r in REGIONS}

# 趨勢圖主力政黨歸類（其餘併入 OTH）
MAJOR_PARTY_BUCKETS = {
    "中國國民黨": "KMT",
    "民主進步黨": "DPP",
    "台灣民眾黨": "TPP",
    "親民黨": "PFP",
    "新黨": "NP",
    "時代力量": "NPP",
    "台灣團結聯盟": "TSU",
    "無黨籍": "IND",
}


def norm_area_name(s: str) -> str:
    return (s or "").strip().replace("臺", "台")


def guess_geo_id(name: str) -> str:
    n = norm_area_name(name)
    if n in REGION_NAME_TO_ID:
        return REGION_NAME_TO_ID[n]
    for k, gid in REGION_NAME_TO_ID.items():
        kn = norm_area_name(k)
        if len(kn) >= 3 and kn in n:
            return gid
    return "national"


def norm_party(p: str) -> str:
    p = (p or "").strip()
    if p in ("", "無", "無黨籍及未經政黨推薦", "無黨籍"):
        return "無黨籍"
    return p.replace("臺灣", "台灣")


def party_bucket(p: str) -> str:
    return MAJOR_PARTY_BUCKETS.get(norm_party(p), "OTH")


def to_int(x) -> int:
    s = str(x or "").strip().replace(",", "").lstrip("'")
    try:
        return int(float(s)) if s else 0
    except ValueError:
        return 0


def to_float(x) -> float | None:
    s = str(x or "").strip().replace(",", "").replace("%", "").lstrip("'")
    try:
        return float(s) if s else None
    except ValueError:
        return None


def read_csv(path: Path):
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp950", "big5hkscs", "big5"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="replace")
    return [[c.strip().lstrip("'") for c in row] for row in csv.reader(io.StringIO(text)) if row]


def norm_seq(s: str) -> str:
    s = (s or "").strip().lstrip("'")
    return str(int(s)) if s.isdigit() else s


def find_el_files(d: Path) -> dict[str, Path]:
    """兼容標準 elbase.csv 與 2016 的 elbase_P1.csv / elbase_T1.csv 命名。"""
    files = {}
    for prefix in ("elbase", "elcand", "elctks", "elpaty", "elprof"):
        exact = d / f"{prefix}.csv"
        if exact.exists():
            files[prefix] = exact
        else:
            cands = sorted(p for p in d.glob(f"{prefix}_*.csv"))
            if cands:
                files[prefix] = cands[0]
    return files


# ============================================================================
# 2. 全量選舉配置清單（1994–2026）
#    granularity:
#      'national'     -> 全國單場（含縣市 sub_areas）
#      'county'       -> 按縣市各成一場（含鄉鎮市區 sub_areas）
#      'constituency' -> 按 (prov, city, area) 選區各成一場
#      'district'     -> 按 (prov, city, area, dept) 鄉鎮市區各成一場
#      'prov_gov'     -> 台灣省長（含各縣市 sub_areas）
# ============================================================================
BULK_SPECS = [
    # ── 總統副總統 (8 屆，跳過重複的 2008 12任總統) ──
    ("president", 1996, "1996 第9任總統副總統",  "voteData/9任總統",             "national", ""),
    ("president", 2000, "2000 第10任總統副總統", "voteData/2000年10任總統",       "national", ""),
    ("president", 2004, "2004 第11任總統副總統", "voteData/2004   11任總統",      "national", ""),
    ("president", 2008, "2008 第12任總統副總統", "voteData/20080322-總統",        "national", ""),
    ("president", 2012, "2012 第13任總統副總統", "voteData/20120114-總統及立委/總統", "national", ""),
    ("president", 2016, "2016 第14任總統副總統", "voteData/2016總統立委/總統",     "national", ""),
    ("president", 2020, "2020 第15任總統副總統", "voteData/2020總統立委/總統",     "national", ""),
    ("president", 2024, "2024 第16任總統副總統", "voteData/2024總統立委/總統",     "national", ""),

    # ── 立委不分區政黨票 (5 屆) ──
    ("leg_party", 2008, "2008 第7屆不分區政黨票",  "voteData/2008立委/不分區政黨",            "national", "不分區"),
    ("leg_party", 2012, "2012 第8屆不分區政黨票",  "voteData/20120114-總統及立委/不分區政黨", "national", "不分區"),
    ("leg_party", 2016, "2016 第9屆不分區政黨票",  "voteData/2016總統立委/不分區政黨",        "national", "不分區"),
    ("leg_party", 2020, "2020 第10屆不分區政黨票", "voteData/2020總統立委/不分區政黨",        "national", "不分區"),
    ("leg_party", 2024, "2024 第11屆不分區政黨票", "voteData/2024總統立委/不分區政黨",        "national", "不分區"),

    # ── 立法委員：區域 + 山原 + 平原 (9 屆: 1995–2024) ──
    ("leg_area", 1995, "1995 第3屆立法委員", "voteData/3屆立委/區域", "constituency", "區域"),
    ("leg_area", 1995, "1995 第3屆立法委員", "voteData/3屆立委/山原", "national", "山地原住民"),
    ("leg_area", 1995, "1995 第3屆立法委員", "voteData/3屆立委/平原", "national", "平地原住民"),
    ("leg_area", 1998, "1998 第4屆立法委員", "voteData/4屆立委/區域", "constituency", "區域"),
    ("leg_area", 1998, "1998 第4屆立法委員", "voteData/4屆立委/山原", "national", "山地原住民"),
    ("leg_area", 1998, "1998 第4屆立法委員", "voteData/4屆立委/平原", "national", "平地原住民"),
    ("leg_area", 2001, "2001 第5屆立法委員", "voteData/5屆立委/區域", "constituency", "區域"),
    ("leg_area", 2001, "2001 第5屆立法委員", "voteData/5屆立委/山原", "national", "山地原住民"),
    ("leg_area", 2001, "2001 第5屆立法委員", "voteData/5屆立委/平原", "national", "平地原住民"),
    ("leg_area", 2004, "2004 第6屆立法委員", "voteData/2004第6屆立法委員/區域", "constituency", "區域"),
    ("leg_area", 2004, "2004 第6屆立法委員", "voteData/2004第6屆立法委員/山原", "national", "山地原住民"),
    ("leg_area", 2004, "2004 第6屆立法委員", "voteData/2004第6屆立法委員/平原", "national", "平地原住民"),
    ("leg_area", 2008, "2008 第7屆立法委員", "voteData/2008立委/區域", "constituency", "區域"),
    ("leg_area", 2008, "2008 第7屆立法委員", "voteData/2008立委/山原", "national", "山地原住民"),
    ("leg_area", 2008, "2008 第7屆立法委員", "voteData/2008立委/平原", "national", "平地原住民"),
    ("leg_area", 2012, "2012 第8屆立法委員", "voteData/20120114-總統及立委/區域立委", "constituency", "區域"),
    ("leg_area", 2012, "2012 第8屆立法委員", "voteData/20120114-總統及立委/山地立委", "national", "山地原住民"),
    ("leg_area", 2012, "2012 第8屆立法委員", "voteData/20120114-總統及立委/平地立委", "national", "平地原住民"),
    ("leg_area", 2016, "2016 第9屆立法委員", "voteData/2016總統立委/區域立委", "constituency", "區域"),
    ("leg_area", 2016, "2016 第9屆立法委員", "voteData/2016總統立委/山地立委", "national", "山地原住民"),
    ("leg_area", 2016, "2016 第9屆立法委員", "voteData/2016總統立委/平地立委", "national", "平地原住民"),
    ("leg_area", 2020, "2020 第10屆立法委員", "voteData/2020總統立委/區域立委", "constituency", "區域"),
    ("leg_area", 2020, "2020 第10屆立法委員", "voteData/2020總統立委/山地立委", "national", "山地原住民"),
    ("leg_area", 2020, "2020 第10屆立法委員", "voteData/2020總統立委/平地立委", "national", "平地原住民"),
    ("leg_area", 2024, "2024 第11屆立法委員", "voteData/2024總統立委/區域立委", "constituency", "區域"),
    ("leg_area", 2024, "2024 第11屆立法委員", "voteData/2024總統立委/山地立委", "national", "山地原住民"),
    ("leg_area", 2024, "2024 第11屆立法委員", "voteData/2024總統立委/平地立委", "national", "平地原住民"),

    # ── 直轄市長 & 縣市長 (1994–2022；2026 由 cec_2026 載入) ──
    ("mayor", 1994, "1994 直轄市長", "voteData/1994直轄市長", "county", "直轄市長"),
    ("mayor", 1997, "1997 縣市長",   "voteData/1997縣市長",   "county", "縣市長"),
    ("mayor", 1998, "1998 直轄市長", "voteData/1998直轄市長", "county", "直轄市長"),
    ("mayor", 2001, "2001 縣市長",   "voteData/2001縣市長",   "county", "縣市長"),
    ("mayor", 2002, "2002 直轄市長", "voteData/2002直轄市長", "county", "直轄市長"),
    ("mayor", 2005, "2005 縣市長",   "voteData/2005縣市長",   "county", "縣市長"),
    ("mayor", 2006, "2006 直轄市長", "voteData/2006直轄市長", "county", "直轄市長"),
    ("mayor", 2009, "2009 縣市長",   "voteData/20091205-縣市長縣市議員及鄉鎮長/縣市長", "county", "縣市長"),
    ("mayor", 2010, "2010 五都直轄市長", "voteData/20101127-五都市長議員及里長/市長", "county", "直轄市長"),
    ("mayor", 2014, "2014 縣市長／直轄市長", "voteData/2014-103年地方公職人員選舉/直轄市市長", "county", "直轄市長"),
    ("mayor", 2014, "2014 縣市長／直轄市長", "voteData/2014-103年地方公職人員選舉/縣市市長",   "county", "縣市長"),
    ("mayor", 2018, "2018 縣市長／直轄市長", "voteData/2018-107年地方公職人員選舉/直轄市市長", "county", "直轄市長"),
    ("mayor", 2018, "2018 縣市長／直轄市長", "voteData/2018-107年地方公職人員選舉/縣市市長",   "county", "縣市長"),
    ("mayor", 2022, "2022 縣市長／直轄市長", "voteData/2022-111年地方公職人員選舉/C1/prv",     "county", "直轄市長"),
    ("mayor", 2022, "2022 縣市長／直轄市長", "voteData/2022-111年地方公職人員選舉/C1/city",    "county", "縣市長"),

    # ── 直轄市議員 & 縣市議員 (1994–2022；2026 由 cec_2026 載入) ──
    ("council", 1994, "1994 直轄市議員", "voteData/1994直轄市議員/區域", "constituency", "區域"),
    ("council", 1994, "1994 直轄市議員", "voteData/1994直轄市議員/原住民", "constituency", "原住民"),
    ("council", 1998, "1998 縣市／直轄市議員", "voteData/1998直轄市議員/區域", "constituency", "區域"),
    ("council", 1998, "1998 縣市／直轄市議員", "voteData/1998直轄市議員/原住民", "constituency", "原住民"),
    ("council", 1998, "1998 縣市／直轄市議員", "voteData/1998縣市議員/區域", "constituency", "區域"),
    ("council", 1998, "1998 縣市／直轄市議員", "voteData/1998縣市議員/山原", "constituency", "山地原住民"),
    ("council", 1998, "1998 縣市／直轄市議員", "voteData/1998縣市議員/平原", "constituency", "平地原住民"),
    ("council", 2002, "2002 縣市／直轄市議員", "voteData/2002直轄市議員(區域)", "constituency", "區域"),
    ("council", 2002, "2002 縣市／直轄市議員", "voteData/2002直轄市議員(原住民)", "constituency", "原住民"),
    ("council", 2002, "2002 縣市／直轄市議員", "voteData/2002縣市議員/區域", "constituency", "區域"),
    ("council", 2002, "2002 縣市／直轄市議員", "voteData/2002縣市議員/山原", "constituency", "山地原住民"),
    ("council", 2002, "2002 縣市／直轄市議員", "voteData/2002縣市議員/平原", "constituency", "平地原住民"),
    ("council", 2005, "2005 縣市議員", "voteData/2005縣市議員/區域", "constituency", "區域"),
    ("council", 2005, "2005 縣市議員", "voteData/2005縣市議員/山原", "constituency", "山地原住民"),
    ("council", 2005, "2005 縣市議員", "voteData/2005縣市議員/平原", "constituency", "平地原住民"),
    ("council", 2006, "2006 直轄市議員", "voteData/2006直轄市議員(區域)", "constituency", "區域"),
    ("council", 2006, "2006 直轄市議員", "voteData/2006直轄市議員(原住民)", "constituency", "原住民"),
    ("council", 2009, "2009 縣市議員", "voteData/20091205-縣市長縣市議員及鄉鎮長/區域議員", "constituency", "區域"),
    ("council", 2009, "2009 縣市議員", "voteData/20091205-縣市長縣市議員及鄉鎮長/山地議員", "constituency", "山地原住民"),
    ("council", 2009, "2009 縣市議員", "voteData/20091205-縣市長縣市議員及鄉鎮長/平地議員", "constituency", "平地原住民"),
    ("council", 2010, "2010 五都直轄市議員", "voteData/20101127-五都市長議員及里長/區域議員", "constituency", "區域"),
    ("council", 2010, "2010 五都直轄市議員", "voteData/20101127-五都市長議員及里長/山地議員", "constituency", "山地原住民"),
    ("council", 2010, "2010 五都直轄市議員", "voteData/20101127-五都市長議員及里長/平地議員", "constituency", "平地原住民"),
    ("council", 2014, "2014 縣市／直轄市議員", "voteData/2014-103年地方公職人員選舉/直轄市區域議員", "constituency", "區域"),
    ("council", 2014, "2014 縣市／直轄市議員", "voteData/2014-103年地方公職人員選舉/直轄市山原議員", "constituency", "山地原住民"),
    ("council", 2014, "2014 縣市／直轄市議員", "voteData/2014-103年地方公職人員選舉/直轄市平原議員", "constituency", "平地原住民"),
    ("council", 2014, "2014 縣市／直轄市議員", "voteData/2014-103年地方公職人員選舉/縣市區域議員",   "constituency", "區域"),
    ("council", 2014, "2014 縣市／直轄市議員", "voteData/2014-103年地方公職人員選舉/縣市山原議員",   "constituency", "山地原住民"),
    ("council", 2014, "2014 縣市／直轄市議員", "voteData/2014-103年地方公職人員選舉/縣市平原議員",   "constituency", "平地原住民"),
    ("council", 2018, "2018 縣市／直轄市議員", "voteData/2018-107年地方公職人員選舉/直轄市區域議員", "constituency", "區域"),
    ("council", 2018, "2018 縣市／直轄市議員", "voteData/2018-107年地方公職人員選舉/直轄市山原議員", "constituency", "山地原住民"),
    ("council", 2018, "2018 縣市／直轄市議員", "voteData/2018-107年地方公職人員選舉/直轄市平原議員", "constituency", "平地原住民"),
    ("council", 2018, "2018 縣市／直轄市議員", "voteData/2018-107年地方公職人員選舉/縣市區域議員",   "constituency", "區域"),
    ("council", 2018, "2018 縣市／直轄市議員", "voteData/2018-107年地方公職人員選舉/縣市山原議員",   "constituency", "山地原住民"),
    ("council", 2018, "2018 縣市／直轄市議員", "voteData/2018-107年地方公職人員選舉/縣市平原議員",   "constituency", "平地原住民"),
    ("council", 2022, "2022 縣市／直轄市議員", "voteData/2022-111年地方公職人員選舉/T1/prv",  "constituency", "區域"),
    ("council", 2022, "2022 縣市／直轄市議員", "voteData/2022-111年地方公職人員選舉/T2/prv",  "constituency", "平地原住民"),
    ("council", 2022, "2022 縣市／直轄市議員", "voteData/2022-111年地方公職人員選舉/T3/prv",  "constituency", "山地原住民"),
    ("council", 2022, "2022 縣市／直轄市議員", "voteData/2022-111年地方公職人員選舉/T1/city", "constituency", "區域"),
    ("council", 2022, "2022 縣市／直轄市議員", "voteData/2022-111年地方公職人員選舉/T2/city", "constituency", "平地原住民"),
    ("council", 2022, "2022 縣市／直轄市議員", "voteData/2022-111年地方公職人員選舉/T3/city", "constituency", "山地原住民"),

    # ── 鄉鎮市長／直轄市原住民區長 (1998–2022；2026 由 cec_2026 載入) ──
    ("town", 1998, "1998 鄉鎮市長", "voteData/1998鄉鎮市長", "district", "鄉鎮市長"),
    ("town", 2002, "2002 鄉鎮市長", "voteData/2002鄉鎮市長選舉", "district", "鄉鎮市長"),
    ("town", 2005, "2005 鄉鎮市長", "voteData/2005鄉鎮市長", "district", "鄉鎮市長"),
    ("town", 2009, "2009 鄉鎮市長", "voteData/20091205-縣市長縣市議員及鄉鎮長/鄉鎮市長", "district", "鄉鎮市長"),
    ("town", 2014, "2014 鄉鎮市長／原民區長", "voteData/2014-103年地方公職人員選舉/縣市鄉鎮市長", "district", "鄉鎮市長"),
    ("town", 2014, "2014 鄉鎮市長／原民區長", "voteData/2014-103年地方公職人員選舉/直轄市區長",   "district", "原民區長"),
    ("town", 2018, "2018 鄉鎮市長／原民區長", "voteData/2018-107年地方公職人員選舉/縣市鄉鎮市長", "district", "鄉鎮市長"),
    ("town", 2018, "2018 鄉鎮市長／原民區長", "voteData/2018-107年地方公職人員選舉/直轄市區長",   "district", "原民區長"),
    ("town", 2022, "2022 鄉鎮市長／原民區長", "voteData/2022-111年地方公職人員選舉/D1", "district", "鄉鎮市長"),
    ("town", 2022, "2022 鄉鎮市長／原民區長", "voteData/2022-111年地方公職人員選舉/D2", "district", "原民區長"),

    # ── 歷史絕版選舉（省長、省議員、國大代表） ──
    ("historic", 1994, "1994 台灣省長與省議員", "voteData/1994台灣省長",       "prov_gov",     "省長"),
    ("historic", 1994, "1994 台灣省長與省議員", "voteData/1994台灣省議員/區域", "constituency", "省議員區域"),
    ("historic", 1994, "1994 台灣省長與省議員", "voteData/1994台灣省議員/山原", "constituency", "省議員山原"),
    ("historic", 1994, "1994 台灣省長與省議員", "voteData/1994台灣省議員/平原", "constituency", "省議員平原"),
    ("historic", 1994, "1994 台灣省長與省議員", "voteData/1994台灣省議員/平原2","constituency", "省議員平原2"),
    ("historic", 1996, "1996 第3屆國大代表",    "voteData/1996國大代表/區域",   "constituency", "國代區域"),
    ("historic", 1996, "1996 第3屆國大代表",    "voteData/1996國大代表/山原",   "national",     "國代山原"),
    ("historic", 1996, "1996 第3屆國大代表",    "voteData/1996國大代表/平原",   "national",     "國代平原"),
    ("historic", 2005, "2005 任務型國大代表",   "voteData/2005任務型國代",      "national",     "任務型國代"),
]

# 舊式 el* 立委補選精確年份表
UNDATED_BY_YEAR = {
    "台北市6": 2009, "雲林縣2": 2009, "南投縣1": 2009,
    "臺東縣": 2010, "嘉義縣2": 2010, "花蓮縣": 2010,
    "台南市4": 2011, "高雄市4": 2011, "台中市2": 2013,
}


# ============================================================================
# 3. 通用解析器 1：中選會標準 elbase / elcand / elctks / elprof 格式
# ============================================================================
def parse_el_dir(office: str, year: int, race_title: str, rel_dir: str, gran: str, scope: str):
    d = BULK / rel_dir
    if not d.exists():
        print(f"[WARN] Missing dir: {rel_dir}")
        return []
    files = find_el_files(d)
    if not all(k in files for k in ("elbase", "elcand", "elctks", "elpaty", "elprof")):
        print(f"[WARN] Incomplete el* in {rel_dir}: {list(files.keys())}")
        return []

    base_rows = read_csv(files["elbase"])
    cand_rows = read_csv(files["elcand"])
    tks_rows = read_csv(files["elctks"])
    prof_rows = read_csv(files["elprof"])
    party_map = {r[0]: norm_party(r[1]) for r in read_csv(files["elpaty"]) if len(r) >= 2}

    # Build area name lookups from elbase
    county_names = {}        # (prov, city) -> name
    area_names = {}          # (prov, city, area) -> name
    dept_names = {}          # (prov, city, dept) -> name
    area_depts = defaultdict(list)  # (prov, city, area) -> [dept_name, ...]

    for r in base_rows:
        if len(r) < 6:
            continue
        prov, city, area, dept, li, name = r[0], r[1], r[2], r[3], r[4], r[5]
        if li != "0000":
            continue
        if dept == "000":
            if area == "00":
                if (prov, city) != ("00", "000"):
                    county_names[(prov, city)] = name
            else:
                area_names[(prov, city, area)] = name
                # 1994 省議員等舊檔把縣市名放在 area=01、dept=000
                if (prov, city) not in county_names and (prov, city) != ("00", "000") and name.endswith(("縣", "市")):
                    county_names[(prov, city)] = name
        else:
            dept_names[(prov, city, dept)] = name
            if area != "00":
                if name not in area_depts[(prov, city, area)]:
                    area_depts[(prov, city, area)].append(name)

    def make_ckey(prov, city, area, dept):
        if gran in ("national", "prov_gov"):
            return ("ALL",)
        if gran == "county":
            return (prov, city)
        if gran == "constituency":
            return (prov, city, area)
        if gran == "district":
            return (prov, city, dept)
        return (prov, city, area)

    # Parse candidates grouped by contest key
    cands_by_c = defaultdict(dict)  # ckey -> {seq: meta}
    for r in cand_rows:
        if len(r) < 8:
            continue
        prov, city, area, dept, li, seq, name, pid = r[0], r[1], r[2], r[3], r[4], norm_seq(r[5]), r[6], r[7]
        ckey = make_ckey(prov, city, area, dept)
        gender_code = r[8] if len(r) > 8 else ""
        gender = "男" if gender_code == "1" else ("女" if gender_code == "2" else "")
        birth = r[9] if len(r) > 9 else ""
        age = to_int(r[10]) if len(r) > 10 else 0
        edu = r[12] if len(r) > 12 else ""
        inc = (r[13] == "Y") if len(r) > 13 else False
        el_flag = (r[14] in ("*", "!")) if len(r) > 14 else False
        is_mate = (r[15] == "Y") if len(r) > 15 else False
        party = party_map.get(pid, norm_party(pid))
        if office == "leg_party" or (office == "historic" and scope == "任務型國代"):
            party = norm_party(name)
        if seq in cands_by_c[ckey] and office == "president":
            existing = cands_by_c[ckey][seq]
            if is_mate or not existing.get("is_mate"):
                existing["mate"] = name
                existing["el_raw"] = existing["el_raw"] or el_flag
            else:
                # 副手先出現、總統後出現的極端情況
                mate_nm = existing["name"]
                cands_by_c[ckey][seq] = {
                    "seq": seq, "name": name, "mate": mate_nm, "party": party,
                    "gender": gender, "birth": birth, "age": age if age > 0 else None,
                    "edu": edu, "inc": inc, "el_raw": existing["el_raw"] or el_flag, "is_mate": False,
                }
        else:
            cands_by_c[ckey][seq] = {
                "seq": seq,
                "name": name,
                "mate": "",
                "party": party,
                "gender": gender,
                "birth": birth,
                "age": age if age > 0 else None,
                "edu": edu,
                "inc": inc,
                "el_raw": el_flag,
                "is_mate": is_mate,
            }

    # Parse profiles: aggregate rows & sub-area rows
    prof_by_c = {}
    sub_prof_by_c = defaultdict(dict)  # ckey -> {sub_key: profile_dict}
    sub_town_prof_by_c = defaultdict(dict)  # ckey -> {(prov, city, dept): profile_dict}
    for r in prof_rows:
        if len(r) < 10:
            continue
        prov, city, area, dept, li, tbox = r[0], r[1], r[2], r[3], r[4], r[5]
        if li != "0000" or tbox not in ("0", "0000", ""):
            continue
        seats_raw = 0
        if len(r) >= 17:
            v11, v12, v13, v14, v15, v16 = (to_int(r[i]) for i in range(11, 17))
            if v11 + v12 == v13 and v14 + v15 == v16 and (v13 > 0 or v16 > 0):
                seats_raw = v16  # 2022+ schema: M_cand, F_cand, Tot_cand, M_el, F_el, Tot_el
            else:
                seats_raw = v12  # 1994-2020 schema: Tot_cand, Tot_el, M_cand, F_cand, M_el, F_el
        elif len(r) > 12:
            seats_raw = to_int(r[12])
        rec = {
            "valid": to_int(r[6]),
            "invalid": to_int(r[7]),
            "total": to_int(r[8]),
            "electors": to_int(r[9]),
            "seats": seats_raw,
            "turnout": to_float(r[18]) if len(r) > 18 else None,
        }
        if rec["turnout"] is None and rec["electors"] > 0:
            rec["turnout"] = round(rec["total"] / rec["electors"] * 100, 2)

        if gran in ("national", "prov_gov"):
            if prov == "00" and city == "000" and dept == "000":
                prof_by_c[("ALL",)] = rec
            elif gran == "prov_gov" and prov == "10" and city == "000" and dept == "000":
                prof_by_c[("ALL",)] = rec
            elif dept == "000" and (prov, city) in county_names:
                # Avoid province-summary rows like (10, 000) when county rows exist
                if not (city == "000" and prov in ("10", "09")):
                    sub_prof_by_c[("ALL",)][(prov, city)] = rec
            elif dept != "000" and (prov, city, dept) in dept_names:
                sub_town_prof_by_c[("ALL",)][(prov, city, dept)] = rec
        elif gran == "county":
            if dept == "000" and area == "00" and (prov, city) in cands_by_c:
                prof_by_c[(prov, city)] = rec
            elif dept != "000" and (prov, city) in cands_by_c:
                sub_prof_by_c[(prov, city)][dept] = rec
        elif gran == "constituency":
            if dept == "000":
                if (prov, city, area) in cands_by_c:
                    prof_by_c[(prov, city, area)] = rec
                elif (prov, city, "00") in cands_by_c and (prov, city, "00") not in prof_by_c:
                    prof_by_c[(prov, city, "00")] = rec
            else:
                ck = (prov, city, area)
                if ck not in cands_by_c and (prov, city, "00") in cands_by_c:
                    ck = (prov, city, "00")
                if ck in cands_by_c:
                    sub_prof_by_c[ck][dept] = rec
        elif gran == "district":
            if dept != "000":
                ck = (prov, city, dept)
                if ck in cands_by_c:
                    prof_by_c[ck] = rec

    # Parse votes (deduplicating exact source rows if any)
    votes_by_c = defaultdict(lambda: defaultdict(int))       # ckey -> {seq: votes}
    sub_votes_by_c = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))  # ckey -> sub_key -> {seq: votes}
    sub_town_votes_by_c = defaultdict(lambda: defaultdict(lambda: defaultdict(int)))  # ckey -> (prov,city,dept) -> {seq: votes}
    # Fallback village/district sums if aggregate row missing
    fallback_votes = defaultdict(lambda: defaultdict(int))
    seen_agg = set()
    seen_sub = set()
    seen_town = set()

    for r in tks_rows:
        if len(r) < 8:
            continue
        prov, city, area, dept, li, tbox, seq = r[0], r[1], r[2], r[3], r[4], r[5], norm_seq(r[6])
        v = to_int(r[7])
        if li != "0000" or tbox not in ("0", "0000", ""):
            continue

        if gran in ("national", "prov_gov"):
            if (prov == "00" and city == "000" and dept == "000") or (gran == "prov_gov" and prov == "10" and city == "000" and dept == "000"):
                dk = ("ALL", prov, city, seq)
                if dk not in seen_agg:
                    seen_agg.add(dk)
                    votes_by_c[("ALL",)][seq] = v
            elif dept == "000" and (prov, city) in county_names and not (city == "000" and prov in ("10", "09")):
                dk = ("SUB", prov, city, seq)
                if dk not in seen_sub:
                    seen_sub.add(dk)
                    sub_votes_by_c[("ALL",)][(prov, city)][seq] = v
                    fallback_votes[("ALL",)][seq] += v
            elif dept != "000" and (prov, city, dept) in dept_names:
                dk = ("TOWN", prov, city, dept, seq)
                if dk not in seen_town:
                    seen_town.add(dk)
                    sub_town_votes_by_c[("ALL",)][(prov, city, dept)][seq] = v
        elif gran == "county":
            ck = (prov, city)
            if ck not in cands_by_c:
                continue
            if dept == "000" and area == "00":
                dk = (ck, seq)
                if dk not in seen_agg:
                    seen_agg.add(dk)
                    votes_by_c[ck][seq] = v
            elif dept != "000":
                dk = (ck, dept, seq)
                if dk not in seen_sub:
                    seen_sub.add(dk)
                    sub_votes_by_c[ck][dept][seq] = v
                    fallback_votes[ck][seq] += v
        elif gran == "constituency":
            ck = (prov, city, area)
            if ck not in cands_by_c and (prov, city, "00") in cands_by_c:
                ck = (prov, city, "00")
            if ck not in cands_by_c:
                continue
            if dept == "000":
                dk = (ck, seq)
                if dk not in seen_agg:
                    seen_agg.add(dk)
                    votes_by_c[ck][seq] = v
            else:
                dk = (ck, dept, seq)
                if dk not in seen_sub:
                    seen_sub.add(dk)
                    sub_votes_by_c[ck][dept][seq] = v
                    fallback_votes[ck][seq] += v
        elif gran == "district":
            if dept == "000":
                continue
            ck = (prov, city, dept)
            if ck not in cands_by_c:
                continue
            dk = (ck, seq)
            if dk not in seen_agg:
                seen_agg.add(dk)
                votes_by_c[ck][seq] = v

    # Assemble normalized contests
    contests = []
    for ckey, cmap in cands_by_c.items():
        vmap = votes_by_c.get(ckey) or fallback_votes.get(ckey) or {}
        if not vmap and gran in ("national", "prov_gov"):
            # sum sub_votes
            vmap = defaultdict(int)
            for sv in sub_votes_by_c[ckey].values():
                for sq, vv in sv.items():
                    vmap[sq] += vv

        prof = prof_by_c.get(ckey, {})
        if not prof and sub_prof_by_c.get(ckey):
            sp = sub_prof_by_c[ckey].values()
            tot_v = sum(x["valid"] for x in sp)
            tot_inv = sum(x["invalid"] for x in sp)
            tot_t = sum(x["total"] for x in sp)
            tot_e = sum(x["electors"] for x in sp)
            prof = {
                "valid": tot_v, "invalid": tot_inv, "total": tot_t, "electors": tot_e,
                "seats": 0, "turnout": round(tot_t / tot_e * 100, 2) if tot_e else None,
            }

        cand_total_votes = sum(vmap.get(s, 0) for s in cmap)
        valid_votes = prof.get("valid") or cand_total_votes
        if cand_total_votes == 0 and valid_votes == 0:
            continue

        # Determine elected status: fix 1994-2006 dirty/missing '*' flags using elprof seats
        seats = prof.get("seats") or 0
        raw_elected_count = sum(1 for m in cmap.values() if m["el_raw"])
        use_top_n = (year <= 2006 and seats > 0 and office in ("council", "leg_area", "mayor", "town", "historic")) or (raw_elected_count == 0 and seats > 0)
        ranked_seqs = sorted(cmap.keys(), key=lambda s: (-vmap.get(s, 0), to_int(s)))
        elected_seqs = set(ranked_seqs[:seats]) if use_top_n else {s for s, m in cmap.items() if m["el_raw"]}
        if not elected_seqs and office in ("president", "mayor", "town", "by_election") and ranked_seqs:
            elected_seqs = {ranked_seqs[0]}
            seats = 1
        if not use_top_n and elected_seqs:
            seats = len(elected_seqs)
        elif seats == 0:
            seats = len(elected_seqs)

        # Build readable area_raw + geo_id + contest_id
        if gran == "national":
            area_raw = "全國" + (f"（{scope}）" if scope and scope != "不分區" else "")
            geo_id = "national"
            cid = f"{office}_{year}_{scope or 'all'}"
        elif gran == "prov_gov":
            area_raw = "台灣省"
            geo_id = "taiwan_prov"
            cid = f"{office}_{year}_prov_gov"
        elif gran == "county":
            prov, city = ckey
            area_raw = county_names.get((prov, city), f"{prov}-{city}")
            geo_id = guess_geo_id(area_raw)
            cid = f"{office}_{year}_{prov}_{city}"
        elif gran == "constituency":
            prov, city, area = ckey
            cname = county_names.get((prov, city), "")
            aname = area_names.get((prov, city, area), "")
            dlist = area_depts.get((prov, city, area), [])
            if aname and aname != cname:
                lbl = f"{cname} {aname}".strip() if cname and not aname.startswith(cname) else aname
            else:
                anum = f"第{int(area):02d}選區" if area.isdigit() and int(area) > 0 else ""
                lbl = f"{cname} {anum}".strip()
            if scope and scope not in ("區域", "") and scope not in lbl:
                lbl = f"{lbl}（{scope}）"
            elif dlist and len(dlist) <= 4:
                lbl = f"{lbl}（{'、'.join(dlist)}）"
            area_raw = lbl or f"{prov}-{city}-{area}"
            geo_id = guess_geo_id(cname or area_raw)
            cid = f"{office}_{year}_{prov}_{city}_{area}_{scope or 'r'}"
        else:  # district
            prov, city, dept = ckey
            cname = county_names.get((prov, city), "")
            dname = dept_names.get((prov, city, dept), dept)
            area_raw = f"{cname} {dname}".strip()
            geo_id = guess_geo_id(cname or area_raw)
            cid = f"{office}_{year}_{prov}_{city}_{dept}"

        # Build candidate entries
        cand_entries = []
        denom = cand_total_votes or valid_votes or 1
        for s in ranked_seqs:
            m = cmap[s]
            v = vmap.get(s, 0)
            disp_name = f"{m['name']}／{m['mate']}" if m.get("mate") else m["name"]
            cand_entries.append({
                "seq": s,
                "name": disp_name,
                "main_name": m["name"],
                "mate": m.get("mate", ""),
                "party": m["party"],
                "votes": v,
                "pct": round(v / denom * 100, 2),
                "el": s in elected_seqs,
                "inc": m["inc"],
                "g": m["gender"],
                "age": m["age"],
                "birth": m["birth"],
                "edu": m["edu"],
            })

        # Sub-area breakdown (counties for national/prov_gov; townships for county/constituency)
        sub_areas = []
        if gran in ("national", "prov_gov", "county", "constituency") and sub_votes_by_c.get(ckey):
            for skey, svmap in sub_votes_by_c[ckey].items():
                stot = sum(svmap.values())
                if stot == 0:
                    continue
                sp = sub_prof_by_c[ckey].get(skey, {})
                sname = county_names.get(skey, str(skey)) if gran in ("national", "prov_gov") else dept_names.get((ckey[0], ckey[1], skey), str(skey))
                pbuck = defaultdict(int)
                ranked_sub = sorted(svmap.items(), key=lambda kv: -kv[1])
                top_s = ranked_sub[0]
                sec_s = ranked_sub[1] if len(ranked_sub) > 1 else None
                for sq, vv in svmap.items():
                    if sq in cmap:
                        pbuck[party_bucket(cmap[sq]["party"])] += vv
                top_pct = round(top_s[1] / stot * 100, 2)
                sec_pct = round(sec_s[1] / stot * 100, 2) if sec_s else 0.0
                sub_areas.append({
                    "name": sname,
                    "geo_id": guess_geo_id(sname) if gran in ("national", "prov_gov") else geo_id,
                    "valid": sp.get("valid") or stot,
                    "turnout": sp.get("turnout"),
                    "top_name": (f"{cmap[top_s[0]]['name']}／{cmap[top_s[0]]['mate']}" if cmap[top_s[0]].get("mate") else cmap[top_s[0]]["name"]) if top_s[0] in cmap else "?",
                    "top_party": cmap[top_s[0]]["party"] if top_s[0] in cmap else "無黨籍",
                    "top_pct": top_pct,
                    "margin": round(top_pct - sec_pct, 2),
                    "parties": {k: round(v / stot * 100, 2) for k, v in pbuck.items() if v > 0},
                })
            sub_areas.sort(key=lambda x: -x["valid"])

        # Per-county township drilldown for national / prov_gov races (e.g. 2024 總統 -> 桃園市 13 區)
        sub_towns = None
        if gran in ("national", "prov_gov") and sub_town_votes_by_c.get(ckey):
            st_map = defaultdict(list)
            for (t_prov, t_city, t_dept), tvmap in sub_town_votes_by_c[ckey].items():
                stot = sum(tvmap.values())
                if stot == 0:
                    continue
                cname_t = county_names.get((t_prov, t_city), "")
                tgid = guess_geo_id(cname_t)
                if tgid == "national":
                    continue
                tname = dept_names.get((t_prov, t_city, t_dept), t_dept)
                sp = sub_town_prof_by_c[ckey].get((t_prov, t_city, t_dept), {})
                pbuck = defaultdict(int)
                ranked_sub = sorted(tvmap.items(), key=lambda kv: -kv[1])
                top_s = ranked_sub[0]
                sec_s = ranked_sub[1] if len(ranked_sub) > 1 else None
                for sq, vv in tvmap.items():
                    if sq in cmap:
                        pbuck[party_bucket(cmap[sq]["party"])] += vv
                top_pct = round(top_s[1] / stot * 100, 2)
                sec_pct = round(sec_s[1] / stot * 100, 2) if sec_s else 0.0
                st_map[tgid].append({
                    "name": tname,
                    "geo_id": tgid,
                    "valid": sp.get("valid") or stot,
                    "turnout": sp.get("turnout"),
                    "top_name": (f"{cmap[top_s[0]]['name']}／{cmap[top_s[0]]['mate']}" if cmap[top_s[0]].get("mate") else cmap[top_s[0]]["name"]) if top_s[0] in cmap else "?",
                    "top_party": cmap[top_s[0]]["party"] if top_s[0] in cmap else "無黨籍",
                    "top_pct": top_pct,
                    "margin": round(top_pct - sec_pct, 2),
                    "parties": {k: round(v / stot * 100, 2) for k, v in pbuck.items() if v > 0},
                })
            if st_map:
                for tgid in st_map:
                    st_map[tgid].sort(key=lambda x: -x["valid"])
                sub_towns = dict(st_map)

        contests.append(finalize_contest(
            cid=cid, office=office, year=year, race_title=race_title,
            scope=scope, area_raw=area_raw, geo_id=geo_id,
            prof=prof, valid_fallback=cand_total_votes, seats=seats,
            candidates=cand_entries, sub_areas=sub_areas, sub_towns=sub_towns,
        ))
    return contests


# ============================================================================
# 4. 通用解析器 2：寬表補選格式 (cand.csv + prof.csv)
# ============================================================================
def parse_wide_by_election(d: Path, title_override: str = "", year_override: int | None = None, office_tag: str = "by_election"):
    cand_p, prof_p = d / "cand.csv", d / "prof.csv"
    if not (cand_p.exists() and prof_p.exists()):
        return None
    c_rows = read_csv(cand_p)
    p_rows = read_csv(prof_p)
    if len(c_rows) < 2 or len(p_rows) < 2:
        return None

    name = title_override or d.name
    m_yr = re.search(r"(20\d{2})", name)
    year = year_override or (int(m_yr.group(1)) if m_yr else 0)

    cands = []
    for r in c_rows[1:]:
        if len(r) < 3 or not r[0]:
            continue
        cands.append({"seq": r[0], "name": r[1], "party": norm_party(r[2])})

    hdr = p_rows[0]
    # Find candidate columns ("號次1", "號次2"...) and profile columns
    seq_cols = {}
    idx_valid = idx_invalid = idx_total = idx_electors = None
    for i, h in enumerate(hdr):
        hm = re.match(r"號次(\d+)", h)
        if hm:
            seq_cols[hm.group(1)] = i
        elif "有效票" in h:
            idx_valid = i
        elif "無效票" in h:
            idx_invalid = i
        elif "投票數C" in h or h.startswith("投票數"):
            idx_total = i
        elif "選舉人數" in h:
            idx_electors = i

    votes = defaultdict(int)
    valid = invalid = total = electors = 0
    sub_votes = defaultdict(lambda: defaultdict(int))
    sub_prof = defaultdict(lambda: {"valid": 0, "total": 0, "electors": 0})

    for r in p_rows[1:]:
        if not r or not any(r):
            continue
        # Skip summary rows if any
        if r[0] in ("總計", "合計"):
            continue
        dist = r[0]
        for sq, ci in seq_cols.items():
            if ci < len(r):
                v = to_int(r[ci])
                votes[sq] += v
                sub_votes[dist][sq] += v
        if idx_valid is not None and idx_valid < len(r):
            vv = to_int(r[idx_valid]); valid += vv; sub_prof[dist]["valid"] += vv
        if idx_invalid is not None and idx_invalid < len(r):
            invalid += to_int(r[idx_invalid])
        if idx_total is not None and idx_total < len(r):
            tt = to_int(r[idx_total]); total += tt; sub_prof[dist]["total"] += tt
        if idx_electors is not None and idx_electors < len(r):
            ee = to_int(r[idx_electors]); electors += ee; sub_prof[dist]["electors"] += ee

    tot_v = sum(votes.values()) or valid or 1
    cands.sort(key=lambda c: -votes.get(c["seq"], 0))
    cand_entries = []
    for i, c in enumerate(cands):
        v = votes.get(c["seq"], 0)
        cand_entries.append({
            "seq": c["seq"], "name": c["name"], "party": c["party"],
            "votes": v, "pct": round(v / tot_v * 100, 2),
            "el": i == 0 and v > 0, "inc": False, "g": "", "age": None, "birth": "", "edu": "",
        })

    cmap = {c["seq"]: c for c in cands}
    sub_areas = []
    if len(sub_votes) >= 2:
        for dist, sv in sub_votes.items():
            st = sum(sv.values())
            if st == 0:
                continue
            sp = sub_prof[dist]
            ranked_sub = sorted(sv.items(), key=lambda kv: -kv[1])
            top_s = ranked_sub[0]
            sec_s = ranked_sub[1] if len(ranked_sub) > 1 else None
            pb = defaultdict(int)
            for sq, vv in sv.items():
                if sq in cmap:
                    pb[party_bucket(cmap[sq]["party"])] += vv
            top_pct = round(top_s[1] / st * 100, 2)
            sec_pct = round(sec_s[1] / st * 100, 2) if sec_s else 0.0
            sub_areas.append({
                "name": dist, "geo_id": guess_geo_id(name),
                "valid": sp["valid"] or st,
                "turnout": round(sp["total"] / sp["electors"] * 100, 2) if sp["electors"] else None,
                "top_name": cmap[top_s[0]]["name"], "top_party": cmap[top_s[0]]["party"],
                "top_pct": top_pct,
                "margin": round(top_pct - sec_pct, 2),
                "parties": {k: round(v / st * 100, 2) for k, v in pb.items() if v > 0},
            })

    prof = {
        "valid": valid or tot_v, "invalid": invalid, "total": total or (valid + invalid),
        "electors": electors, "turnout": round(total / electors * 100, 2) if electors else None,
    }
    clean_area = re.sub(r"^20\d{2}年?_?", "", name).replace("缺額補選", "補選")
    return finalize_contest(
        cid=f"{office_tag}_{year}_{re.sub(r'[^0-9A-Za-z一-龥]', '', name)}",
        office=office_tag, year=year, race_title=f"{year} 補選／重行選舉",
        scope="補選", area_raw=clean_area, geo_id=guess_geo_id(name),
        prof=prof, valid_fallback=tot_v, seats=1,
        candidates=cand_entries, sub_areas=sub_areas,
    )


# ============================================================================
# 5. 通用解析器 3：2026 中選會互動資料庫 JSON (raw/cec_2026)
# ============================================================================
def parse_2026_all():
    if not R26.exists():
        return []

    def iter_json_rows(p: Path):
        data = json.loads(p.read_text(encoding="utf-8"))
        for v in data.values():
            yield from v

    # Collect county & district names from all areas.json files
    county_names = {}  # (prv, city) -> name
    dept_names = {}    # (prv, city, dept) -> name
    area_depts = defaultdict(list)  # (prv, city, area) -> [dept_name]
    for af in R26.rglob("*.areas.json"):
        for r in iter_json_rows(af):
            prv, city, area, dept, nm = r["prv_code"], r["city_code"], r["area_code"], r["dept_code"], r["area_name"]
            if dept == "000":
                county_names[(prv, city)] = nm
            else:
                dept_names[(prv, city, dept)] = nm
                if area != "00" and nm not in area_depts[(prv, city, area)]:
                    area_depts[(prv, city, area)].append(nm)

    contests = []

    # ── 5A. 2026 直轄市長 (C1/00) & 縣市長 (C2/00) ──
    for subj, scope in (("C1", "直轄市長"), ("C2", "縣市長")):
        cdir = R26 / subj / "00" / "C"
        ddir = R26 / subj / "00" / "D"
        tfile = cdir / "00_000_00_000_0000.tickets.json"
        pfile = cdir / "00_000_00_000_0000.profiles.json"
        if not tfile.exists():
            continue
        cands_by_c = defaultdict(list)
        for r in iter_json_rows(tfile):
            ck = (r["prv_code"], r["city_code"])
            cands_by_c[ck].append(r)
        prof_by_c = {}
        for r in iter_json_rows(pfile):
            prof_by_c[(r["prv_code"], r["city_code"])] = r

        # Sub-area (district/township) breakdown from D/
        sub_by_c = defaultdict(lambda: defaultdict(list))
        sub_prof_by_c = defaultdict(dict)
        if ddir.exists():
            for tf in ddir.glob("*.tickets.json"):
                for r in iter_json_rows(tf):
                    sub_by_c[(r["prv_code"], r["city_code"])][r["dept_code"]].append(r)
            for pf in ddir.glob("*.profiles.json"):
                for r in iter_json_rows(pf):
                    sub_prof_by_c[(r["prv_code"], r["city_code"])][r["dept_code"]] = r

        for ck, rows in cands_by_c.items():
            cname = county_names.get(ck, f"{ck[0]}-{ck[1]}")
            pr = prof_by_c.get(ck, {})
            rows.sort(key=lambda r: -int(r["ticket_num"]))
            tot_v = sum(int(r["ticket_num"]) for r in rows) or 1
            cand_entries = []
            for r in rows:
                by = str(r.get("cand_birthyear") or "")
                age = (2026 - int(by)) if by.isdigit() and 1900 < int(by) < 2010 else None
                cand_entries.append({
                    "seq": str(r["cand_no"]), "name": r["cand_name"],
                    "party": norm_party(r.get("party_name") or ""),
                    "votes": int(r["ticket_num"]), "pct": round(int(r["ticket_num"]) / tot_v * 100, 2),
                    "el": r.get("is_victor") in ("*", "!", "Y", True),
                    "inc": r.get("is_current") in ("Y", True),
                    "g": "男" if str(r.get("cand_sex")) == "1" else ("女" if str(r.get("cand_sex")) == "2" else ""),
                    "age": age, "birth": by, "edu": r.get("cand_edu") or "",
                })
            sub_areas = []
            for dcode, drows in sub_by_c[ck].items():
                st = sum(int(x["ticket_num"]) for x in drows)
                if st == 0:
                    continue
                drows.sort(key=lambda x: -int(x["ticket_num"]))
                sp = sub_prof_by_c[ck].get(dcode, {})
                pb = defaultdict(int)
                for x in drows:
                    pb[party_bucket(x.get("party_name") or "")] += int(x["ticket_num"])
                top_pct = round(int(drows[0]["ticket_num"]) / st * 100, 2)
                sec_pct = round(int(drows[1]["ticket_num"]) / st * 100, 2) if len(drows) > 1 else 0.0
                sub_areas.append({
                    "name": dept_names.get((ck[0], ck[1], dcode), dcode),
                    "geo_id": guess_geo_id(cname),
                    "valid": int(sp.get("valid_ticket") or st),
                    "turnout": sp.get("vote_to_elect"),
                    "top_name": drows[0]["cand_name"], "top_party": norm_party(drows[0].get("party_name") or ""),
                    "top_pct": top_pct,
                    "margin": round(top_pct - sec_pct, 2),
                    "parties": {k: round(v / st * 100, 2) for k, v in pb.items() if v > 0},
                })
            sub_areas.sort(key=lambda x: -x["valid"])
            prof = {
                "valid": int(pr.get("valid_ticket") or tot_v),
                "invalid": int(pr.get("invalid_ticket") or 0),
                "total": int(pr.get("vote_ticket") or 0),
                "electors": int(pr.get("votable_population") or 0),
                "turnout": pr.get("vote_to_elect"),
            }
            contests.append(finalize_contest(
                cid=f"mayor_2026_{ck[0]}_{ck[1]}", office="mayor", year=2026,
                race_title="2026 縣市長／直轄市長", scope=scope,
                area_raw=cname, geo_id=guess_geo_id(cname),
                prof=prof, valid_fallback=tot_v, seats=1,
                candidates=cand_entries, sub_areas=sub_areas,
            ))

    # ── 5B. 2026 議員 (T1/T2 × T1/T2/T3) — 從 D/ 層按真實選區 (prv,city,area_code) 彙總 ──
    for subj, leg, scope in (
        ("T1", "T1", "區域"), ("T1", "T2", "平地原住民"), ("T1", "T3", "山地原住民"),
        ("T2", "T1", "區域"), ("T2", "T2", "平地原住民"), ("T2", "T3", "山地原住民"),
    ):
        ddir = R26 / subj / leg / "D"
        cdir = R26 / subj / leg / "C"
        if not ddir.exists():
            continue
        # Aggregate candidate votes across districts inside each (prv, city, area)
        cand_agg = defaultdict(dict)  # ak -> {cand_no: {meta + votes}}
        sub_cands_by_a = defaultdict(lambda: defaultdict(list))  # ak -> dept_code -> [rows]
        sub_prof_by_a = defaultdict(dict)  # ak -> dept_code -> prof row
        for tf in ddir.glob("*.tickets.json"):
            for r in iter_json_rows(tf):
                ak = (r["prv_code"], r["city_code"], r["area_code"])
                cno = norm_seq(str(r["cand_no"]))
                sub_cands_by_a[ak][r["dept_code"]].append(r)
                if cno not in cand_agg[ak]:
                    cand_agg[ak][cno] = {
                        "meta": r, "votes": 0,
                        "el": r.get("is_victor") in ("*", "!", "Y", True),
                    }
                cand_agg[ak][cno]["votes"] += int(r.get("ticket_num") or 0)
                if r.get("is_victor") in ("*", "!", "Y", True):
                    cand_agg[ak][cno]["el"] = True

        # Sum district profiles per constituency from D/
        prof_by_a = defaultdict(lambda: {"valid": 0, "invalid": 0, "total": 0, "electors": 0})
        for pf in ddir.glob("*.profiles.json"):
            for r in iter_json_rows(pf):
                ak = (r["prv_code"], r["city_code"], r["area_code"])
                sub_prof_by_a[ak][r["dept_code"]] = r
                prof_by_a[ak]["valid"] += int(r.get("valid_ticket") or 0)
                prof_by_a[ak]["invalid"] += int(r.get("invalid_ticket") or 0)
                prof_by_a[ak]["total"] += int(r.get("vote_ticket") or 0)
                prof_by_a[ak]["electors"] += int(r.get("votable_population") or 0)

        # Fallback county-level profile from C/ if D/ had no profile rows for single-area indigenous
        cprof_file = cdir / "00_000_00_000_0000.profiles.json"
        cprof_by_county = {}
        if cprof_file.exists():
            for r in iter_json_rows(cprof_file):
                cprof_by_county[(r["prv_code"], r["city_code"])] = {
                    "valid": int(r.get("valid_ticket") or 0),
                    "invalid": int(r.get("invalid_ticket") or 0),
                    "total": int(r.get("vote_ticket") or 0),
                    "electors": int(r.get("votable_population") or 0),
                    "turnout": r.get("vote_to_elect"),
                }

        for ak, cmap in cand_agg.items():
            prv, city, area = ak
            cname = county_names.get((prv, city), f"{prv}-{city}")
            rows_sorted = sorted(cmap.items(), key=lambda kv: (-kv[1]["votes"], to_int(kv[0])))
            tot_v = sum(x["votes"] for _, x in rows_sorted) or 1
            cand_entries = []
            for cno, info in rows_sorted:
                r = info["meta"]
                by = str(r.get("cand_birthyear") or "")
                age = (2026 - int(by)) if by.isdigit() and 1900 < int(by) < 2010 else None
                cand_entries.append({
                    "seq": cno, "name": r["cand_name"],
                    "party": norm_party(r.get("party_name") or ""),
                    "votes": info["votes"], "pct": round(info["votes"] / tot_v * 100, 2),
                    "el": info["el"],
                    "inc": r.get("is_current") in ("Y", True),
                    "g": "男" if str(r.get("cand_sex")) == "1" else ("女" if str(r.get("cand_sex")) == "2" else ""),
                    "age": age, "birth": by, "edu": r.get("cand_edu") or "",
                })
            anum = f"第{int(area):02d}選區" if area.isdigit() and int(area) > 0 else ""
            dlist = area_depts.get(ak, [])
            lbl = f"{cname} {anum}".strip()
            if scope != "區域":
                lbl = f"{lbl}（{scope}）"
            elif dlist and len(dlist) <= 4:
                lbl = f"{lbl}（{'、'.join(dlist)}）"
            pr = prof_by_a.get(ak, {})
            if not pr.get("electors") and (prv, city) in cprof_by_county and len([k for k in cand_agg if k[0] == prv and k[1] == city]) == 1:
                pr = dict(cprof_by_county[(prv, city)])
            if pr.get("electors") and pr.get("turnout") is None:
                pr["turnout"] = round(pr["total"] / pr["electors"] * 100, 2)
            seats = sum(1 for c in cand_entries if c["el"])
            sub_areas_c = []
            for dcode, drows in sub_cands_by_a[ak].items():
                st = sum(int(x.get("ticket_num") or 0) for x in drows)
                if st == 0:
                    continue
                drows_s = sorted(drows, key=lambda x: -int(x.get("ticket_num") or 0))
                sp = sub_prof_by_a[ak].get(dcode, {})
                pb = defaultdict(int)
                for x in drows_s:
                    pb[party_bucket(x.get("party_name") or "")] += int(x.get("ticket_num") or 0)
                top_pct = round(int(drows_s[0].get("ticket_num") or 0) / st * 100, 2)
                sec_pct = round(int(drows_s[1].get("ticket_num") or 0) / st * 100, 2) if len(drows_s) > 1 else 0.0
                sub_areas_c.append({
                    "name": dept_names.get((prv, city, dcode), dcode),
                    "geo_id": guess_geo_id(cname),
                    "valid": int(sp.get("valid_ticket") or st),
                    "turnout": sp.get("vote_to_elect"),
                    "top_name": drows_s[0]["cand_name"],
                    "top_party": norm_party(drows_s[0].get("party_name") or ""),
                    "top_pct": top_pct,
                    "margin": round(top_pct - sec_pct, 2),
                    "parties": {k: round(v / st * 100, 2) for k, v in pb.items() if v > 0},
                })
            sub_areas_c.sort(key=lambda x: -x["valid"])
            contests.append(finalize_contest(
                cid=f"council_2026_{prv}_{city}_{area}_{leg}", office="council", year=2026,
                race_title="2026 縣市／直轄市議員", scope=scope,
                area_raw=lbl, geo_id=guess_geo_id(cname),
                prof=pr, valid_fallback=tot_v, seats=seats,
                candidates=cand_entries, sub_areas=sub_areas_c,
            ))

    # ── 5C. 2026 鄉鎮市長 (D2/00/D) & 原民區長 (D1/00/D) ──
    for subj, scope in (("D2", "鄉鎮市長"), ("D1", "原民區長")):
        ddir = R26 / subj / "00" / "D"
        if not ddir.exists():
            continue
        cands_by_d = defaultdict(list)
        prof_by_d = {}
        for tf in ddir.glob("*.tickets.json"):
            for r in iter_json_rows(tf):
                cands_by_d[(r["prv_code"], r["city_code"], r["dept_code"])].append(r)
        for pf in ddir.glob("*.profiles.json"):
            for r in iter_json_rows(pf):
                prof_by_d[(r["prv_code"], r["city_code"], r["dept_code"])] = r
        for dk, rows in cands_by_d.items():
            prv, city, dept = dk
            cname = county_names.get((prv, city), f"{prv}-{city}")
            dname = dept_names.get(dk, dept)
            rows.sort(key=lambda r: -int(r["ticket_num"]))
            tot_v = sum(int(r["ticket_num"]) for r in rows) or 1
            cand_entries = []
            for r in rows:
                by = str(r.get("cand_birthyear") or "")
                age = (2026 - int(by)) if by.isdigit() and 1900 < int(by) < 2010 else None
                cand_entries.append({
                    "seq": str(r["cand_no"]), "name": r["cand_name"],
                    "party": norm_party(r.get("party_name") or ""),
                    "votes": int(r["ticket_num"]), "pct": round(int(r["ticket_num"]) / tot_v * 100, 2),
                    "el": r.get("is_victor") in ("*", "!", "Y", True),
                    "inc": r.get("is_current") in ("Y", True),
                    "g": "男" if str(r.get("cand_sex")) == "1" else ("女" if str(r.get("cand_sex")) == "2" else ""),
                    "age": age, "birth": by, "edu": r.get("cand_edu") or "",
                })
            pr = prof_by_d.get(dk, {})
            prof = {
                "valid": int(pr.get("valid_ticket") or tot_v),
                "invalid": int(pr.get("invalid_ticket") or 0),
                "total": int(pr.get("vote_ticket") or 0),
                "electors": int(pr.get("votable_population") or 0),
                "turnout": pr.get("vote_to_elect"),
            }
            contests.append(finalize_contest(
                cid=f"town_2026_{prv}_{city}_{dept}", office="town", year=2026,
                race_title="2026 鄉鎮市長／原民區長", scope=scope,
                area_raw=f"{cname} {dname}".strip(), geo_id=guess_geo_id(cname),
                prof=prof, valid_fallback=tot_v, seats=1,
                candidates=cand_entries, sub_areas=[],
            ))

    return contests


# ============================================================================
# 6. 單場成績單標準化（計算門檻、勝負差、政黨彙總）
# ============================================================================
def finalize_contest(cid, office, year, race_title, scope, area_raw, geo_id, prof, valid_fallback, seats, candidates, sub_areas, sub_towns=None):
    elected = [c for c in candidates if c["el"]]
    unelected = [c for c in candidates if not c["el"]]
    thresh_votes = elected[-1]["votes"] if elected else None
    thresh_pct = elected[-1]["pct"] if elected else None
    runner_up_votes = unelected[0]["votes"] if unelected else None
    runner_up_pct = unelected[0]["pct"] if unelected else None
    margin_votes = (thresh_votes - runner_up_votes) if (thresh_votes is not None and runner_up_votes is not None) else None
    margin_pct = round(thresh_pct - runner_up_pct, 2) if (thresh_pct is not None and runner_up_pct is not None) else None

    # Party summary inside this contest
    p_votes = defaultdict(int)
    p_seats = defaultdict(int)
    for c in candidates:
        p_votes[c["party"]] += c["votes"]
        if c["el"]:
            p_seats[c["party"]] += 1
    tot_v = sum(p_votes.values()) or valid_fallback or 1
    party_summary = sorted(
        [{"party": p, "votes": v, "pct": round(v / tot_v * 100, 2), "seats": p_seats[p]} for p, v in p_votes.items()],
        key=lambda x: -x["votes"]
    )

    res = {
        "cid": cid,
        "office": office,
        "year": year,
        "race_title": race_title,
        "scope": scope,
        "area_raw": area_raw,
        "geo_id": geo_id,
        "seats": seats,
        "n_cands": len(candidates),
        "uncontested": len(candidates) <= max(1, seats),
        "profile": {
            "electors": prof.get("electors") or 0,
            "total": prof.get("total") or 0,
            "valid": prof.get("valid") or valid_fallback or 0,
            "invalid": prof.get("invalid") or 0,
            "turnout": round(prof["turnout"], 2) if prof.get("turnout") is not None else None,
            "thresh_v": thresh_votes,
            "thresh_pct": thresh_pct,
            "margin_v": margin_votes,
            "margin_pct": margin_pct,
        },
        "party_summary": party_summary,
        "candidates": candidates,
        "sub_areas": sub_areas,
    }
    if sub_towns:
        res["sub_towns"] = sub_towns
    return res


# ============================================================================
# 7. 主流程：彙總全部場次 → 生成分片、總索引、人物庫、地區趨勢與全庫排行
# ============================================================================
def main():
    all_contests = []

    # A. Standard bulk specs (1994–2024)
    for office, year, rtitle, rel, gran, scope in BULK_SPECS:
        res = parse_el_dir(office, year, rtitle, rel, gran, scope)
        all_contests.extend(res)

    # B. Old el* 立委補選 (2009–2015)
    old_by_root = BULK / "voteData" / "立委補選"
    if old_by_root.exists():
        for sub in sorted(old_by_root.iterdir()):
            if not sub.is_dir():
                continue
            m = re.match(r"^(20\d{2})(.+)$", sub.name)
            if m:
                yr, nm = int(m.group(1)), m.group(2)
            else:
                yr, nm = UNDATED_BY_YEAR.get(sub.name, 0), sub.name
            if yr == 0:
                continue
            res = parse_el_dir("by_election", yr, f"{yr} 補選／重行選舉", f"voteData/立委補選/{sub.name}", "constituency", "立委補選")
            for c in res:
                c["area_raw"] = f"{nm} 立委補選"
                c["geo_id"] = guess_geo_id(nm)
                c["cid"] = f"by_election_{yr}_{sub.name}"
            all_contests.extend(res)

    # C. Wide-format by-elections (2019–2025) & 2022 嘉義市長重行
    chiayi_redo = BULK / "2022年_嘉義市長重行選舉"
    if chiayi_redo.exists():
        c = parse_wide_by_election(chiayi_redo, "2022 嘉義市長重行選舉", 2022, "mayor")
        if c:
            c["race_title"] = "2022 縣市長／直轄市長"
            c["scope"] = "縣市長（重行）"
            c["area_raw"] = "嘉義市"
            c["geo_id"] = "chiayi_c"
            all_contests.append(c)
    for folder in ("立委補選(2019年後)", "鄉鎮市長及議員補選(2023年後)"):
        froot = BULK / folder
        if froot.exists():
            for sub in sorted(froot.iterdir()):
                if sub.is_dir():
                    c = parse_wide_by_election(sub, office_tag="by_election")
                    if c:
                        all_contests.append(c)

    # D. 2026 cec_2026 JSON
    all_contests.extend(parse_2026_all())

    # Deduplicate by cid if any
    dedup = {}
    for c in all_contests:
        dedup[c["cid"]] = c
    all_contests = list(dedup.values())
    all_contests.sort(key=lambda c: (c["office"], -c["year"], c["geo_id"], c["area_raw"]))

    # Attach canonical unit_id onto leg_area / council / town contests for cross-year history
    for c in all_contests:
        uid = compute_contest_unit_id(c)
        if uid:
            c["unit_id"] = uid

    # ── Output shards: data/races/<office>_<year>.json ──
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    races_dir = OUT_DIR / "races"
    races_dir.mkdir(parents=True, exist_ok=True)
    for old_f in races_dir.glob("*.json"):
        old_f.unlink()

    shards_map = defaultdict(list)
    for c in all_contests:
        sid = f"{c['office']}_{c['year']}"
        shards_map[sid].append(c)

    shards_meta = []
    contests_idx = []
    for sid, clist in sorted(shards_map.items(), key=lambda kv: (kv[1][0]["office"], -kv[1][0]["year"])):
        fname = f"races/{sid}.json"
        (OUT_DIR / fname).write_text(json.dumps(clist, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        c0 = clist[0]
        shards_meta.append({
            "id": sid, "office": c0["office"], "year": c0["year"],
            "title": c0["race_title"], "n_contests": len(clist),
            "n_cands": sum(x["n_cands"] for x in clist), "file": fname,
        })
        for c in clist:
            top = c["candidates"][0] if c["candidates"] else {"name": "—", "party": "無黨籍", "pct": 0}
            contests_idx.append([
                sid, c["cid"], c["office"], c["year"], c["geo_id"], c["area_raw"],
                top["name"], top["party"], top["pct"], c["profile"]["turnout"], c["n_cands"], c["seats"], c["scope"],
            ])

    # ── Build People Career Index (compact lookup-table people.json) ──
    people_raw = defaultdict(list)
    for c in all_contests:
        if c["office"] == "leg_party" or (c["office"] == "historic" and c["scope"] == "任務型國代"):
            continue
        sid = f"{c['office']}_{c['year']}"
        for cand in c["candidates"]:
            names_to_idx = []
            if cand.get("mate"):
                names_to_idx.append((cand["main_name"].strip(), c["area_raw"] + "（總統）"))
                names_to_idx.append((cand["mate"].strip(), c["area_raw"] + "（副總統）"))
            else:
                names_to_idx.append((cand["name"].strip(), c["area_raw"]))
            for nm, area_lbl in names_to_idx:
                if not nm:
                    continue
                people_raw[nm].append({
                    "y": c["year"], "o": c["office"], "g": c["geo_id"], "a": area_lbl,
                    "sid": sid, "cid": c["cid"], "p": cand["party"],
                    "v": cand["votes"], "pct": cand["pct"], "el": 1 if cand["el"] else 0,
                    "sex": cand["g"], "by": cand["birth"][:4] if cand["birth"] else "",
                })

    o_lut = [o["id"] for o in OFFICES]
    g_lut = [r["id"] for r in REGIONS]
    p_lut = []
    p_idx_map = {}
    def get_p_idx(pname):
        if pname not in p_idx_map:
            p_idx_map[pname] = len(p_lut)
            p_lut.append(pname)
        return p_idx_map[pname]
    o_idx_map = {k: i for i, k in enumerate(o_lut)}
    g_idx_map = {k: i for i, k in enumerate(g_lut)}

    people_list = []
    people_compact = []
    for nm, runs in people_raw.items():
        runs.sort(key=lambda r: (r["y"], r["o"]))
        genders = {r["sex"] for r in runs if r["sex"]}
        births = set()
        for r in runs:
            b = r["by"]
            if b.isdigit():
                bv = int(b)
                if bv < 1900:
                    bv += 1911
                if 1910 <= bv <= 2010:
                    births.add(bv)
        ambiguous = (len(genders) > 1) or (len(births) >= 2 and (max(births) - min(births) > 2))
        parties = []
        for r in runs:
            if r["p"] not in parties:
                parties.append(r["p"])
        geos = sorted({r["g"] for r in runs})
        won_cnt = sum(r["el"] for r in runs)
        people_list.append({
            "n": nm, "cnt": len(runs), "won": won_cnt,
            "p": parties, "geos": geos, "amb": 1 if ambiguous else 0,
        })
        c_runs = [
            [r["y"], o_idx_map.get(r["o"], 0), g_idx_map.get(r["g"], 0), r["a"], r["sid"], r["cid"],
             get_p_idx(r["p"]), r["v"], r["pct"], r["el"]]
            for r in runs
        ]
        people_compact.append([
            nm, len(runs), won_cnt,
            [get_p_idx(p) for p in parties],
            [g_idx_map.get(g, 0) for g in geos],
            1 if ambiguous else 0,
            c_runs,
        ])
    people_list.sort(key=lambda x: (-x["cnt"], -x["won"], x["n"]))
    people_compact.sort(key=lambda x: (-x[1], -x[2], x[0]))
    people_payload = {"o_lut": o_lut, "g_lut": g_lut, "p_lut": p_lut, "items": people_compact}
    (OUT_DIR / "people.json").write_text(json.dumps(people_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # ── Build Pre-Aggregated Region × Office Trends (trends.json) ──
    # Skip by_election and historic from standard trend lines
    trend_acc = defaultdict(lambda: defaultdict(lambda: {
        "valid": 0, "total": 0, "electors": 0, "seats": 0, "n_contests": 0,
        "parties": defaultdict(int), "raw_areas": set(), "scopes": set(), "winners": []
    }))
    for c in all_contests:
        if c["office"] in ("by_election", "historic"):
            continue
        office, year, gid = c["office"], c["year"], c["geo_id"]
        if office in ("president", "leg_party"):
            rec = trend_acc["national"][(office, year)]
            rec["valid"] += c["profile"]["valid"]
            rec["total"] += c["profile"]["total"]
            rec["electors"] += c["profile"]["electors"]
            rec["n_contests"] += 1
            rec["raw_areas"].add("全國")
            for ps in c["party_summary"]:
                rec["parties"][party_bucket(ps["party"])] += ps["votes"]
            if c["candidates"]:
                w = c["candidates"][0]
                rec["winners"].append(f"{w['name']}({w['party'][:3]} {w['pct']}%)")
            for sa in c["sub_areas"]:
                sg = sa["geo_id"]
                srec = trend_acc[sg][(office, year)]
                srec["valid"] += sa["valid"]
                srec["n_contests"] += 1
                srec["raw_areas"].add(sa["name"])
                for bk, pct in sa["parties"].items():
                    srec["parties"][bk] += int(round(sa["valid"] * pct / 100.0))
                if sa["turnout"] is not None:
                    srec["turnout_override"] = sa["turnout"]
                srec["winners"].append(f"{sa['top_name']}({sa['top_party'][:3]} {sa['top_pct']}%)")
        else:
            if gid == "national":
                continue
            for target_gid in (gid, "national"):
                rec = trend_acc[target_gid][(office, year)]
                rec["valid"] += c["profile"]["valid"]
                rec["total"] += c["profile"]["total"]
                rec["electors"] += c["profile"]["electors"]
                rec["seats"] += c["seats"]
                rec["n_contests"] += 1
                if c.get("scope"):
                    rec["scopes"].add(c["scope"])
                if target_gid == gid:
                    rec["raw_areas"].add(c["area_raw"].split(" ")[0])
                    if office == "town" and " " in c["area_raw"]:
                        rec["raw_areas"].add(c["area_raw"].split(" ", 1)[1])
                else:
                    rec["raw_areas"].add(REGION_MAP_NAME.get(gid, gid))
                for ps in c["party_summary"]:
                    rec["parties"][party_bucket(ps["party"])] += ps["votes"]
                if target_gid == gid and office == "mayor" and c["candidates"]:
                    w = c["candidates"][0]
                    rec["winners"].append(f"{w['name']}({w['party'][:3]} {w['pct']}%)")

    trends_out = defaultdict(lambda: defaultdict(list))
    for gid, oy_map in trend_acc.items():
        for (office, year), rec in sorted(oy_map.items(), key=lambda kv: kv[0][1]):
            ptot = sum(rec["parties"].values())
            if ptot == 0:
                continue
            turnout = rec.get("turnout_override")
            if turnout is None and rec["electors"] > 0:
                turnout = round(rec["total"] / rec["electors"] * 100, 2)
            scope_note = ""
            if office == "town" and rec["scopes"] == {"原民區長"}:
                dnames = [x for x in sorted(rec["raw_areas"]) if not x.endswith(("市", "縣"))]
                scope_note = f"升格後僅原民區（{'、'.join(dnames) or str(rec['n_contests']) + '區'}）"
            elif office == "town":
                scope_note = f"{rec['n_contests']} 鄉鎮市"
            elif gid == "national" and office in ("mayor", "council") and year < 2014:
                n_reg = len(rec["raw_areas"])
                if n_reg <= 2:
                    scope_note = f"僅直轄市（{'、'.join(sorted(rec['raw_areas']))}）"
                elif n_reg == 5:
                    scope_note = "僅五都直轄市"
                elif n_reg < 20:
                    scope_note = f"僅 {n_reg} 縣市（非全台合辦）"
                else:
                    scope_note = f"全台 {n_reg} 縣市"
            elif gid == "national" and office in ("mayor", "council"):
                scope_note = f"全台 {len(rec['raw_areas'])} 縣市九合一"

            series = trends_out[gid][office]
            break_before = False
            if series:
                prev = series[-1]
                if office == "town" and prev["valid"] > 0 and rec["valid"] / prev["valid"] < 0.15:
                    break_before = True
                if gid == "national" and office in ("mayor", "council") and (year < 2014 or prev["year"] < 2014):
                    if prev["valid"] > 0 and not (0.55 <= rec["valid"] / prev["valid"] <= 1.8):
                        break_before = True

            series.append({
                "year": year,
                "valid": rec["valid"],
                "turnout": turnout,
                "seats": rec["seats"],
                "n_contests": rec["n_contests"],
                "scope_note": scope_note,
                "break_before": 1 if break_before else 0,
                "raw_areas": sorted(rec["raw_areas"])[:3],
                "winner": " / ".join(rec["winners"][:2]),
                "parties": {k: round(v / ptot * 100, 2) for k, v in rec["parties"].items() if v > 0},
            })
    (OUT_DIR / "trends.json").write_text(json.dumps(trends_out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # ── Build Full-Archive Rankings (rankings.json) ──
    closest = []
    highest_share = []
    turnout_hi = []
    turnout_lo = []
    for c in all_contests:
        sid = f"{c['office']}_{c['year']}"
        p = c["profile"]
        if not c["uncontested"] and p["margin_v"] is not None and p["margin_v"] >= 0 and p["valid"] >= 1000:
            elected = [x for x in c["candidates"] if x["el"]]
            unelected = [x for x in c["candidates"] if not x["el"]]
            if elected and unelected:
                w, l = elected[-1], unelected[0]
                closest.append({
                    "sid": sid, "cid": c["cid"], "office": c["office"], "year": c["year"],
                    "geo": c["geo_id"], "area": c["area_raw"],
                    "winner": w["name"], "w_party": w["party"], "w_v": w["votes"],
                    "loser": l["name"], "l_party": l["party"], "l_v": l["votes"],
                    "margin_v": p["margin_v"], "margin_pct": p["margin_pct"],
                })
        if not c["uncontested"] and c["office"] in ("president", "mayor", "leg_area", "town") and c["seats"] == 1 and c["candidates"]:
            w = c["candidates"][0]
            if w["votes"] >= 1000:
                highest_share.append({
                    "sid": sid, "cid": c["cid"], "office": c["office"], "year": c["year"],
                    "geo": c["geo_id"], "area": c["area_raw"],
                    "name": w["name"], "party": w["party"], "votes": w["votes"], "pct": w["pct"],
                    "n_cands": c["n_cands"],
                })
        if p["turnout"] is not None and 5 < p["turnout"] < 99 and p["electors"] >= 5000:
            rec_t = {
                "sid": sid, "cid": c["cid"], "office": c["office"], "year": c["year"],
                "geo": c["geo_id"], "area": c["area_raw"], "turnout": p["turnout"],
                "electors": p["electors"], "valid": p["valid"],
            }
            turnout_hi.append(rec_t)
            turnout_lo.append(rec_t)

    closest.sort(key=lambda x: (x["margin_v"], x["margin_pct"] or 99))
    highest_share.sort(key=lambda x: -x["pct"])
    turnout_hi.sort(key=lambda x: -x["turnout"])
    turnout_lo.sort(key=lambda x: x["turnout"])

    def keep_global_and_per_geo(arr, global_n=150, per_geo_n=20):
        out = []
        seen = set()
        geo_cnt = defaultdict(int)
        for i, item in enumerate(arr):
            key = item["cid"]
            g = item["geo"]
            if i < global_n or geo_cnt[g] < per_geo_n:
                if key not in seen:
                    seen.add(key)
                    out.append(item)
                    geo_cnt[g] += 1
        return out

    veterans = [
        {"n": p["n"], "cnt": p["cnt"], "won": p["won"], "parties": p["p"], "geos": p["geos"], "amb": p["amb"]}
        for p in people_list if p["cnt"] >= 4 and not p["amb"]
    ][:500]
    switchers = [
        {"n": p["n"], "cnt": p["cnt"], "won": p["won"], "parties": p["p"], "geos": p["geos"]}
        for p in people_list if len(p["p"]) >= 3 and not p["amb"] and p["won"] >= 1
    ]
    switchers.sort(key=lambda x: (-len(x["parties"]), -x["cnt"]))

    rankings = {
        "closest": keep_global_and_per_geo(closest, 150, 25),
        "highest_share": keep_global_and_per_geo(highest_share, 150, 25),
        "turnout_hi": keep_global_and_per_geo(turnout_hi, 120, 20),
        "turnout_lo": keep_global_and_per_geo(turnout_lo, 120, 20),
        "veterans": veterans,
        "switchers": switchers[:300],
    }
    (OUT_DIR / "rankings.json").write_text(json.dumps(rankings, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # ── Build Master Index (index.json) ──
    years_all = [c["year"] for c in all_contests if c["year"] > 0]
    master = {
        "meta": {
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "year_min": min(years_all),
            "year_max": max(years_all),
            "total_shards": len(shards_meta),
            "total_contests": len(all_contests),
            "total_records": sum(c["n_cands"] for c in all_contests),
            "total_people": len(people_list),
        },
        "offices": OFFICES,
        "regions": REGIONS,
        "shards": shards_meta,
        "contests": contests_idx,
    }
    (OUT_DIR / "index.json").write_text(json.dumps(master, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # ── Export Per-County Constituency & Township Historical Trends (unit_trends/<geo_id>.json) ──
    export_unit_trends(all_contests)

    # ── Export Pre-Projected Offline Taiwan Map (tw_map.json) ──
    export_tw_map()

    # ── Print Validation Summary ──
    tot_kb = sum(f.stat().st_size for f in OUT_DIR.rglob("*.json")) / 1024
    print(f"=== Export Complete -> {OUT_DIR} (Total: {tot_kb:.1f} KB) ===")
    print("Meta:", json.dumps(master["meta"], ensure_ascii=False))
    by_off = defaultdict(lambda: [0, 0, set()])
    for c in all_contests:
        by_off[c["office"]][0] += 1
        by_off[c["office"]][1] += c["n_cands"]
        by_off[c["office"]][2].add(c["year"])
    for o in OFFICES:
        cnt, cands, yrs = by_off[o["id"]]
        print(f"  {o['id']:12s} ({o['short']}): {cnt:4d} contests | {cands:6d} records | years={sorted(yrs)}")


CN_NUM_MAP = {
    "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10,
    "十一": 11, "十二": 12, "十三": 13, "十四": 14, "十五": 15, "十六": 16, "十七": 17, "十八": 18, "十九": 19, "二十": 20,
    "二十一": 21, "二十二": 22, "二十三": 23, "二十四": 24,
}
HIST_TOWN_ALIAS = {"三民鄉": "那瑪夏區", "三地鄉": "三地門鄉"}


def norm_town_name(name: str) -> str:
    s = norm_area_name(name)
    return HIST_TOWN_ALIAS.get(s, s)


def norm_town_stem(name: str) -> str:
    s = norm_town_name(name)
    return s[:-1] if len(s) > 2 and s[-1] in "鄉鎮市區" else s


def extract_dist_num(area_raw: str, cid: str = "") -> int | None:
    m = re.search(r"第\s*(\d{1,2}|[一二三四五六七八九十]{1,3})\s*(?:選舉區|選區)", area_raw or "")
    if m:
        tok = m.group(1)
        if tok.isdigit():
            return int(tok)
        if tok in CN_NUM_MAP:
            return CN_NUM_MAP[tok]
    # Fallback to cid pattern e.g. council_2022_10_007_03_區域
    parts = (cid or "").split("_")
    if len(parts) >= 5 and parts[4].isdigit() and int(parts[4]) > 0:
        return int(parts[4])
    return None


def compute_contest_unit_id(c: dict) -> str:
    office = c["office"]
    gid = c["geo_id"]
    if gid in ("national", "taiwan_prov"):
        return ""
    area_raw = c["area_raw"] or ""
    scope = c.get("scope") or ""

    if office == "leg_area":
        if c["year"] < 2008 or scope != "區域":
            return ""
        num = extract_dist_num(area_raw, c["cid"]) or 1
        return f"leg_area:{num:02d}"

    if office == "council":
        num = extract_dist_num(area_raw, c["cid"]) or 1
        sc_code = "r"
        if "平地" in scope:
            sc_code = "p"
        elif "山地" in scope:
            sc_code = "m"
        elif "原住" in scope:
            sc_code = "i"
        # Pre-2010 merged cities (Taichung / Tainan / Kaohsiung) had separate county & city numbering
        if gid in ("taichung", "tainan", "kaohsiung") and c["year"] < 2010:
            old_tag = "old_c" if ("縣" in area_raw.split(" ")[0]) else "old_m"
            return f"council:{old_tag}_{sc_code}:{num:02d}"
        return f"council:{sc_code}:{num:02d}"

    if office == "town":
        parts = area_raw.split(" ", 1)
        tname = parts[1].strip() if len(parts) > 1 else area_raw
        stem = norm_town_stem(tname)
        return f"town:{stem}" if stem else ""

    return ""


def export_unit_trends(all_contests: list[dict]):
    """匯出分縣市「選區／單一鄉鎮」跨屆歷史分片：data/unit_trends/<geo_id>.json。"""
    ut_dir = OUT_DIR / "unit_trends"
    ut_dir.mkdir(parents=True, exist_ok=True)
    for old_f in ut_dir.glob("*.json"):
        old_f.unlink()

    # Collect series per (geo_id, unit_id)
    units_acc = defaultdict(lambda: defaultdict(lambda: {"meta": {}, "series": [], "by_elections": []}))

    # 1. Direct contest units: leg_area, council, town
    for c in all_contests:
        uid = c.get("unit_id")
        if not uid:
            continue
        gid = c["geo_id"]
        office = c["office"]
        sid = f"{office}_{c['year']}"
        cands = c["candidates"]
        elected = [x for x in cands if x["el"]]
        unelected = [x for x in cands if not x["el"]]
        seat_dist = defaultdict(int)
        for x in elected:
            seat_dist[party_bucket(x["party"])] += 1
        pbuck = defaultdict(int)
        for ps in c["party_summary"]:
            pbuck[party_bucket(ps["party"])] += ps["votes"]
        ptot = sum(pbuck.values()) or 1
        top = cands[0] if cands else {"name": "—", "party": "無黨籍", "pct": 0}
        runner = unelected[0] if (c["seats"] == 1 and unelected) else (cands[1] if len(cands) > 1 else None)
        towns = [sa["name"] for sa in c.get("sub_areas", [])]
        p = c["profile"]

        u = units_acc[gid][uid]
        u["meta"] = {"id": uid, "office": office, "scope": c.get("scope", ""), "kind": "town" if office == "town" else "constituency"}
        u["series"].append({
            "year": c["year"],
            "sid": sid,
            "cid": c["cid"],
            "area_raw": c["area_raw"],
            "seats": c["seats"],
            "n_cands": c["n_cands"],
            "valid": p["valid"],
            "turnout": p["turnout"],
            "margin_pct": p["margin_pct"],
            "thresh_pct": p["thresh_pct"],
            "winner": top["name"],
            "w_party": top["party"],
            "w_pct": top["pct"],
            "runner": runner["name"] if runner else "",
            "r_party": runner["party"] if runner else "",
            "r_pct": runner["pct"] if runner else None,
            "elected_top": [x["name"] for x in elected[:4]],
            "seat_dist": dict(seat_dist),
            "parties": {k: round(v / ptot * 100, 2) for k, v in pbuck.items() if v > 0},
            "towns": towns,
        })

    # 2. Match legislative by-elections to leg_area:<num> units
    for c in all_contests:
        if c["office"] != "by_election" or c["geo_id"] in ("national", "taiwan_prov"):
            continue
        ar = c["area_raw"] or ""
        if "立委" not in ar and "立法委員" not in ar:
            continue
        m = re.search(r"第?\s*(\d{1,2})\s*(?:選舉區|選區|(?=\s*立委))", ar)
        if not m:
            m = re.search(r"[縣市](\d{1,2})\b", ar)
        num = int(m.group(1)) if m else 1
        uid = f"leg_area:{num:02d}"
        gid = c["geo_id"]
        if uid in units_acc[gid]:
            top = c["candidates"][0] if c["candidates"] else {"name": "—", "party": "無黨籍", "pct": 0}
            units_acc[gid][uid]["by_elections"].append({
                "year": c["year"],
                "sid": f"by_election_{c['year']}",
                "cid": c["cid"],
                "area_raw": ar,
                "winner": top["name"],
                "w_party": top["party"],
                "w_pct": top["pct"],
                "turnout": c["profile"]["turnout"],
                "margin_pct": c["profile"]["margin_pct"],
            })

    # 3. Single-township timelines for president, leg_party (from sub_towns) & mayor (from sub_areas)
    for c in all_contests:
        office = c["office"]
        sid = f"{office}_{c['year']}"
        if office in ("president", "leg_party") and c.get("sub_towns"):
            for tgid, tlist in c["sub_towns"].items():
                for sa in tlist:
                    stem = norm_town_stem(sa["name"])
                    if not stem:
                        continue
                    uid = f"{office}:{stem}"
                    u = units_acc[tgid][uid]
                    u["meta"] = {"id": uid, "office": office, "scope": "", "kind": "town"}
                    u["series"].append({
                        "year": c["year"],
                        "sid": sid,
                        "cid": c["cid"],
                        "area_raw": sa["name"],
                        "seats": 1,
                        "n_cands": c["n_cands"],
                        "valid": sa["valid"],
                        "turnout": sa["turnout"],
                        "margin_pct": sa["margin"],
                        "winner": sa["top_name"],
                        "w_party": sa["top_party"],
                        "w_pct": sa["top_pct"],
                        "parties": sa["parties"],
                    })
        elif office == "mayor" and c.get("sub_areas") and c["geo_id"] not in ("national", "taiwan_prov"):
            tgid = c["geo_id"]
            for sa in c["sub_areas"]:
                stem = norm_town_stem(sa["name"])
                if not stem:
                    continue
                uid = f"mayor:{stem}"
                u = units_acc[tgid][uid]
                u["meta"] = {"id": uid, "office": "mayor", "scope": "", "kind": "town"}
                u["series"].append({
                    "year": c["year"],
                    "sid": sid,
                    "cid": c["cid"],
                    "area_raw": sa["name"],
                    "seats": 1,
                    "n_cands": c["n_cands"],
                    "valid": sa["valid"],
                    "turnout": sa["turnout"],
                    "margin_pct": sa["margin"],
                    "winner": sa["top_name"],
                    "w_party": sa["top_party"],
                    "w_pct": sa["top_pct"],
                    "parties": sa["parties"],
                })

    # Finalize labels, sort series chronologically, detect redistricting, and write per-county shards
    total_units = 0
    for gid, umap in units_acc.items():
        out_units = []
        for uid, data in umap.items():
            ser = data["series"]
            if not ser:
                continue
            # Deduplicate same year (keep higher valid votes if duplicate e.g. redo election)
            by_yr = {}
            for row in ser:
                yr = row["year"]
                if yr not in by_yr or row["valid"] >= by_yr[yr]["valid"]:
                    by_yr[yr] = row
            ser = [by_yr[yr] for yr in sorted(by_yr)]

            meta = data["meta"]
            office = meta["office"]
            # Detect redistricting across consecutive elections for constituencies
            prev_stems = None
            for row in ser:
                tlist = row.get("towns") or []
                if tlist:
                    cur_stems = {norm_town_stem(t) for t in tlist}
                    if prev_stems is not None and cur_stems != prev_stems:
                        added = sorted(cur_stems - prev_stems)
                        removed = sorted(prev_stems - cur_stems)
                        parts = []
                        if added:
                            parts.append("+" + "、".join(added[:3]))
                        if removed:
                            parts.append("-" + "、".join(removed[:3]))
                        row["redistrict"] = 1
                        row["note"] = "轄區變動：" + " / ".join(parts)
                    prev_stems = cur_stems

            # Build clean human label + latest town hint
            latest = ser[-1]
            latest_towns = latest.get("towns") or []
            if len(latest_towns) > 3:
                sub_hint = f"{'、'.join(latest_towns[:3])}…等{len(latest_towns)}區"
            elif latest_towns:
                sub_hint = "、".join(latest_towns)
            else:
                sub_hint = ""

            if office == "leg_area":
                num_s = uid.split(":")[1]
                label = f"第{num_s}選區"
                if sub_hint:
                    label = f"{label}（{sub_hint}）"
            elif office == "council":
                _, sc_part, num_s = uid.split(":")
                prefix = "原縣" if sc_part.startswith("old_c") else ("原市" if sc_part.startswith("old_m") else "")
                sc_suffix = "平原" if sc_part.endswith("p") else ("山原" if sc_part.endswith("m") else ("原民" if sc_part.endswith("i") else ""))
                base_lbl = f"{prefix}第{num_s}選區" + (f"·{sc_suffix}" if sc_suffix else "")
                label = f"{base_lbl}（{sub_hint}）" if sub_hint else base_lbl
            else:
                # Township/district unit: use latest official name (e.g. 員林市 / 中壢區)
                ar_latest = latest["area_raw"]
                label = ar_latest.split(" ", 1)[1] if " " in ar_latest else ar_latest

            by_el = sorted(data["by_elections"], key=lambda x: x["year"])
            item = {
                "id": uid,
                "office": office,
                "kind": meta["kind"],
                "label": label,
                "sub_hint": sub_hint,
                "n_years": len(ser),
                "series": ser,
            }
            if by_el:
                item["by_elections"] = by_el
            out_units.append(item)

        # Sort units cleanly: by office, then constituencies numerically, towns by latest valid votes desc
        off_ord = {"president": 0, "leg_party": 1, "leg_area": 2, "mayor": 3, "council": 4, "town": 5}
        out_units.sort(key=lambda u: (
            off_ord.get(u["office"], 9),
            0 if not ("old_" in u["id"]) else 1,
            u["id"] if u["kind"] == "constituency" else "",
            -(u["series"][-1]["valid"] if u["kind"] == "town" else 0),
        ))
        total_units += len(out_units)
        payload = {"geo_id": gid, "units": out_units}
        (ut_dir / f"{gid}.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    ut_kb = sum(f.stat().st_size for f in ut_dir.glob("*.json")) / 1024
    print(f"Exported unit_trends: {len(units_acc)} counties, {total_units} units ({ut_kb:.1f} KB total)")


def export_tw_map():
    """從 raw/geo/towns-10t.json 解碼 TopoJSON 並預投影為輕量離線 SVG 路徑 (tw_map.json)。"""
    topo_path = ROOT / "raw" / "geo" / "towns-10t.json"
    if not topo_path.exists():
        print("[WARN] Missing raw/geo/towns-10t.json, skip tw_map.json")
        return

    topo = json.loads(topo_path.read_text(encoding="utf-8"))
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]

    # Decode delta-encoded TopoJSON arcs to (lon, lat)
    decoded_arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        decoded_arcs.append(pts)

    def ring_coords(arc_idxs):
        pts = []
        for idx in arc_idxs:
            a = decoded_arcs[~idx][::-1] if idx < 0 else decoded_arcs[idx]
            if pts:
                pts.extend(a[1:])
            else:
                pts.extend(a)
        return pts

    def geom_rings(g):
        rings = []
        t = g.get("type")
        if t == "Polygon":
            for r in g.get("arcs", []):
                rings.append(ring_coords(r))
        elif t == "MultiPolygon":
            for poly in g.get("arcs", []):
                for r in poly:
                    rings.append(ring_coords(r))
        # Filter out distant South China Sea outliers (keep Taiwan + Penghu/Kinmen/Matsu)
        kept = []
        for r in rings:
            if len(r) < 3:
                continue
            lons = [p[0] for p in r]
            lats = [p[1] for p in r]
            mx, my = sum(lons) / len(lons), sum(lats) / len(lats)
            if 118.0 <= mx <= 122.4 and 21.7 <= my <= 26.6:
                kept.append(r)
        return kept

    def dp_simplify(pts, eps):
        if len(pts) <= 4:
            return pts
        # Iterative Douglas-Peucker
        keep = [False] * len(pts)
        keep[0] = keep[-1] = True
        stack = [(0, len(pts) - 1)]
        eps2 = eps * eps
        while stack:
            i, j = stack.pop()
            x1, y1 = pts[i]
            x2, y2 = pts[j]
            dx, dy = x2 - x1, y2 - y1
            denom = dx * dx + dy * dy
            best_d2 = -1.0
            best_k = -1
            for k in range(i + 1, j):
                px, py = pts[k]
                if denom == 0:
                    d2 = (px - x1) ** 2 + (py - y1) ** 2
                else:
                    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / denom))
                    proj_x, proj_y = x1 + t * dx, y1 + t * dy
                    d2 = (px - proj_x) ** 2 + (py - proj_y) ** 2
                if d2 > best_d2:
                    best_d2 = d2
                    best_k = k
            if best_d2 > eps2 and best_k != -1:
                keep[best_k] = True
                stack.append((i, best_k))
                stack.append((best_k, j))
        return [p for p, k in zip(pts, keep) if k]

    def project_rings(rings, x_fn, y_fn, eps=1.15):
        parts = []
        best_area = -1.0
        best_c = (0.0, 0.0)
        for r in rings:
            p2 = [(x_fn(lon), y_fn(lat)) for lon, lat in r]
            s = dp_simplify(p2, eps)
            if len(s) < 3:
                continue
            xs = [p[0] for p in s]
            ys = [p[1] for p in s]
            area = abs(sum(xs[i] * ys[(i + 1) % len(s)] - xs[(i + 1) % len(s)] * ys[i] for i in range(len(s)))) / 2.0
            if area < 2.2:
                continue
            if area > best_area:
                best_area = area
                best_c = (sum(xs) / len(xs), sum(ys) / len(ys))
            seg = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in s) + "Z"
            parts.append(seg)
        return "".join(parts), round(best_c[0], 1), round(best_c[1], 1)

    # ── 1. National 22-County Map (600 × 740) with clean smooth coastlines & offshore insets ──
    import math
    cos_lat = math.cos(math.radians(23.7))
    main_lon0, main_lon1 = 119.95, 122.05
    main_lat0, main_lat1 = 21.85, 25.35
    scale_m = min(410.0 / ((main_lon1 - main_lon0) * cos_lat), 700.0 / (main_lat1 - main_lat0))
    ox_m = 168.0
    oy_m = 20.0

    def main_x(lon):
        return ox_m + (lon - main_lon0) * cos_lat * scale_m

    def main_y(lat):
        return oy_m + (main_lat1 - lat) * scale_m

    INSET_CFG = {
        "lienchiang": {"label": "連江 (馬祖)", "x": 14, "y": 20,  "w": 130, "h": 100},
        "kinmen":     {"label": "金門",       "x": 14, "y": 136, "w": 130, "h": 100},
        "penghu":     {"label": "澎湖",       "x": 14, "y": 252, "w": 130, "h": 128},
    }

    counties_out = []
    for g in topo["objects"]["counties"]["geometries"]:
        cname = g["properties"]["COUNTYNAME"]
        gid = guess_geo_id(cname)
        rings = geom_rings(g)
        if not rings:
            continue
        if gid in INSET_CFG:
            box = INSET_CFG[gid]
            all_p = [p for r in rings for p in r]
            lo0, lo1 = min(p[0] for p in all_p), max(p[0] for p in all_p)
            la0, la1 = min(p[1] for p in all_p), max(p[1] for p in all_p)
            pad = 16
            sc = min((box["w"] - 2 * pad) / max(1e-4, (lo1 - lo0) * cos_lat),
                     (box["h"] - 34) / max(1e-4, (la1 - la0)))
            bx0 = box["x"] + (box["w"] - (lo1 - lo0) * cos_lat * sc) / 2
            by0 = box["y"] + 22 + (box["h"] - 30 - (la1 - la0) * sc) / 2
            d_str, cx, cy = project_rings(rings, lambda lo: bx0 + (lo - lo0) * cos_lat * sc, lambda la: by0 + (la1 - la) * sc, eps=0.8)
            counties_out.append({"geo_id": gid, "name": norm_area_name(cname), "d": d_str, "cx": cx, "cy": cy, "inset": True})
        else:
            clean_rings = [r for r in rings if 119.9 <= sum(p[0] for p in r)/len(r) <= 122.15 and 21.8 <= sum(p[1] for p in r)/len(r) <= 25.4]
            d_str, cx, cy = project_rings(clean_rings or rings, main_x, main_y, eps=1.35)
            counties_out.append({"geo_id": gid, "name": norm_area_name(cname), "d": d_str, "cx": cx, "cy": cy, "inset": False})

    # ── 2. Per-County Township Maps (600 × 600) ──
    towns_by_geo = defaultdict(list)
    for g in topo["objects"]["towns"]["geometries"]:
        cname = g["properties"]["COUNTYNAME"]
        tname = g["properties"]["TOWNNAME"]
        gid = guess_geo_id(cname)
        rings = geom_rings(g)
        if rings:
            towns_by_geo[gid].append((norm_area_name(tname), rings))

    towns_out = {}
    for gid, tlist in towns_by_geo.items():
        all_pts = []
        for tname, rings in tlist:
            for r in rings:
                mx = sum(p[0] for p in r) / len(r)
                my = sum(p[1] for p in r) / len(r)
                if gid == "yilan" and mx > 122.05:
                    continue
                if gid == "keelung" and my > 25.25:
                    continue
                if gid == "kaohsiung" and my < 22.4:
                    continue
                all_pts.extend(r)
        if not all_pts:
            all_pts = [p for _, rings in tlist for r in rings for p in r]
        lo0, lo1 = min(p[0] for p in all_pts), max(p[0] for p in all_pts)
        la0, la1 = min(p[1] for p in all_pts), max(p[1] for p in all_pts)
        W, H, pad = 600.0, 600.0, 24.0
        sc = min((W - 2 * pad) / max(1e-4, (lo1 - lo0) * cos_lat), (H - 2 * pad) / max(1e-4, (la1 - la0)))
        ox = (W - (lo1 - lo0) * cos_lat * sc) / 2.0
        oy = (H - (la1 - la0) * sc) / 2.0

        items = []
        for tname, rings in tlist:
            kept_r = []
            for r in rings:
                mx = sum(p[0] for p in r) / len(r)
                my = sum(p[1] for p in r) / len(r)
                if gid == "yilan" and mx > 122.05:
                    continue
                if gid == "keelung" and my > 25.25:
                    continue
                if gid == "kaohsiung" and my < 22.4:
                    continue
                kept_r.append(r)
            d_str, cx, cy = project_rings(kept_r or rings, lambda lo: ox + (lo - lo0) * cos_lat * sc, lambda la: oy + (la1 - la) * sc, eps=1.15)
            if d_str:
                items.append({"name": tname, "d": d_str, "cx": cx, "cy": cy})
        towns_out[gid] = {"vb": [600, 600], "items": items}

    tw_map = {
        "counties": {"vb": [600, 740], "insets": list(INSET_CFG.values()), "items": counties_out},
        "towns": towns_out,
    }
    out_p = OUT_DIR / "tw_map.json"
    out_p.write_text(json.dumps(tw_map, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Exported tw_map.json ({out_p.stat().st_size / 1024:.1f} KB, 22 counties + {sum(len(v['items']) for v in towns_out.values())} towns)")


if __name__ == "__main__":
    main()
