"""雪碧·高考志愿决策助手 — 就业数据反推志愿方向"""

from __future__ import annotations

import html
import os, random, json
from datetime import datetime
from typing import Optional

import streamlit as st

from advisor import get_advisor, get_available_providers
from config_store import get_config_store
from draft_checker import DraftEntry, check_draft_local, format_check_report

# ═══════════════════════════════════════════════════════════════
#  Sync Streamlit Cloud secrets → os.environ
#  本地无 secrets.toml 时静默跳过
# ═══════════════════════════════════════════════════════════════
try:
    for _key, _val in st.secrets.items():
        if _key not in os.environ:
            os.environ[_key] = str(_val)
except Exception:
    pass  # 本地无 secrets.toml，使用环境变量

if "MAX_GENERATIONS_PER_SESSION" in os.environ:
    MAX_GENERATIONS = int(os.environ["MAX_GENERATIONS_PER_SESSION"])
else:
    MAX_GENERATIONS = 5

# ═══════════════════════════════════════════════════════════════
#  Page Config
# ═══════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="雪碧·高考志愿决策助手",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ═══════════════════════════════════════════════════════════════
#  Premium Design System — Dark Teal + Gold Accent
# ═══════════════════════════════════════════════════════════════

st.markdown("""
<style>
/* ============================== */
/*  ROOT VARIABLES               */
/* ============================== */
:root {
    --bg: #f6f7f9;
    --bg-card: #ffffff;
    --text: #1a1d23;
    --text-secondary: #5f6b7a;
    --text-tertiary: #8b95a5;
    --border: #e6e9ee;
    --brand-900: #0c4a6e;
    --brand-700: #0369a1;
    --brand-600: #0284c7;
    --brand-500: #0ea5e9;
    --brand-400: #38bdf8;
    --brand-100: #e0f2fe;
    --brand-50: #f0f9ff;
    --accent-600: #b45309;
    --accent-500: #f59e0b;
    --accent-100: #fef3c7;
    --accent-50: #fffbeb;
    --danger-600: #be123c;
    --danger-500: #f43f5e;
    --danger-100: #ffe4e6;
    --danger-50: #fff1f2;
    --success-600: #047857;
    --success-100: #d1fae5;
    --success-50: #ecfdf5;
    --shadow-sm: 0 1px 2px rgba(0,0,0,0.04);
    --shadow: 0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04);
    --shadow-md: 0 4px 6px -1px rgba(0,0,0,0.06), 0 2px 4px -2px rgba(0,0,0,0.04);
    --shadow-lg: 0 10px 15px -3px rgba(0,0,0,0.06), 0 4px 6px -4px rgba(0,0,0,0.04);
    --shadow-xl: 0 20px 40px -8px rgba(0,0,0,0.08);
    --radius-sm: 8px;
    --radius: 12px;
    --radius-lg: 16px;
    --radius-xl: 20px;
}

/* ============================== */
/*  GLOBAL                        */
/* ============================== */
.stApp { background: var(--bg); }
.stApp * {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", "Helvetica Neue", sans-serif;
}

.block-container {
    max-width: 1120px;
    padding-top: 1.6rem;
    padding-bottom: 2.4rem;
}

.stApp .material-icons,
.stApp .material-icons-outlined,
.stApp .material-icons-round,
.stApp .material-icons-rounded,
.stApp .material-icons-sharp,
.stApp .material-symbols-outlined,
.stApp .material-symbols-rounded,
.stApp .material-symbols-sharp,
.stApp [data-testid="stIconMaterial"],
.stApp [data-testid="stIconMaterial"] * {
    font-family: "Material Symbols Rounded", "Material Symbols Outlined", "Material Icons" !important;
    font-weight: normal !important;
    font-style: normal !important;
    line-height: 1 !important;
    letter-spacing: normal !important;
    text-transform: none !important;
    white-space: nowrap !important;
    word-wrap: normal !important;
    direction: ltr !important;
    -webkit-font-feature-settings: "liga" !important;
    -webkit-font-smoothing: antialiased !important;
}

#MainMenu {visibility: hidden;}
header[data-testid="stHeader"] {
    background: transparent !important;
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
    box-shadow: none !important;
}
footer {visibility: hidden;}
div[data-testid="stToolbar"] {visibility: hidden;}
[data-testid="stDecoration"] {display: none;}

::-webkit-scrollbar {width: 5px;}
::-webkit-scrollbar-track {background: transparent;}
::-webkit-scrollbar-thumb {background: #d1d5db; border-radius: 3px;}

/* ============================== */
/*  SIDEBAR                       */
/* ============================== */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #fafbfc 0%, #f0f4f8 100%) !important;
    border-right: 1px solid var(--border) !important;
    box-shadow: 12px 0 32px rgba(15, 23, 42, 0.06) !important;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.1rem;
}

[data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"],
[data-testid="stSidebarCollapseButton"],
button[aria-label="Close sidebar"],
button[aria-label="Open sidebar"] {
    opacity: 0.92 !important;
}

[data-testid="stExpandSidebarButton"] {
    align-items: center !important;
    background: rgba(255, 255, 255, 0.96) !important;
    border: 1px solid rgba(148, 163, 184, 0.35) !important;
    border-radius: 10px !important;
    box-shadow: 0 8px 22px rgba(15, 23, 42, 0.12) !important;
    color: #0f172a !important;
    display: inline-flex !important;
    height: 38px !important;
    justify-content: center !important;
    left: 12px !important;
    pointer-events: auto !important;
    position: fixed !important;
    top: 12px !important;
    visibility: visible !important;
    width: 38px !important;
    z-index: 100000 !important;
}

/* ============================== */
/*  HERO                          */
/* ============================== */
.hero {
    background: linear-gradient(160deg, #0c4a6e 0%, #075985 30%, #0369a1 60%, #0284c7 100%);
    border-radius: var(--radius-xl);
    padding: 38px 48px;
    margin-bottom: 24px;
    position: relative;
    overflow: hidden;
    box-shadow: 0 25px 60px -15px rgba(2,132,199,0.25);
}
.hero::before {
    content: "";
    position: absolute;
    top: -100px; right: -60px;
    width: 400px; height: 400px;
    background: radial-gradient(circle at 60% 40%, rgba(255,255,255,0.1) 0%, transparent 60%);
    border-radius: 50%;
}
.hero::after {
    content: "";
    position: absolute;
    bottom: -60px; left: 10%;
    width: 300px; height: 200px;
    background: radial-gradient(circle at 30% 70%, rgba(56,189,248,0.15) 0%, transparent 60%);
    border-radius: 50%;
}
.hero * { position: relative; z-index: 1; }
.hero h1 {
    font-size: 2.1rem; font-weight: 800; color: white;
    margin: 0 0 10px 0; letter-spacing: -0.02em;
}
.hero p {
    font-size: 0.95rem; color: rgba(255,255,255,0.88);
    margin: 0; line-height: 1.7;
}
.hero .sub {
    font-size: 0.78rem; color: rgba(255,255,255,0.5);
    margin-top: 12px; font-style: italic;
}

@media (max-width: 760px) {
    .block-container {
        padding-left: 0.85rem;
        padding-right: 0.85rem;
        padding-top: 3rem;
    }

    [data-testid="stSidebar"] {
        max-width: min(88vw, 20rem) !important;
    }

    [data-testid="collapsedControl"],
    [data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapseButton"],
    [data-testid="stSidebar"] button[kind="headerNoPadding"][data-testid="stBaseButton-headerNoPadding"],
    button[aria-label="Close sidebar"],
    button[aria-label="Open sidebar"] {
        align-items: center !important;
        background: rgba(255, 255, 255, 0.96) !important;
        border: 1px solid rgba(148, 163, 184, 0.35) !important;
        border-radius: 10px !important;
        box-shadow: 0 8px 22px rgba(15, 23, 42, 0.14) !important;
        color: #0f172a !important;
        display: inline-flex !important;
        height: 38px !important;
        justify-content: center !important;
        left: 10px !important;
        opacity: 1 !important;
        pointer-events: auto !important;
        position: fixed !important;
        top: 10px !important;
        transform: none !important;
        visibility: visible !important;
        width: 38px !important;
        z-index: 100000 !important;
    }

    .hero {
        border-radius: 16px;
        margin-bottom: 16px;
        padding: 24px 20px;
    }

    .hero h1 {
        font-size: 1.55rem;
        line-height: 1.25;
    }

    .hero p {
        font-size: 0.84rem;
        line-height: 1.7;
    }

    [data-testid="stRadio"] div[role="radiogroup"] {
        overflow-x: auto;
        flex-wrap: nowrap;
        justify-content: flex-start;
    }

    [data-testid="stRadio"] div[role="radiogroup"] label {
        flex: 0 0 auto;
        min-height: 36px;
        padding: 0 10px;
        white-space: nowrap;
    }

    .card {
        padding: 16px;
    }
}

/* ============================== */
/*  CARDS                         */
/* ============================== */
.card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    padding: 24px;
    box-shadow: var(--shadow);
    transition: box-shadow 0.2s, transform 0.2s;
}
.card:hover { box-shadow: var(--shadow-md); transform: translateY(-1px); }
.card.accent { border-left: 4px solid var(--brand-500); }
.card.warn  { border-left: 4px solid var(--accent-500); }
.card.danger { border-left: 4px solid var(--danger-500); }
.card.success { border-left: 4px solid #10b981; }

/* ============================== */
/*  ALERT BLOCKS                  */
/* ============================== */
.alert {
    border-radius: var(--radius);
    padding: 12px 16px;
    margin: 6px 0;
    font-size: 0.88rem;
    line-height: 1.6;
}
.alert.red    { background: var(--danger-50);  border: 1px solid #fecdd3; color: #9f1239; }
.alert.amber  { background: var(--accent-50);  border: 1px solid #fde68a; color: #92400e; }
.alert.green  { background: var(--success-50); border: 1px solid #a7f3d0; color: #065f46; }
.alert.blue   { background: var(--brand-50);   border: 1px solid #bae6fd; color: #075985; }

/* ============================== */
/*  QUOTE BOX                     */
/* ============================== */
.quote-box {
    background: linear-gradient(135deg, #f0f9ff, #ecfdf5);
    border: 1px solid rgba(14, 165, 233, 0.22);
    border-radius: var(--radius);
    padding: 12px 13px;
    margin: 8px 0;
    font-size: 0.82rem;
    color: #075985;
    line-height: 1.62;
    box-shadow: var(--shadow-sm);
}
.quote-box .label {
    font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.03em;
    color: var(--brand-600); margin-bottom: 5px; font-weight: 750;
}
.quote-box strong {
    color: #075985;
    font-weight: 800;
}
.quote-box.green-light {
    background: #ecfdf5; border-color: #6ee7b7; color: #065f46;
}
.quote-box.green-light strong {
    color: #065f46;
}

/* ============================== */
/*  BUTTONS                       */
/* ============================== */
.stButton > button {
    border-radius: var(--radius-sm) !important;
    font-weight: 600 !important;
    transition: all 0.15s !important;
    border: none !important;
    font-size: 0.9rem !important;
    padding: 10px 24px !important;
}
.stButton > button:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(0,0,0,0.1) !important;
}
.stButton > button:active { transform: translateY(0); }
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #0284c7, #0369a1) !important;
    color: white !important;
}
.stButton > button[kind="primary"]:hover {
    box-shadow: 0 6px 20px rgba(2,132,199,0.35) !important;
}
.stButton > button[kind="secondary"] {
    background: white !important;
    border: 2px solid var(--border) !important;
    color: var(--text) !important;
}

/* Game choice buttons */
.game-btn {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 12px 20px;
    border-radius: 100px;
    font-weight: 600; font-size: 0.9rem;
    cursor: pointer;
    transition: all 0.2s;
    text-decoration: none;
    border: 2px solid var(--border);
    background: white;
    color: var(--text);
}
.game-btn:hover {
    border-color: var(--brand-400);
    box-shadow: 0 4px 16px rgba(2,132,199,0.12);
    transform: translateY(-2px);
    color: var(--brand-700);
}
.game-btn.selected {
    border-color: var(--brand-500);
    background: var(--brand-50);
    color: var(--brand-700);
}

/* ============================== */
/*  NAVIGATION                    */
/* ============================== */
[data-testid="stRadio"] div[role="radiogroup"] {
    align-items: center;
    background: var(--bg-card);
    border-radius: var(--radius);
    border: 1px solid var(--border);
    display: flex;
    flex-wrap: wrap;
    gap: 5px;
    padding: 5px;
    box-shadow: var(--shadow-sm);
}

[data-testid="stRadio"] div[role="radiogroup"] label {
    align-items: center;
    background: transparent;
    border-radius: var(--radius-sm);
    color: var(--text-secondary);
    cursor: pointer;
    display: inline-flex;
    min-height: 38px;
    padding: 0 12px;
    transition: all 0.15s;
}

[data-testid="stRadio"] div[role="radiogroup"] label:hover {
    background: #f8fafc;
    color: var(--brand-700);
}

[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) {
    background: white;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    color: var(--brand-700);
    font-weight: 750;
}

[data-testid="stRadio"] div[role="radiogroup"] label > div:first-child {
    display: none;
}

/* ============================== */
/*  EXPANDER — minimal, avoid text duplication       */
/* ============================== */
section[data-testid="stExpander"] {
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
    margin-bottom: 8px !important;
    overflow: hidden;
}
section[data-testid="stExpander"] > div:first-child {
    background: white !important;
    border-radius: var(--radius) !important;
}

/* ============================== */
/*  METRICS                       */
/* ============================== */
[data-testid="stMetric"] {
    background: white !important;
    border: 1px solid var(--border) !important;
    border-radius: var(--radius) !important;
    padding: 14px 18px !important;
    box-shadow: var(--shadow-sm) !important;
}
[data-testid="stMetric"] label {
    color: var(--text-tertiary) !important;
    font-size: 0.7rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.05em !important;
}

/* ============================== */
/*  GAME — Chat UI                */
/* ============================== */
.game-chat {
    max-width: 700px;
    margin: 0 auto;
    padding: 20px 0;
}
.game-msg {
    display: flex;
    gap: 12px;
    margin-bottom: 20px;
    animation: slideUp 0.35s ease-out;
}
.game-msg .avatar {
    width: 40px; height: 40px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 1.2rem;
    flex-shrink: 0;
}
.game-msg.advisor .avatar { background: linear-gradient(135deg, #0284c7, #0369a1); }
.game-msg.player .avatar { background: #e2e8f0; }
.game-msg .bubble {
    background: white;
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 14px 18px;
    max-width: 85%;
    box-shadow: var(--shadow-sm);
    font-size: 0.92rem;
    line-height: 1.65;
}
.game-msg.advisor .bubble {
    border-bottom-left-radius: 4px;
    border-left: 3px solid var(--brand-500);
}
.game-msg.player .bubble {
    border-bottom-right-radius: 4px;
    background: #f8fafc;
}
.game-choices {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin: 12px 0 20px 52px;
}
.game-end {
    text-align: center;
    padding: 32px 20px;
    animation: popIn 0.5s ease-out;
}
.game-end .end-icon { font-size: 4rem; margin-bottom: 12px; }
.game-end .end-title {
    font-size: 1.3rem; font-weight: 800; margin-bottom: 8px;
}
.game-end .end-quote {
    font-size: 1rem; color: var(--text-secondary);
    font-style: italic; margin-bottom: 16px;
    line-height: 1.6;
}

@keyframes slideUp {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
}
@keyframes popIn {
    from { opacity: 0; transform: scale(0.9); }
    to   { opacity: 1; transform: scale(1); }
}

/* ============================== */
/*  FOOTER                        */
/* ============================== */
.app-footer {
    text-align: center; padding: 20px;
    color: var(--text-tertiary); font-size: 0.75rem;
    line-height: 1.8; border-top: 1px solid var(--border);
    margin-top: 32px;
}
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
#  Easter Egg Data
# ═══════════════════════════════════════════════════════════════

QUOTES: list[tuple[str, str, str]] = [
    ("🏗️", "土木劝退", "基建红利吃完了。你家不是搞工程的——**打晕也别报**。"),
    ("📰", "新闻劝退", "孩子非要报新闻学，我一定把他打晕！80%毕业生没从事本行业——**闭着眼睛摸一个都比新闻强**。"),
    ("📖", "文科真相", "文科≈服务业。薪资天花板天然低，出来大概率行政/人事/运营——**不是歧视，是就业价格信号**。"),
    ("🏫", "大专真相", "三百多分上大专，**手艺比文凭值钱**。高级蓝领薪资吊打本科文科生。"),
    ("💰", "金融真相", "头部吃肉底层喝风。普通家庭学金融=银行网点卖理财/办信用卡——**销售预备役，不是华尔街**。"),
    ("🧪", "四大天坑", "生化环材——不读博等于白学，读了博供需严重失衡。**成材时间太长，普通家庭支撑不起**。"),
    ("🗣️", "英语劝退", "英语只是工具，不是一个专业！GPT翻译已超大部分本科生水平——**死得最透的专业没有之一**。"),
    ("🩺", "医学真相", "5+3+X年，开始挣钱时30岁了。**劝人学医天打雷劈**——但熬出来就是铁饭碗。前提：熬得住。"),
    ("👩‍🏫", "师范真相", "新生儿腰斩：2023出生902万 vs 2016年1786万。**编制只减不增**。三四年后需求高峰就过了。"),
    ("⚖️", "法学真相", "法考通过率10-15%。**没过法考=法学本科白学**。大后期专业——30岁前需要家里养着。"),
    ("🎨", "艺术劝退", "四年多花十几万，80%毕业后转行。有钱人叫**追求理想**，没钱人叫**赌博**——区别是前者输得起。"),
    ("🏨", "水专业", "酒店管理、旅游管理——**专科都能干，花四年本科学费学不值得**。高中毕业培训两周上岗。"),
    ("📦", "万金油", "工商管理、市场营销——**万金油等于没专业**。四年什么都会一点什么都不精。"),
    ("🏛️", "阶级现实", "家里有矿随便学。普通家庭：**先活下来再谈理想**。学校跟你四年，专业跟你一辈子。"),
    ("🏢", "500强真相", "500强都说学历不重要，但**他们不会去齐齐哈尔大学招聘**。企业用真金白银投票。"),
    ("💻", "计算机", "市场需求大、中位数高。但注意：**AI替代低端编码，替代不了算法架构**。学计算机+AI=未来方向。"),
    ("⚡", "电气工程", "电网电站得有人管。**AI替代不了爬电线杆的**。央企国企通道稳定——普通家庭稳妥赛道。"),
    ("🏙️", "城市铁律", "**产业在哪人就去哪**。金融在上海深圳，互联网在北上深杭。在哪上学大概率在哪就业。"),
    ("⏰", "选择>努力", "同一分数段四年后收入差几倍——**区别在当初选了不同方向**。方向错了，努力打五折。"),
]

EASTER_EGG_MAP: dict[str, int] = {
    "土木":0,"建筑":0,"工程管理":0,"道桥":0,"城建":0,"房地产":0,
    "新闻":1,"传播":1,"传媒":1,"广告":1,"广电":1,"编辑":1,"出版":1,
    "文科":2,"文史":2,"中文":2,"历史":2,"哲学":2,"考古":2,"社会":2,"行政":2,"人类学":2,"国学":2,
    "金融":4,"经济":4,"财经":4,"投资":4,"保险":4,"证券":4,"基金":4,"银行":4,
    "生物":5,"化学":5,"环境":5,"材料":5,"生化环材":5,"生态":5,"海洋":5,"化工":5,"高分子":5,
    "英语":6,"翻译":6,"外语":6,"日语":6,"韩语":6,"小语种":6,"德语":6,"法语":6,"俄语":6,"西班牙":6,"阿拉伯":6,
    "艺术":10,"美术":10,"音乐":10,"设计":10,"舞蹈":10,"表演":10,"编导":10,"摄影":10,"雕塑":10,"书法":10,"服装":10,
    "酒店":11,"旅游":11,"会展":11,"导游":11,"航空服务":11,
    "市场":12,"营销":12,"工商":12,"电商":12,"商务":12,"管理":12,"企管":12,"文秘":12,
    "医学":-2,"临床":-2,"口腔":-2,"中医":-2,"护理":-2,"药学":-2,"麻醉":-2,"影像":-2,"康复":-2,"兽医":-2,
    "师范":-2,"教师":-2,"教育":-2,"幼师":-2,"小学教育":-2,"特教":-2,
    "法学":-2,"法律":-2,"律师":-2,"知识产权":-2,"政治学":-2,
    "计算机":-1,"软件":-1,"人工智能":-1,"数据":-1,"网络安全":-1,"物联网":-1,"信息":-1,
    "电气":-1,"自动化":-1,"机械":-1,"能源":-1,"电力":-1,
    "会计":-1,"审计":-1,"财务管理":-1,"统计":-1,
    "通信":-1,"电子":-1,"集成电路":-1,"微电子":-1,"半导体":-1,"芯片":-1,
    "数学":-1,"物理":-1,
    "交通":-1,"航空航天":-1,"船舶":-1,
}

PAGE_LABELS = [
    "📝 画像·报告", "📊 分析报告", "📋 草案·体检",
    "🧰 工具箱", "🎮 选专业闯关",
]
PAGE_REPORT = PAGE_LABELS[1]

# ═══════════════════════════════════════════════════════════════
#  Session State
# ═══════════════════════════════════════════════════════════════

DEFAULTS = {
    "report": None, "drafts": [],
    "generation_count": 0, "api_key_set": False,
    "deepseek_api_key": "", "local_check": None, "ai_check": None,
    "quote_idx": random.randint(0, len(QUOTES)-1),
    "active_page": PAGE_LABELS[0], "nav_version": 0,
    "report_just_generated": False,
    # Game state
    "game_started": False, "game_step": 0, "game_history": [],
    "game_gender": None, "game_wealth": None, "game_score": None,
    "game_major": None,
}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

def _remaining() -> int:
    return max(0, MAX_GENERATIONS - st.session_state.generation_count)


def _inline_markdown(text: str) -> str:
    """Render simple inline emphasis inside HTML cards without changing words."""
    parts = html.escape(text or "").split("**")
    rendered: list[str] = []
    for i, part in enumerate(parts):
        rendered.append(f"<strong>{part}</strong>" if i % 2 else part)
    return "".join(rendered)


def _default_batch(province_rules: dict) -> str:
    batches = province_rules.get("batches", []) if province_rules else []
    if not batches:
        return ""
    return batches[min(1, len(batches) - 1)]


def _current_profile_context(province_rules: dict) -> dict:
    return {
        "exam_year": st.session_state.get("profile_exam_year", "2025"),
        "score": st.session_state.get("profile_score", 560),
        "rank": st.session_state.get("profile_rank", ""),
        "division_str": st.session_state.get("profile_division_str", "未提供"),
        "batch": st.session_state.get("profile_batch", _default_batch(province_rules)),
        "budget": st.session_state.get("profile_budget", "1-2万/年"),
        "accept_private": st.session_state.get("profile_accept_private", False),
        "accept_sino": st.session_state.get("profile_accept_sino", False),
        "city_pref": st.session_state.get("profile_city_pref", ""),
        "major_pref": st.session_state.get("profile_major_pref", ""),
        "career_goal": st.session_state.get("profile_career_goal", ""),
    }

# ═══════════════════════════════════════════════════════════════
#  Sidebar
# ═══════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## ❄️ 雪碧")
    st.caption("就业数据反推 · 中位数看真相")

    # ---- API Key: server-side or user-provided ----
    env_key = os.getenv("DEEPSEEK_API_KEY", "")
    server_deployed = bool(env_key)

    if server_deployed:
        # 服务端已配置 API Key → 用户无需填写
        st.session_state.api_key_set = True
        os.environ.setdefault("DEEPSEEK_API_KEY", env_key)
        st.markdown(
            '<div style="font-size:0.8rem;color:#10b981;font-weight:600;padding:4px 0;">'
            '🟢 服务已就绪 · 无需配置</div>',
            unsafe_allow_html=True,
        )
    else:
        # 本地/自部署模式 → 用户需要填入自己的 Key
        with st.expander("🔑 API 设置", expanded=not st.session_state.api_key_set):
            if st.session_state.api_key_set:
                st.caption("🟢 API 已就绪")
            else:
                st.caption("🔴 请设置 API Key")

            api_key = st.text_input(
                "DeepSeek API Key",
                type="password",
                value=st.session_state.deepseek_api_key,
                placeholder="sk-…",
                help="仅保存在当前会话。",
                label_visibility="collapsed" if st.session_state.api_key_set else "visible",
            )
            if api_key:
                os.environ["DEEPSEEK_API_KEY"] = api_key
                st.session_state.deepseek_api_key = api_key
                st.session_state.api_key_set = True

    # ---- Model selector (always available) ----
    current = os.getenv("LLM_PROVIDER", "deepseek")
    providers = get_available_providers()
    chosen = st.selectbox(
        "模型",
        providers,
        index=providers.index(current) if current in providers else 0,
        label_visibility="collapsed" if server_deployed else "visible",
    )
    if chosen != current:
        os.environ["LLM_PROVIDER"] = chosen

    rem = _remaining()
    c = "#10b981" if rem > 3 else ("#f59e0b" if rem > 0 else "#ef4444")
    st.markdown(
        f'<div style="font-size:0.8rem;color:{c};font-weight:600;">'
        f'配额 {rem}/{MAX_GENERATIONS} · {chosen}</div>',
        unsafe_allow_html=True,
    )

    store = get_config_store()
    provinces = store.list_provinces()
    names = [p["province_name"] for p in provinces]
    selected_name = st.selectbox("📍 省份", names, index=0)
    slug = store.get_slug_for_name(selected_name) or ""
    province = store.get_province(slug)
    if province:
        st.caption(f"{province['exam_mode']} · {province['volunteer_unit']} · {len(province.get('batches',[]))}批次")

    st.divider()
    idx = st.session_state.quote_idx
    icon, title, quote = QUOTES[idx]
    st.markdown(f'<div class="quote-box"><div class="label">⚡ {icon} {title}</div>{_inline_markdown(quote)}</div>', unsafe_allow_html=True)
    if st.button("🔄 换一条", use_container_width=True):
        st.session_state.quote_idx = (idx + 1) % len(QUOTES)
        st.rerun()

    st.divider()
    st.caption("⚠️ 非官方产品，仅供信息整理参考。\n以省考试院、阳光高考网和招生章程为准。\n\n❄️ 雪碧 v0.3 · MIT")

# ═══════════════════════════════════════════════════════════════
#  Province gate
# ═══════════════════════════════════════════════════════════════

if not province:
    st.warning("请在侧边栏选择省份")
    st.stop()

# ═══════════════════════════════════════════════════════════════
#  Hero
# ═══════════════════════════════════════════════════════════════

st.markdown(f"""
<div class="hero">
    <h1>❄️ 雪碧 · 高考志愿决策助手</h1>
    <p>
        💬 "学习是你这辈子最简单的事，没有之一。" &nbsp;|&nbsp;
        "你拿什么跟人抢？"<br>
        🏠 "家里没矿先吃饱饭，别谈理想。" &nbsp;|&nbsp;
        📖 "文科≈服务业，不是歧视是价格信号。" &nbsp;|&nbsp;
        🏗️ "打晕也别报土木。"<br>
        👊 "同学你成绩单发紫可能是分不好——你报不过我你信吗？"
    </p>
    <div class="sub">数据说话 · 不灌鸡汤 · 中位数看真相</div>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════
#  Page Navigation
# ═══════════════════════════════════════════════════════════════

if st.session_state.active_page not in PAGE_LABELS:
    st.session_state.active_page = PAGE_LABELS[0]

nav_key = f"page_nav_{st.session_state.nav_version}"
active_page = st.radio(
    "页面",
    PAGE_LABELS,
    index=PAGE_LABELS.index(st.session_state.active_page),
    horizontal=True,
    label_visibility="collapsed",
    key=nav_key,
)
st.session_state.active_page = active_page
report = st.session_state.report

# ═══════════════════════════════════════════════════════════════
#  TAB 1 — 画像·生成报告
# ═══════════════════════════════════════════════════════════════

if active_page == PAGE_LABELS[0]:
    with st.expander("💡 灵魂三问 — 分析前必过的三关", expanded=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(
                '<div class="card" style="text-align:center;padding:18px;">'
                '<div style="font-size:2rem;">🏠</div>'
                '<div style="font-weight:700;color:#0369a1;font-size:0.95rem;">第一问：家里什么条件？</div>'
                '<div style="font-size:0.78rem;color:#5f6b7a;margin-top:6px;line-height:1.5;">'
                '父母做什么的、年收入、<br>有没有行业资源、<br>能不能供到三十岁不挣钱</div>'
                '</div>', unsafe_allow_html=True)
        with c2:
            st.markdown(
                '<div class="card" style="text-align:center;padding:18px;">'
                '<div style="font-size:2rem;">📊</div>'
                '<div style="font-weight:700;color:#0369a1;font-size:0.95rem;">第二问：位次在哪？</div>'
                '<div style="font-size:0.78rem;color:#5f6b7a;margin-top:6px;line-height:1.5;">'
                '分数每年波动，位次是硬通货。<br>没位次先去查一分一段表</div>'
                '</div>', unsafe_allow_html=True)
        with c3:
            st.markdown(
                '<div class="card" style="text-align:center;padding:18px;">'
                '<div style="font-size:2rem;">🎯</div>'
                '<div style="font-weight:700;color:#0369a1;font-size:0.95rem;">第三问：想干什么？</div>'
                '<div style="font-size:0.78rem;color:#5f6b7a;margin-top:6px;line-height:1.5;">'
                '从目标倒推今天选什么。<br>说不清就先选通用性强的</div>'
                '</div>', unsafe_allow_html=True)

    with st.expander("📖 分析方法论 & 示例对话", expanded=False):
        st.caption("**四步框架**：灵魂三问 → 就业倒推 → 四把尺子 → 红灯预警")
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("""
**👤 560分河南理科，想学金融？**

🎯 停停停！先别金融——家里是做金融的吗？没有？那慎重。

你去BOSS直聘看看金融毕业生中位数去了哪——不是高盛，是家门口银行网点卖理财。这个分数，**计算机或电气工程**。
            """)
        with col_b:
            st.markdown("""
**👤 家里没钱，想学艺术？**

🎯 **先谋生，再谋爱。** 艺术四年多花十几万，80%转行。有钱人叫追求理想，没钱人叫赌博——区别是前者输得起。

**👤 AI时代，推荐的专业还靠谱吗？**

🎯 临床医学——AI再牛你敢让机器人开刀吗？电气工程——电网电站得有人爬电线杆。基本盘没变。
            """)

    st.divider()
    st.markdown("### 📋 考生基本信息")

    c1, c2, c3 = st.columns(3)
    with c1:
        exam_year = st.selectbox("高考年份", ["2025", "2026", "2027"], index=0, key="profile_exam_year")
        score = st.number_input("高考分数", 100, 750, 560, step=1, key="profile_score")
    with c2:
        rank = st.text_input("位次/排名 ⚠️必填", placeholder="如 15234", help="省内排名。不填分析准确度大幅降低。", key="profile_rank")
    with c3:
        subj = store.get_subject_options(slug)
        if subj["type"] == "3+3":
            sel = st.multiselect("选考科目（任选3门）", subj["options"], default=subj["options"][:3], max_selections=3, key="profile_subjects_3_3")
            division_str = "、".join(sel) if sel else "未选择"
        elif subj["type"] == "3+1+2":
            first = st.selectbox("首选科目", subj["first"], key="profile_first_subject")
            second = st.multiselect("再选科目（选2门）", subj["second"], default=subj["second"][:2], max_selections=2, key="profile_second_subjects")
            division_str = f"首选{first}，再选{'、'.join(second)}" if second else f"首选{first}"
        else:
            division_str = st.selectbox("科类", subj.get("divisions", ["文史类", "理工类"]), key="profile_division")
        st.session_state.profile_division_str = division_str

    c1, c2, c3 = st.columns(3)
    with c1:
        batches = province.get("batches", [])
        current_batch = st.session_state.get("profile_batch")
        batch_index = batches.index(current_batch) if current_batch in batches else min(1, len(batches)-1) if batches else 0
        batch = st.selectbox("批次", batches, index=batch_index, key="profile_batch")
    with c2:
        budget = st.selectbox("家庭年学费预算 💰", ["1万以下/年","1-2万/年","2-5万/年","5-10万/年","10万以上/年","不限"], index=1, key="profile_budget")
    with c3:
        accept_private = st.checkbox("可接受民办院校", value=False, key="profile_accept_private")
        accept_sino = st.checkbox("可接受中外合作", value=False, key="profile_accept_sino")

    st.divider()
    st.markdown("### 🎯 偏好与目标")

    pc1, pc2, pc3 = st.columns(3)
    city_pref = pc1.text_input("🏙️ 城市偏好", placeholder="如：北京、长三角、不限", key="profile_city_pref")
    major_pref = pc2.text_input("📚 专业偏好", placeholder="如：计算机类、医学类、不限", key="profile_major_pref")
    career_goal = pc3.text_input("🎯 就业倾向", placeholder="如：考公、互联网、考研", key="profile_career_goal")

    # Easter egg triggers
    if major_pref:
        pref_lower = major_pref.lower()
        triggered = None
        for keyword, idx in EASTER_EGG_MAP.items():
            if keyword.lower() in pref_lower:
                triggered = idx; break
        if triggered is not None and triggered >= 0:
            icon, title, quote = QUOTES[triggered]
            st.markdown(f'<div class="quote-box"><div class="label">⚡ 旁白：{icon} {title}</div>{_inline_markdown(quote)}</div>', unsafe_allow_html=True)
        elif triggered == -2:
            st.markdown(f'<div class="quote-box" style="background:#fffbeb;border-color:#fde68a;color:#92400e;"><div class="label" style="color:#b45309;">🟡 黄灯 — 条件允许可以选，条件不够三思</div>这个方向前途不差，但前提苛刻——能不能供、能不能熬、能不能考过关键考试。<strong>想清楚再跳。</strong></div>', unsafe_allow_html=True)
        elif triggered == -1:
            st.markdown(f'<div class="quote-box green-light"><div class="label" style="color:#065f46;">✅ 绿灯方向</div>选得对。但也要看院校层次和城市——同专业不同学校，四年后差好几倍。</div>', unsafe_allow_html=True)

        # Combo easter eggs
        if any(kw in pref_lower for kw in ["艺术","美术","音乐","舞蹈","表演","摄影"]):
            st.markdown('<div class="alert red">🎯 <strong>双重暴击</strong>：艺术+预算有限。四年多花十几万，80%转行。有钱人叫追求理想，没钱人叫<b>赌博</b>——区别是前者输得起。<br><em>先谋生，再谋爱。</em></div>', unsafe_allow_html=True)
        if any(kw in pref_lower for kw in ["中文","历史","哲学","社会","新闻","英语"]) and ("1万" in budget or "2万" in budget):
            st.markdown('<div class="alert amber">⚠️ <strong>文科+预算紧张</strong>：文科出来大概率服务业。要破局：①考公考编 ②叠加硬技能。<br><em>家里没矿别谈理想，先吃饱饭。</em></div>', unsafe_allow_html=True)
        if score < 400 and any(kw in pref_lower for kw in ["管理","商务","市场","英语","文秘","旅游","酒店"]):
            st.markdown('<div class="alert red">💀 <strong>最惨组合</strong>：大专分+文科水专业=毕业即失业。大专最怕读"听起来像本科"的文科——两头不靠。<b>手艺比文凭值钱。</b></div>', unsafe_allow_html=True)
        if score >= 620 and any(kw in pref_lower for kw in ["土木","建筑","新闻","英语","生物","化学","环境","材料"]):
            st.markdown('<div class="alert amber">🤔 <strong>高分选劝退专业？</strong>你考这么高就为了去中位数5500的行业？你有选择权，别浪费。<b>方向比分数重要。</b></div>', unsafe_allow_html=True)

    st.divider()
    gc1, gc2, gc3 = st.columns([1, 2, 1])
    with gc2:
        rem = _remaining()
        go = st.button("🔍 生成分析报告", type="primary", disabled=rem <= 0, use_container_width=True)
        st.caption(f"消耗 1 次 · 剩余 {rem}/{MAX_GENERATIONS}")

    if go:
        if st.session_state.generation_count == 0:
            st.info("⚠️ 免责声明：本报告由 AI 基于公开就业数据生成，仅供信息整理参考。请以官方文件为准。")
        with st.status("🏠问家境→📊查位次→💼翻就业数据→🎯给判断…", expanded=False) as status:
            try:
                advisor = get_advisor()
                report = advisor.generate({
                    "province": selected_name, "year": exam_year, "score": score,
                    "rank": rank or None, "division_or_subjects": division_str, "batch": batch,
                    "budget": budget, "accept_private": accept_private,
                    "accept_sino_foreign": accept_sino, "city_preference": city_pref or None,
                    "major_preference": major_pref or None, "career_goal": career_goal or None,
                }, province)
                st.session_state.report = report
                st.session_state.generation_count += 1
                st.session_state.active_page = PAGE_REPORT
                st.session_state.nav_version += 1
                st.session_state.report_just_generated = True
                status.update(label="✅ 报告生成完成", state="complete", expanded=False)
                st.rerun()
            except Exception:
                status.update(label="分析暂不可用", state="error", expanded=False)
                st.error("分析暂不可用，请检查 API Key 或稍后重试")


# ═══════════════════════════════════════════════════════════════
#  TAB 2 — 分析报告
# ═══════════════════════════════════════════════════════════════

if active_page == PAGE_LABELS[1]:
    if st.session_state.report_just_generated:
        st.toast("✅ 报告生成完成")
        st.session_state.report_just_generated = False
    if not report:
        st.info("👈 请先在「📝 画像·报告」填写信息并生成报告")
    else:
        pos = report.get("positioning", {})
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("🎯 定位", pos.get("summary", "—"))
        m2.metric("📊 竞争力", pos.get("competitive_level", "—"))
        conf = pos.get("confidence", "low")
        m3.metric("🎯 置信度", f"{'🟢' if conf=='high' else '🟠' if conf=='medium' else '🔴'} {conf}")
        m4.metric("📈 分数段", pos.get("score_range", "—"))

        st.divider()
        st.subheader("🎯 冲·稳·保·垫")
        st.caption("四档拉开，别堆一起。全堆一档，一个滑档全完蛋。")

        strategy = report.get("strategy", {})
        sc1, sc2, sc3, sc4 = st.columns(4)
        for col, (label, key, emoji, color) in zip(
            [sc1,sc2,sc3,sc4],
            [("冲刺","rush","🔴","#e11d48"),("稳妥","match","🟡","#d97706"),
             ("保底","safe","🟢","#10b981"),("垫底","backup","🔵","#3b82f6")],
        ):
            with col:
                items = strategy.get(key, [])
                items_html = "".join(f'<div style="padding:5px 0;border-bottom:1px solid #f1f5f9;font-size:0.84rem;">{x}</div>' for x in (items or ["（待分析）"]))
                st.markdown(f'<div class="card" style="border-top:3px solid {color};padding:16px;"><div style="font-weight:700;color:{color};margin-bottom:8px;">{emoji} {label} ({len(items)})</div>{items_html}</div>', unsafe_allow_html=True)

        st.divider()
        ca, cb = st.columns(2)
        with ca:
            st.subheader("📚 专业建议")
            for m in report.get("major_advice", []):
                with st.expander(f"📘 {m.get('direction','')}", expanded=len(report.get("major_advice",[]))==1):
                    st.markdown(f"**为什么适合**：{m.get('fit_reason','')}")
                    if m.get("market_outlook"): st.markdown(f"**就业中位画像**：{m['market_outlook']}")
                    if m.get("risk"): st.markdown(f'<div class="alert red"><strong>⚠️ 风险</strong>：{m["risk"]}</div>', unsafe_allow_html=True)
                    if m.get("verification_needed"): st.caption(f"📋 自己去查：{m['verification_needed']}")
        with cb:
            st.subheader("🏙️ 城市建议")
            for c in report.get("city_advice", []):
                st.markdown(f'<div class="card accent" style="margin-bottom:10px;padding:14px;"><strong>{c.get("city_or_region","")}</strong><br><span style="font-size:0.85rem;color:#5f6b7a;">{c.get("reason","")}</span>' + (f'<br><span style="font-size:0.8rem;color:#b45309;">⚠️ {c["caveat"]}</span>' if c.get("caveat") else "") + '</div>', unsafe_allow_html=True)

        st.divider()
        rc1, rc2 = st.columns(2)
        with rc1:
            st.subheader("⚠️ 风险提醒")
            for r in report.get("risk_warnings", []):
                st.markdown(f'<div class="alert red">{r}</div>', unsafe_allow_html=True)
            if not report.get("risk_warnings"): st.caption("✅ 未发现特别风险")
        with rc2:
            st.subheader("✅ 核验清单")
            for i, item in enumerate(report.get("verification_checklist", []), 1):
                st.markdown(f'<div style="padding:4px 0;font-size:0.88rem;"><span style="color:#0284c7;font-weight:700;">{i}.</span> {item}</div>', unsafe_allow_html=True)

        st.divider()
        st.markdown('<div class="card accent" style="text-align:center;padding:20px;"><div style="font-size:0.82rem;color:#5f6b7a;margin-bottom:6px;">⏰ 十年后压迫测试</div><div style="font-size:1.05rem;font-weight:700;color:#1a1d23;">你能不能接受十年后，当年分数不如你的人，<br>因为选对了方向，挣得比你多？</div><div style="font-size:0.78rem;color:#8b95a5;margin-top:8px;">能接受→选什么都行 &nbsp;|&nbsp; 不能→再掂量掂量</div></div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════
#  TAB 3 — 志愿草案·体检
# ═══════════════════════════════════════════════════════════════

if active_page == PAGE_LABELS[2]:
    ctx = _current_profile_context(province)
    drafts: list[DraftEntry] = st.session_state.drafts

    with st.expander("➕ 添加候选志愿", expanded=len(drafts)==0):
        d1, d2, d3 = st.columns(3)
        ds = d1.text_input("学校名称", key="ds", placeholder="北京工业大学")
        dm = d1.text_input("专业/专业组", key="dm", placeholder="计算机类")
        dc = d2.text_input("城市", key="dc", placeholder="北京")
        dt = d2.selectbox("档位", ["冲","稳","保","垫"], key="dt")
        df = d3.text_input("学费(元/年)", placeholder="5000", key="df")
        dn = d3.text_input("备注/来源", placeholder="官方数据出处", key="dn")
        if st.button("➕ 添加", use_container_width=True):
            if ds and dm:
                st.session_state.drafts.append(DraftEntry(school=ds.strip(), major=dm.strip(), city=dc.strip() or "未知", tuition=df.strip() or "未知", tier=dt, note=dn.strip() or ""))
                st.rerun()
            else:
                st.warning("学校名称和专业必填")

    if not drafts:
        st.info("📋 暂无志愿草案。点击上方添加。建议覆盖冲/稳/保/垫四个档位。")
    else:
        tiers_present = {d.tier for d in drafts}
        missing = [t for t in ["保","垫"] if t not in tiers_present]
        st.markdown(f'<div class="card" style="display:flex;align-items:center;gap:20px;padding:14px 20px;margin-bottom:14px;"><div style="font-weight:700;">📋 共 {len(drafts)} 条</div><div style="font-size:0.85rem;color:#5f6b7a;">覆盖：{"、".join(sorted(tiers_present)) if tiers_present else "无"}</div>' + (f'<div style="font-size:0.82rem;color:#e11d48;font-weight:600;">⚠️ 缺：{"、".join(missing)}</div>' if missing else '<div style="font-size:0.82rem;color:#10b981;">✅ 档位完整</div>') + '</div>', unsafe_allow_html=True)

        tier_emoji = {"冲":"🔴","稳":"🟡","保":"🟢","垫":"🔵"}
        tier_color = {"冲":"#e11d48","稳":"#d97706","保":"#10b981","垫":"#3b82f6"}
        for i, d in enumerate(drafts):
            cols = st.columns([2.5,2,1.5,0.8,1.2,0.5])
            cols[0].markdown(f"**{d.school}**")
            cols[1].caption(d.major)
            cols[2].caption(d.city)
            cols[3].markdown(f'<span style="color:{tier_color.get(d.tier)};font-weight:700;">{tier_emoji.get(d.tier,"")} {d.tier}</span>', unsafe_allow_html=True)
            cols[4].caption(d.tuition)
            if cols[5].button("✕", key=f"del{i}"):
                st.session_state.drafts.pop(i); st.rerun()

        st.divider()
        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            if st.button("🔍 本地体检（免费）", use_container_width=True):
                st.session_state.local_check = check_draft_local(drafts, {"budget":ctx["budget"],"rank":ctx["rank"],"division_or_subjects":ctx["division_str"],"accept_private":ctx["accept_private"]})
            if st.session_state.local_check:
                with st.expander("📋 体检报告", expanded=True):
                    st.markdown(format_check_report(st.session_state.local_check))
        with ac2:
            if st.button("🤖 AI 点评", use_container_width=True, disabled=not(_remaining()>0 and len(drafts)>0)):
                with st.spinner("AI 点评中…"):
                    try:
                        ds_text = "\n".join(f"- {d.school}/{d.major}/{d.city}/{d.tuition}/{d.tier}" for d in drafts)
                        advisor = get_advisor()
                        st.session_state.ai_check = advisor.generate({
                            "province":selected_name,"year":ctx["exam_year"],"score":ctx["score"],"rank":ctx["rank"] or "未提供",
                            "division_or_subjects":ctx["division_str"],"batch":ctx["batch"],"budget":ctx["budget"],
                            "accept_private":ctx["accept_private"],"accept_sino_foreign":ctx["accept_sino"],
                            "city_preference":ctx["city_pref"] or None,
                            "major_preference":f"以下是志愿草案，请逐条点评：\n{ds_text}",
                            "career_goal":ctx["career_goal"] or "检查梯度、专业就业一致性、城市匹配度",
                        }, province)
                        st.session_state.generation_count += 1
                    except Exception:
                        st.error("AI 点评暂不可用")
            if st.session_state.ai_check:
                with st.expander("🤖 AI 点评", expanded=True):
                    ai = st.session_state.ai_check
                    st.markdown(f"**定位**：{ai.get('positioning',{}).get('summary','—')}")
                    for r in ai.get("risk_warnings",[]):
                        st.markdown(f'<div class="alert red">{r}</div>', unsafe_allow_html=True)
        with ac3:
            if st.button("📋 导出 Markdown", use_container_width=True):
                md = _export(selected_name, {"year":ctx["exam_year"],"score":ctx["score"],"rank":ctx["rank"],"division":ctx["division_str"],"batch":ctx["batch"],"budget":ctx["budget"],"city_pref":ctx["city_pref"],"major_pref":ctx["major_pref"],"career":ctx["career_goal"]}, report, drafts, st.session_state.get("local_check"))
                st.download_button("⬇ 下载 .md", md, f"高考志愿_{selected_name}_{ctx['exam_year']}.md", mime="text/markdown")
                with st.expander("📄 预览", expanded=False):
                    st.text_area("Markdown", md, height=300, key="md_preview")


# ═══════════════════════════════════════════════════════════════
#  TAB 4 — 工具箱
# ═══════════════════════════════════════════════════════════════

if active_page == PAGE_LABELS[3]:
    st.markdown("### 🧰 零成本工具箱")

    tt1, tt2 = st.columns(2)

    with tt1:
        st.markdown("#### 💼 就业倒推速查")
        target = st.selectbox("目标行业/岗位", [
            "选一个看看…","互联网·软件开发","互联网·产品/运营","人工智能/算法",
            "芯片/半导体","新能源汽车","金融·投行/券商","金融·银行",
            "公务员/事业编","教师/教育","医生/医疗","律师/法务",
            "电力/能源/电网","建筑/土木/地产","传媒/广告/新媒体",
            "制造业/工厂","科研/高校教职",
        ], key="career_map")

        CAREER_MAP = {
            "互联网·软件开发": ("✅ 绿灯", ["计算机科学与技术","软件工程","信息安全","数据科学"], ""),
            "人工智能/算法": ("✅ 绿灯", ["人工智能","计算机科学","数学","统计学","自动化"], ""),
            "芯片/半导体": ("✅ 绿灯", ["微电子","集成电路","电子科学","材料(电子封装)"], ""),
            "新能源汽车": ("✅ 绿灯", ["车辆工程","电气工程","能源动力","材料科学"], ""),
            "电力/能源/电网": ("✅ 绿灯", ["电气工程","能源动力","新能源科学","自动化"], "专科电力部直属也有机会进电网"),
            "医生/医疗": ("🟡 黄灯", ["临床医学","口腔医学","麻醉学","影像学","护理学"], "熬到30岁才挣钱。家里能供到30岁就学。"),
            "律师/法务": ("🟡 黄灯", ["法学","知识产权","监狱学"], "法考通过率10-15%。没过=白学。大后期专业。"),
            "教师/教育": ("🟡 黄灯", ["师范各学科","教育学","学科教学(专硕)"], "新生儿腰斩。三四年后需求高峰就过了。"),
            "金融·投行/券商": ("🔴 红灯(普通家庭)", ["金融学","经济学","金融工程","数学/统计"], "拼学校拼资源。清北复交+两财一贸可以，普通学校→慎重。"),
            "金融·银行": ("🟡 黄灯", ["金融学","经济学","会计学","财务管理"], "柜员岗学历溢出严重。收入分化大。"),
            "公务员/事业编": ("✅ 绿灯", ["法学","汉语言文学","计算机","会计学","公共管理"], "三本法学计算机考公岗位比985冷门多"),
            "建筑/土木/地产": ("🔴 红灯", ["土木工程","建筑学","工程管理","城乡规划"], "基建红利吃完。房地产下行。打晕也别报。"),
            "传媒/广告/新媒体": ("🔴 红灯", ["新闻学","传播学","广告学","数字媒体"], "行业门槛极低。非顶尖院校慎选。80%转行。"),
            "制造业/工厂": ("🟡 黄灯", ["机械工程","自动化","工业工程","材料成型"], "好找工作但质量不高。考公几乎没岗位。"),
            "科研/高校教职": ("🟡 黄灯", ["基础学科(数理化生)","各专业博士"], "博士毕业卷教职，一个岗位几十人抢。"),
            "互联网·产品/运营": ("🟡 黄灯", ["计算机(辅修经管)","信息管理","电子商务","统计学"], "运营门槛低，产品需实习经验。"),
        }

        if target and target != "选一个看看…":
            signal, majors, note = CAREER_MAP.get(target, ("", [""], ""))
            st.markdown(f'<div class="card accent"><strong>🎯 {target}</strong><br><span style="font-size:0.88rem;">{signal}</span><br><div style="margin-top:6px;font-size:0.88rem;">{"<br>".join("• "+m for m in majors)}</div>' + (f'<div class="alert amber" style="margin-top:8px;">{note}</div>' if note else "") + '<div style="margin-top:8px;font-size:0.76rem;color:#8b95a5;">💡 去BOSS直聘搜专业名，看真实薪资和岗位数</div></div>', unsafe_allow_html=True)

        st.divider()
        st.markdown("#### 🤖 不可替代性检测")
        q1 = st.checkbox("① 有明确技能证书体系（医师证/电工证/CPA等）", key="ir1")
        q2 = st.checkbox("② 需要面对复杂不确定真实世界（手术/谈判/诊断）", key="ir2")
        q3 = st.checkbox("③ 涉及人身安全责任（做错会有人受伤/损失巨大）", key="ir3")
        q4 = st.checkbox("④ 需要深度沟通、共情、说服", key="ir4")
        q5 = st.checkbox("⑤ 工作无法标准化为规则引擎（无固定SOP）", key="ir5")
        if st.button("🔍 检测", use_container_width=True, key="ir_btn"):
            s = sum([q1,q2,q3,q4,q5])
            if s >= 4: st.markdown('<div class="alert green">🛡️ <strong>高度不可替代</strong> — 技能+责任+复杂决策三重壁垒。AI最难撼动。</div>', unsafe_allow_html=True)
            elif s >= 2: st.markdown('<div class="alert amber">⚠️ <strong>中等</strong> — AI会吃低端但不会全取代。关键：站"用AI"那边，别站"被替代"那边。</div>', unsafe_allow_html=True)
            else: st.markdown('<div class="alert red">🤖 <strong>高度可替代</strong> — 危险。没上过大学的人培训两周也能干=工资不可能高。叠加硬技能或换方向。</div>', unsafe_allow_html=True)

    with tt2:
        st.markdown("#### 🚦 红黄绿灯速查")
        view = st.radio("查看", ["🔴 红灯","🟡 黄灯","🟢 绿灯"], horizontal=True, key="traffic")
        if "🔴" in view:
            st.markdown("""
            <div style="font-size:0.83rem;line-height:1.7;">
            <div class="alert red"><strong>🏗️ 土木/建筑/道桥</strong> — 基建红利吃完。打晕也别报。</div>
            <div class="alert red"><strong>📰 新闻/传播/传媒</strong> — 谁都能干。80%转行。</div>
            <div class="alert red"><strong>📖 中文/历史/哲学/社会学</strong> — ≈服务业。薪资天花板低。</div>
            <div class="alert red"><strong>🧪 生化环材</strong> — 不读博白学。成材太长。</div>
            <div class="alert red"><strong>💰 金融(普通家庭)</strong> — 销售预备役。</div>
            <div class="alert red"><strong>🗣️ 英语/翻译/小语种</strong> — AI直接替代。</div>
            <div class="alert red"><strong>🎨 艺术/美术/音乐/设计</strong> — 烧钱。投入产出比垫底。</div>
            <div class="alert red"><strong>🏨 酒店/旅游/会展</strong> — 专科都能干。</div>
            <div class="alert red"><strong>📦 市场营销/工商管理/电商</strong> — 万金油=没专业。</div>
            </div>""", unsafe_allow_html=True)
        elif "🟡" in view:
            st.markdown("""
            <div style="font-size:0.83rem;line-height:1.7;">
            <div class="alert amber"><strong>🩺 医学/临床/口腔</strong> — 5+3+X读到30岁。能供到30就学。</div>
            <div class="alert amber"><strong>⚖️ 法学</strong> — 法考10-15%。没过=白学。</div>
            <div class="alert amber"><strong>👩‍🏫 师范/教育</strong> — 新生儿腰斩。编制只减不增。</div>
            <div class="alert amber"><strong>🏛️ 金融(顶尖院校)</strong> — 清北复交+两财一贸可以。其他慎重。</div>
            <div class="alert amber"><strong>🔧 机械</strong> — 好找工作但质量不高。考公没岗位。</div>
            <div class="alert amber"><strong>⛽ 能源动力(传统)</strong> — 碳达峰转型中。新能源方向尚可。</div>
            </div>""", unsafe_allow_html=True)
        else:
            st.markdown("""
            <div style="font-size:0.83rem;line-height:1.7;">
            <div class="alert green"><strong>💻 计算机/软件/AI/数据/网安</strong> — 市场需求大，中位数高。注意分层。</div>
            <div class="alert green"><strong>⚡ 电气/自动化/能源/电力</strong> — 电网央企稳。AI替代不了爬电线杆的。</div>
            <div class="alert green"><strong>📊 会计/审计/财管/统计</strong> — 通用性强。CPA薪资翻倍。</div>
            <div class="alert green"><strong>📡 电子/通信/集成电路/微电子</strong> — 芯片国产化十年大趋势。</div>
            <div class="alert green"><strong>🔬 口腔医学/麻醉/影像</strong> — 医学里周期最短的。越老越吃香。</div>
            <div class="alert green"><strong>🔢 数学/物理/统计</strong> — 基础学科转什么都有优势。</div>
            <div class="alert green"><strong>🚄 交通/航空航天/船舶</strong> — 国央企主体。长期基建投入。</div>
            </div>""", unsafe_allow_html=True)

        st.divider()
        st.markdown("#### 💡 选专业口诀")
        tips_cols = st.columns(2)
        with tips_cols[0]:
            st.markdown('<div class="card" style="text-align:center;padding:16px;"><div style="font-size:1.5rem;">🏠</div><strong>先问家境</strong><br><span style="font-size:0.8rem;color:#5f6b7a;">同分不同命<br>不同家庭不同策略</span></div>', unsafe_allow_html=True)
            st.markdown('<div class="card" style="text-align:center;padding:16px;"><div style="font-size:1.5rem;">🏙️</div><strong>产业在哪人就去哪</strong><br><span style="font-size:0.8rem;color:#5f6b7a;">城市决定<br>职业半径</span></div>', unsafe_allow_html=True)
        with tips_cols[1]:
            st.markdown('<div class="card" style="text-align:center;padding:16px;"><div style="font-size:1.5rem;">📊</div><strong>看中位数</strong><br><span style="font-size:0.8rem;color:#5f6b7a;">别看顶尖<br>看中间50%的人</span></div>', unsafe_allow_html=True)
            st.markdown('<div class="card" style="text-align:center;padding:16px;"><div style="font-size:1.5rem;">⏰</div><strong>选择>努力</strong><br><span style="font-size:0.8rem;color:#5f6b7a;">方向错了<br>再努力也打折</span></div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════
#  TAB 5 — 🎮 选专业闯关游戏
# ═══════════════════════════════════════════════════════════════

# ---- Game Engine ----
GAME_STATES = {
    # (step, gender, wealth, score, major) -> {msg, choices: [(label, next_step, set_var), ...], ending: str|None}
}

def _game_msg(advisor_text: str, choices: list[tuple[str, int, str, str]] = None, ending: dict = None):
    """Render a game message + optional choices. choices: [(label, next_step, var_key, var_val), ...]"""
    st.markdown(f"""
    <div class="game-chat">
        <div class="game-msg advisor">
            <div class="avatar">🎯</div>
            <div class="bubble">{advisor_text}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if ending:
        color = ending.get("color", "#1a1d23")
        st.markdown(f"""
        <div class="game-end">
            <div class="end-icon">{ending.get("icon", "")}</div>
            <div class="end-title" style="color:{color}">{ending.get("title", "")}</div>
            <div class="end-quote">{ending.get("quote", "")}</div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("🔄 再来一局", key="game_restart", use_container_width=True):
            for k in ["game_started","game_step","game_history","game_gender","game_wealth","game_score","game_major"]:
                st.session_state[k] = DEFAULTS[k]
            st.rerun()

    if choices:
        st.markdown('<div class="game-choices">', unsafe_allow_html=True)
        cols = st.columns(len(choices))
        for i, (label, next_step, var_key, var_val) in enumerate(choices):
            with cols[i]:
                if st.button(label, key=f"gc_s{st.session_state.game_step}_n{next_step}_i{i}", use_container_width=True):
                    if var_key:
                        st.session_state[var_key] = var_val
                    st.session_state.game_step = next_step
                    st.session_state.game_history.append(label)
                    st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)


def render_game():
    step = st.session_state.game_step
    gender = st.session_state.game_gender
    wealth = st.session_state.game_wealth
    score = st.session_state.game_score
    major = st.session_state.game_major

    # ===== STEP 0: START =====
    if step == 0:
        _game_msg(
            "停停停！先别急着选专业。<br><br>"
            "我问你几个问题——答错了别怪我说话难听。<br>"
            "<strong>就业市场比我说话难听一百倍。不信你去翻招聘网站。</strong><br><br>"
            "来，第一题：你是男的还是女的？<br>"
            "<em style='color:#8b95a5;'>这个问题决定你未来四十年走什么路，别不耐烦。</em>",
            choices=[
                ("👨 男生", 1, "game_gender", "male"),
                ("👩 女生", 1, "game_gender", "female"),
            ]
        )
        return

    # ===== STEP 1: WEALTH =====
    if step == 1:
        if gender == "male":
            _game_msg(
                "好，男子汉大丈夫。记住一句话：<br>"
                "<strong>男人就是要奋斗——上报效国家，中孝敬父母，下让老婆孩子过好日子。这就叫男人。</strong><br><br>"
                "但是！<strong>先问家里什么条件。</strong>这决定你能走多远。<br>"
                "同分不同命，不同家庭不同打法。说实话。",
                choices=[
                    ("💎 家里有矿/有资源", 2, "game_wealth", "rich"),
                    ("🏠 中产/能供得起", 2, "game_wealth", "middle"),
                    ("💪 普通家庭/比较紧", 2, "game_wealth", "poor"),
                ]
            )
        else:
            _game_msg(
                "好，姑娘。咱先把话说前头：<br>"
                "<strong>女生不能把所有希望放嫁人身上——人是会变的，靠谁都不如靠自己。</strong><br>"
                "成功的女人有个秘诀：干活的时候忘了自己是女人。<br><br>"
                "下一问：<strong>家里什么条件？</strong>说实话。不同家庭打法完全不一样。",
                choices=[
                    ("💎 家里有矿/有资源", 2, "game_wealth", "rich"),
                    ("🏠 中产/能供得起", 2, "game_wealth", "middle"),
                    ("💪 普通家庭/比较紧", 2, "game_wealth", "poor"),
                ]
            )

    # ===== STEP 2: SCORE =====
    elif step == 2:
        if wealth == "rich":
            _game_msg(
                "家里有底子。容错率高——但不是无限子弹。<br>"
                "<strong>第一不准创业，第二不准赌博。其他你爱干啥干啥。</strong><br>"
                "有钱人学艺术叫追求理想，没钱人叫赌博。区别是前者输得起。你输得起，但别乱输。<br><br>"
                "第三问：<strong>大概什么分段？</strong>",
                choices=[
                    ("🔥 650+ 头部选手", 3, "game_score", "650+"),
                    ("📈 550-650 中上", 3, "game_score", "550-650"),
                    ("📊 400-550 中段", 3, "game_score", "400-550"),
                    ("💀 400以下", 3, "game_score", "<400"),
                ]
            )
        elif wealth == "middle":
            _game_msg(
                "中产——比上不足比下有余。最纠结的就是你们。<br>"
                "<strong>选专业比选学校重要。选错一步疼，选错两步伤筋动骨。</strong><br>"
                "你不是那种可以随便试错的家境——掂量着来。<br><br>"
                "第三问：<strong>大概什么分段？</strong>",
                choices=[
                    ("🔥 650+ 头部选手", 3, "game_score", "650+"),
                    ("📈 550-650 中上", 3, "game_score", "550-650"),
                    ("📊 400-550 中段", 3, "game_score", "400-550"),
                    ("💀 400以下", 3, "game_score", "<400"),
                ]
            )
        else:
            _game_msg(
                "条件比较紧。我懂。<br>"
                "<strong>没伞的孩子得拼命跑——你没有容错率，一次选错四年白读。</strong><br>"
                "先活下来再谈理想。就业赚钱是你的第一目标。远方只属于极少数人。<br>"
                "<strong>我见过太多条件不好的孩子，最后靠选对了方向翻身的。你也可以。</strong><br><br>"
                "第三问：<strong>大概什么分段？</strong>",
                choices=[
                    ("🔥 650+ 头部选手", 3, "game_score", "650+"),
                    ("📈 550-650 中上", 3, "game_score", "550-650"),
                    ("📊 400-550 中段", 3, "game_score", "400-550"),
                    ("💀 400以下", 3, "game_score", "<400"),
                ]
            )

    # ===== STEP 3: MAJOR CHOICE =====
    elif step == 3:
        if score == "650+":
            _game_msg(
                "分数不错！有选择权——这是最宝贵的。<br>"
                "<strong>但选择权是双刃剑。选对了四年后起飞，选错了比考低分还冤。</strong><br>"
                "你考这么高，别浪费在毕业起薪5500的方向上。<br><br>"
                "最后一问：<strong>往哪个方向走？</strong>",
                choices=[
                    ("💻 计算机/AI", 4, "game_major", "cs"),
                    ("⚡ 电气/电子/芯片", 4, "game_major", "ee"),
                    ("🩺 医学/临床/口腔", 4, "game_major", "med"),
                    ("💰 金融/经济", 4, "game_major", "fin"),
                    ("⚖️ 法学", 4, "game_major", "law"),
                    ("📊 数学/统计", 4, "game_major", "math_stats"),
                    ("🧪 生化环材/科研", 4, "game_major", "bio_chem"),
                    ("📖 文科/文史哲", 4, "game_major", "liberal"),
                    ("🎨 艺术/设计/美术", 4, "game_major", "art"),
                    ("🏗️ 土木/建筑", 4, "game_major", "civil"),
                ]
            )
        elif score == "550-650":
            _game_msg(
                "中间分段——<strong>最考验智慧的就是你这个分数。</strong><br>"
                "够不着清北复交的顶级专业，但比一半人强。<br>"
                "<strong>选对了方向，毕业一样吊打985天坑。信不信？</strong><br><br>"
                "最后一问：<strong>往哪个方向走？</strong>",
                choices=[
                    ("💻 计算机/AI/软件", 4, "game_major", "cs"),
                    ("⚡ 电气/自动化/能源", 4, "game_major", "ee"),
                    ("🦷 口腔医学", 4, "game_major", "med"),
                    ("💰 金融/经济", 4, "game_major", "fin"),
                    ("⚖️ 法学", 4, "game_major", "law"),
                    ("📊 会计/审计/财管", 4, "game_major", "accounting"),
                    ("🔧 机械/车辆/制造", 4, "game_major", "mech"),
                    ("🧪 生化环材", 4, "game_major", "bio_chem"),
                    ("📖 文科/文史哲", 4, "game_major", "liberal"),
                    ("🎨 艺术/设计/美术", 4, "game_major", "art"),
                    ("🏗️ 土木/建筑", 4, "game_major", "civil"),
                ]
            )
        elif score == "400-550":
            _game_msg(
                "分数不亮眼。但<strong>低分有低分的打法——务实是第一原则。</strong><br>"
                "去二本批次找有博士点的学校——有博士点说明专业实力不差。<br>"
                "别眼高手低。这个分段选错了，补救空间很小。<br><br>"
                "最后一问：<strong>往哪个方向走？</strong>",
                choices=[
                    ("💻 计算机（去长三角珠三角）", 4, "game_major", "cs"),
                    ("⚡ 电力/电气专科", 4, "game_major", "ee"),
                    ("🦷 口腔医学", 4, "game_major", "med"),
                    ("👨‍⚕️ 护理学（男）", 4, "game_major", "nurse"),
                    ("📊 会计/财务", 4, "game_major", "accounting"),
                    ("🚂 交通/轨道/铁道", 4, "game_major", "transport"),
                    ("🔧 机械/制造/设备", 4, "game_major", "mech"),
                    ("📖 文科/文史哲", 4, "game_major", "liberal"),
                    ("🎨 艺术/音乐/美术", 4, "game_major", "art"),
                    ("🏗️ 土木/建筑", 4, "game_major", "civil"),
                ]
            )
        else:  # <400
            _game_msg(
                "大专分段。听好了：<strong>手艺比文凭值钱。</strong><br>"
                '专科最怕读"听起来像本科"的文科专业——出来两头不靠。<br>'
                "<strong>高级蓝领薪资吊打本科文科生，你去查工资条，这不是笑话。</strong><br><br>"
                "最后一问：<strong>往哪个方向走？</strong>",
                choices=[
                    ("🦷 口腔医学", 4, "game_major", "med"),
                    ("⚡ 电力部直属专科", 4, "game_major", "ee"),
                    ("🚂 交通/轨道/铁道", 4, "game_major", "transport"),
                    ("👨‍⚕️ 护理学（男）", 4, "game_major", "nurse"),
                    ("💻 计算机（去长三角拼）", 4, "game_major", "cs"),
                    ("🔧 电工/电梯/设备维修", 4, "game_major", "mech"),
                    ("📖 文科/管理/商务", 4, "game_major", "liberal"),
                    ("🎶 音乐/艺术/美术", 4, "game_major", "art"),
                    ("🩺 专科临床医学", 4, "game_major", "clin_dip"),
                ]
            )

    # ===== STEP 4: ENDINGS =====
    elif step == 4:
        _render_ending(gender, wealth, score, major)


def _render_ending(gender, wealth, score, major):
    """Render the game ending based on all choices."""

    # ===== 专科统一结局 —— 不管你选什么，专科就是专科 =====
    if score == "<400":
        # 换个标签映射
        major_label = {
            "med": "口腔医学", "ee": "电力专科", "transport": "轨道交通",
            "nurse": "护理学", "cs": "计算机", "mech": "电工/设备维修",
            "liberal": "文科/管理/商务", "art": "音乐/艺术/美术",
            "clin_dip": "临床医学",
        }.get(major, "这个")
        _game_msg(
            f"<strong>哈哈哈哈哈哈专科嘛！</strong><br><br>"
            f"不管你选的是{major_label}还是别的——<strong>专科就是专科。</strong><br>"
            f"你去招聘网站翻——HR筛简历第一眼看的就是学历层次。<br>"
            f"<strong>不是歧视你，是用人单位歧视你。这就是就业市场的现实。</strong><br><br>"
            f"但别灰心。<strong>三百多分上大专，手艺比文凭值钱。</strong><br>"
            f"高级蓝领薪资吊打本科文科生——你去查工资条。<br>"
            f"<strong>记住：选技能型方向，别选虚头巴脑的文科水专业。出来两头不靠。</strong>",
            ending={
                "icon": "😂", "title": "哈哈哈哈哈专科嘛！",
                "quote": "不管你选啥——专科就是专科。HR第一眼看学历层次。\n但手艺比文凭值钱！选电工、轨道、口腔——这些是真本事。\n别选虚头巴脑的文科水专业，出来两头不靠。",
                "color": "#b45309",
            }
        )
        return

    # --- CS ---
    if major == "cs":
        if score in ("650+", "550-650"):
            _game_msg(
                f"<strong>✅ 选对了！计算机——普通家庭最友好的赛道，没有之一。</strong><br><br>"
                f"壁垒高、需求大、变现快。去{'北航/华科/上交/浙大这个级别' if score=='650+' else '杭电/南邮/重邮/西电——别小看，业内认这个'}。<br><br>"
                f"注意：AI替代的是低端CRUD码农，替代不了算法和架构。<br>"
                f"学计算机+AI，这才是正道。35岁失业是互联网大厂——真有技术到哪都吃香。<br>"
                f"<strong>同样的分，计算机毕业中位数比文科高一大截——你不信去BOSS直聘翻。</strong><br><br>"
                f"{'你条件一般，别本科毕业就急着挣钱——读个研，档次完全不一样。' if wealth == 'poor' else ''}",
                ending={
                    "icon": "💻", "title": "✅ 站对赛道了！",
                    "quote": "选对了专业，学校差点也比985天坑强。\n你站对赛道了——剩下就是拼命学。\n别忘了：AI替代码农，替代不了架构师。",
                    "color": "#047857",
                }
            )
        elif score == "400-550":
            _game_msg(
                f"分数不高，但计算机方向没错。<br><br>"
                f"<strong>去长三角、珠三角。专科计算机大概率干外包——但外包也比在家强一百倍。</strong><br>"
                f"攒三年项目经验，跳槽。计算机这行到最后看能力。<br>"
                f"只要真有本事，学历不是天花板。真没本事，985也白搭。<br><br>"
                f"<strong>记住了：这句话适用于所有IT人——学历是敲门砖，能力是铁饭碗。</strong>",
                ending={
                    "icon": "💻", "title": "🟡 路对，但得拼命",
                    "quote": "专科计算机在长三角还能干外包。\n关键你得真会写代码，不是混日子。\n学历不够技术来凑——这行认本事。",
                    "color": "#b45309",
                }
            )
        else:  # <400
            _game_msg(
                f"大专计算机——可以。<strong>但前提：去长三角珠三角。</strong><br><br>"
                f"大概率干外包。但外包也比在家强。<br>"
                f"攒三年项目经验跳槽——到时候没人在乎你是哪个学校毕业的。<br>"
                f"<strong>还是那句话：计算机这行认本事不认出身。但前提是你得有。</strong>",
                ending={
                    "icon": "💻", "title": "🟡 行是行，得拼命",
                    "quote": "专科计算机在长三角珠三角有机会。\n外包也比在家强。攒经验跳槽。\n前提：你真会写代码，不是混日子。",
                    "color": "#b45309",
                }
            )

    # --- EE ---
    elif major == "ee":
        if score in ("650+", "550-650"):
            _game_msg(
                f"<strong>✅ 非常稳！电气/电子/芯片——AI替代不了的方向，没有之一。</strong><br><br>"
                f"电网、电站、高压线——这些得有人管。央企国企通道稳定。<br>"
                f"芯片国产化是十年大趋势。微电子、集成电路——国家砸钱的方向。<br>"
                f"{'你这个分去华电/东北电力/华北电力——业内认可度极高，性价比炸裂。' if score in ('550-650','650+') else ''}<br><br>"
                f"<strong>普通家庭稳妥赛道——不暴富但不会掉坑。先站稳再图发展。</strong>",
                ending={
                    "icon": "⚡", "title": "✅ 稳当通关！",
                    "quote": "电网电站得有人管。AI替代不了爬电线杆的。\n央企国企铁饭碗——普通家庭最稳的路。\n不暴富，但摔不了。",
                    "color": "#047857",
                }
            )
        else:
            _game_msg(
                f"<strong>✅ 电力部直属专科——性价比之王！</strong><br><br>"
                f"电网、电站、高压线得有人爬。AI替代不了。<br>"
                f"央企国企背景，工作稳定，福利好。年薪四五十万不是梦。<br><br>"
                f"<strong>比读一个虚头巴脑的文科强一百倍——你去看工资条。</strong>",
                ending={
                    "icon": "⚡", "title": "✅ 务实通关！",
                    "quote": "电网得有人爬电线杆。AI替不了。\n电力部直属专科有机会进电网——年薪几十万不是梦。\n三百多分换这出路，值。",
                    "color": "#047857",
                }
            )

    # --- MED ---
    elif major == "med":
        if score in ("650+", "550-650"):
            _game_msg(
                f"<strong>医学——前途光明，过程极其漫长。你自己算：</strong><br><br>"
                f"5年本科+3年规培+X年专硕/博士=30岁才挣钱。<br>"
                f"规培月薪四五千还要值夜班。别人30岁已成家中梁柱，你还在领规培工资。<br><br>"
                f"<strong>关键：你家{'有底子，供得起——去吧。' if wealth == 'rich' else '能供到30吗？供得到就上，供不到慎重。' if wealth == 'middle' else '能不能供你到三十岁？供不到就别碰——这不是开玩笑。'}</strong><br><br>"
                f"口腔医学周期短一些，学历要求相对低，可进公立可开诊所——考虑一下。",
                ending={
                    "icon": "🩺", "title": "🟡 慎重！供得起才能走",
                    "quote": "劝人学医天打雷劈——不是开玩笑，是真金白银的成本。\n熬出来是所有职业最稳定的。前提：熬得住。\n供不到30岁就别碰。",
                    "color": "#b45309",
                }
            )
        else:
            _game_msg(
                f"<strong>✅ 口腔医学——低分段最好的选择之一！</strong><br><br>"
                f"超本科线三四十分就能报。就业不比本科差。<br>"
                f"可进公立，可开诊所。<strong>越老越吃香——你见过不牙疼的人吗？</strong><br><br>"
                f"<strong>注意：是口腔医学，不是口腔医学技术！</strong>前者能当牙医有处方权，后者做牙套不能当牙医。<br>"
                f"报考擦亮眼睛——每年都有人搞错，四年白读。",
                ending={
                    "icon": "🦷", "title": "✅ 口腔医学通关！",
                    "quote": "口腔是医学里最挣钱的方向，学历要求相对低。\n记住：口腔医学≠口腔医学技术！\n前者当牙医，后者做牙套。报错四年白读。",
                    "color": "#047857",
                }
            )

    # --- NURSE ---
    elif major == "nurse":
        if gender == "male":
            _game_msg(
                f"<strong>✅ 男生护理——三甲医院抢着要！性价比之王。</strong><br><br>"
                f"男护体力好——急诊、ICU、手术室都抢。就业不看院校档次，可考编。<br>"
                f"工作稳定、越老越吃香。而且男护在科室里是宝，晋升通道比女护还快。<br><br>"
                f"<strong>低分段男生的最优解之一。比读工商管理强一百倍——你去招聘网站看。</strong>",
                ending={
                    "icon": "👨‍⚕️", "title": "✅ 男护通关！性价比之王",
                    "quote": "男护三甲抢着要——体力好、急诊ICU手术室都缺。\n不看院校档次，可考编。越老越吃香。\n低分段男生的隐藏王牌。",
                    "color": "#047857",
                }
            )
        else:
            _game_msg(
                f"护理学——就业稳定，不看院校档次，可考编。<br><br>"
                f"但实话实说：工作辛苦，需要接受排班和体力消耗。<br>"
                f"<strong>稳定饭碗。想清楚能不能接受。接受了就是铁饭碗。</strong>",
                ending={
                    "icon": "👩‍⚕️", "title": "🟡 稳，但想清楚",
                    "quote": "就业稳定、不看院校、可考编。\n但辛苦是真的辛苦——想清楚再跳。\n接受了就是铁饭碗。",
                    "color": "#b45309",
                }
            )

    # --- TRANSPORT ---
    elif major == "transport":
        _game_msg(
            f"<strong>✅ 交通/轨道/铁道——稳当！</strong><br><br>"
            f"城市地铁运营、铁路系统——这些岗位主要招专科生。<br>"
            f"央企/国企背景，工作稳，福利不错。比读虚头巴脑的文科强一百倍。<br><br>"
            f"<strong>务实之选。三百多分换一辈子铁饭碗——你算算是亏是赚。</strong>",
            ending={
                "icon": "🚂", "title": "✅ 务实通关",
                "quote": "地铁运营主要招专科生。央企国企背景，稳当。\n比读虚头巴脑的文科强一百倍。\n三百多分换铁饭碗——账你自己算。",
                "color": "#047857",
            }
        )

    # --- ACCOUNTING ---
    elif major == "accounting":
        _game_msg(
            f"<strong>✅ 会计——有壁垒、通用性强的务实选择。</strong><br><br>"
            f"每个单位都要会计——就业稳，可考公可进企业。<br>"
            f"考出CPA薪资翻倍。AI替代不了财务分析和注册会计师。<br>"
            f"<strong>普通家庭孩子学会计——最实在的路之一。不暴富但饿不死。</strong><br><br>"
            f"{'可是你这个分——可以选更好的赛道。会计留着当备选。' if score in ('650+',) else ''}",
            ending={
                "icon": "📊", "title": "✅ 务实通关",
                "quote": "有专业壁垒，每个单位都需要。\n考出CPA薪资翻倍。\n基础记账可能被AI替代，但财务分析不会。",
                "color": "#047857",
            }
        )

    # --- FINANCE ---
    elif major == "fin":
        if wealth == "rich":
            _game_msg(
                f"家里有资源，金融可以学。<br>"
                f"<strong>但前提：考清北复交人+两财一贸这个级别。</strong><br>"
                f"金融这行头部吃肉底层喝风——有资源+顶尖学校=投行券商基金。<br><br>"
                f"你家有条件。但记住：<strong>靠资源不如靠本事。资源会过时，本事跟你一辈子。</strong>",
                ending={
                    "icon": "💰", "title": "✅ 有条件通关",
                    "quote": "金融拼资源、拼学校、拼人脉。\n你有资源+去好学校——这条路走得通。\n但记住：靠资源不如靠本事。",
                    "color": "#047857",
                }
            )
        elif gender == "female" and wealth != "rich":
            _game_msg(
                f"金融……<strong>我问你个不好听的：</strong><br><br>"
                f"<strong>你漂亮吗？</strong><br><br>"
                f"别觉得冒犯。金融行业就这么现实——要么有资源，要么有形象，要么有顶尖学历。<br>"
                f"你家资源一般，分也一般，不是清北复交。<br>"
                f"<strong>普通家庭+普通学校+金融=银行网点卖理财/办信用卡。</strong>不是华尔街，是家门口银行网点。<br><br>"
                f"换会计去！有专业壁垒，每个单位都要，考出CPA一样年薪几十万。<br>"
                f"<strong>别把四年青春赌在不适合你的赛道上。四年很贵，你的青春更贵。</strong>",
                ending={
                    "icon": "💔", "title": "🔴 劝退！换会计！",
                    "quote": "普通家庭+普通学校+金融=销售预备役。\n不是歧视你——是就业市场歧视你。\n换会计去！有专业壁垒，考出CPA一样几十万。",
                    "color": "#be123c",
                }
            )
        else:
            _game_msg(
                f"金融……<strong>说实话：你家不是搞金融的，慎重。</strong><br><br>"
                f"金融行业非常依赖家庭背景和资源——能拉来存款比专业知识重要。<br>"
                f"你家条件{wealth}，大概率毕业出来在银行网点卖理财、办信用卡。<br><br>"
                f"<strong>换计算机、电气、会计——都比金融靠谱一百倍。</strong><br>"
                f"非要金融？选金融科技，别选纯金融学。复合型人才才有活路。",
                ending={
                    "icon": "💔", "title": "🔴 劝退！换方向！",
                    "quote": "金融拼资源拼人脉。你家不是搞金融的——别碰。\n那是销售预备役，不是华尔街。\n换计算机、电气、会计，哪个都比金融靠谱。",
                    "color": "#be123c",
                }
            )

    # --- LAW ---
    elif major == "law":
        _game_msg(
            f"法学——<strong>考公岗位多，但大后期专业。你自己算：</strong><br><br>"
            f"法考通过率10-15%。没过=法学本科白读。<br>"
            f"30岁前可能需要家里养着。律师本质上是销售——销售你自己。<br><br>"
            f"{'你家供得起。考过法考+五院四系=前途无量。去吧。' if wealth == 'rich' else '你家条件一般——慎重。大后期专业需要家里撑到30岁。撑不住就别跳。'}",
            ending={
                "icon": "⚖️", "title": "🟡 大后期，有条件才走",
                "quote": "法考10-15%，没过=四年白读。\n大后期专业——30岁前需要家里养。\n考过了前途无量，考不过沉没成本巨大。",
                "color": "#b45309",
            }
        )

    # --- LIBERAL ARTS ---
    elif major == "liberal":
        if score in ("650+", "550-650"):
            _game_msg(
                f"<strong>你考这么高就为了学文科？你再想想。</strong><br><br>"
                f"文科≈服务业——出来大概率行政/人事/运营/销售支持。<br>"
                f"薪资天花板天然比理工科低一档——这不是歧视，是就业市场的价格信号。<br>"
                f"<strong>你去BOSS直聘翻！文科应届中位数多少？计算机多少？自己算。</strong><br><br>"
                f"真喜欢文科？两条路：<br>"
                f"① 法学+汉语言+财会——考公四大金刚<br>"
                f"② 叠硬技能——自学编程/数据分析/新媒体运营<br><br>"
                f"<strong>这么好的分数，别浪费在中位数5500的方向上。</strong>",
                ending={
                    "icon": "📖", "title": "🔴 文科≈服务业",
                    "quote": "文科都是服务业——出来大概率行政、人事、运营。\n不是歧视你——是就业市场的价格信号。\n这么好的分，别浪费在起薪五千的方向上。",
                    "color": "#be123c",
                }
            )
        elif score == "400-550":
            _game_msg(
                f"文科+中等分数=<strong>危险组合。</strong><br><br>"
                f"文科出来大概率服务业——行政/人事/运营。<br>"
                f"薪资天花板天然低。要破局：<br>"
                f"① 考公考编——法学、汉语言、财会是考公四大金刚<br>"
                f"② 叠硬技能——学新媒体、学数据分析<br><br>"
                f"<strong>或者干脆换方向：会计、护理，哪个都比纯文科强。</strong>",
                ending={
                    "icon": "📖", "title": "🔴 文科劝退",
                    "quote": "文科出来大概率服务业。薪资天花板天然低。\n要破局只有考公或叠硬技能。\n或者换会计、护理——都比纯文科强。",
                    "color": "#be123c",
                }
            )
        else:
            _game_msg(
                f"<strong>💀 最惨组合：大专 + 文科水专业 = 毕业即失业。</strong><br><br>"
                f'专科最怕读"听起来像本科"的文科专业——<br>'
                f'商务英语、工商管理、市场营销、文秘……<br>'
                f"<strong>四年出来跟没上过大学的人直接竞争。两头不靠。</strong><br><br>"
                f"听我的：<strong>手艺比文凭值钱一百倍。</strong><br>"
                f"换口腔医学、护理、电工、轨道——这些才是你的赛道。",
                ending={
                    "icon": "💀", "title": "💀 地狱模式！换！",
                    "quote": "大专+文科水专业=最惨组合。毕业即失业。\n手艺比文凭值钱——换口腔、护理、电工、轨道！\n三百多分换这出路，冤不冤？",
                    "color": "#be123c",
                }
            )

    # --- MATH/STATS ---
    elif major == "math_stats":
        _game_msg(
            f"<strong>✅ 数学/统计——万金油中的战斗机！</strong><br><br>"
            f"数学是所有理工科之母。本科学数学，研究生转什么都有优势——<br>"
            f"转计算机、转金融、转AI、转数据科学——全都欢迎数学底子厚的。<br><br>"
            f"<strong>基础学科的优势：底层能力过硬，往哪个应用方向转都行。</strong><br>"
            f"比一开始就扎进一个窄方向灵活得多。你有选择权，这是最大的资本。",
            ending={
                "icon": "📊", "title": "✅ 聪明人的选择",
                "quote": "数学是理工科之母。本科打底，研究生随便转。\n计算机、AI、金融——全都要数学好的。\n底层能力过硬，比什么都强。",
                "color": "#047857",
            }
        )

    # --- BIO/CHEM ---
    elif major == "bio_chem":
        if wealth == "rich":
            _game_msg(
                f"<strong>🟡 生化环材——四大天坑。但你家有底子，可以读。</strong><br><br>"
                f"前提：必须读博。本科就业面极窄，硕士勉强，博士才有出路。<br>"
                f"你家供得起这个周期——十年后成材，不差这几年。<br><br>"
                f"<strong>但说实话：有这个条件，选个变现更快的方向不香吗？</strong>",
                ending={
                    "icon": "🧪", "title": "🟡 有矿可以读",
                    "quote": "生化环材四大天坑不是白叫的——不读博等于白学。\n你家供得起这周期。但说真的：有这条件选啥不好？\n再想想。",
                    "color": "#b45309",
                }
            )
        else:
            _game_msg(
                f"<strong>🔴 生化环材——四大天坑，不是白叫的。</strong><br><br>"
                f"本科就业面极窄。不读研白学，读了研供需严重失衡。<br>"
                f"博士毕业去高校卷教职——一个岗位几十人抢。<br><br>"
                f"<strong>你家条件{wealth}，撑不起这个周期。成材时间太长，投入产出不成比例。</strong><br>"
                f"换计算机、电气——变现快、需求大、不读博也能挣。",
                ending={
                    "icon": "🧪", "title": "🔴 天坑！别踩！",
                    "quote": "生化环材——四大天坑。成材周期太长。\n普通家庭撑不起——投入产出不成比例。\n换计算机、电气，变现快多了。",
                    "color": "#be123c",
                }
            )

    # --- MECH ---
    elif major == "mech":
        if score in ("650+", "550-650"):
            _game_msg(
                f"<strong>🟡 机械/制造——饿不死但也发不了财。</strong><br><br>"
                f"好找工作，但质量不高。考公几乎没岗位——全在工厂和车间。<br>"
                f"新能源汽车带火了一波，但传统机械确实在萎缩。<br><br>"
                f"<strong>你这个分，有更好的选择。往电气/自动化方向靠——同是工科，天花板高得多。</strong>",
                ending={
                    "icon": "🔧", "title": "🟡 温饱线，不推荐",
                    "quote": "好找工作但质量不高。考公没岗位。\n你这个分可以选更好的——往电气/自动化靠。\n同是工科，天花板差好几倍。",
                    "color": "#b45309",
                }
            )
        else:
            _game_msg(
                f"<strong>✅ 机械/电工/设备维修——务实！</strong><br><br>"
                f"工厂、物业、设备公司都需要维修技师。有明确技能证书体系。<br>"
                f"高级技师供不应求——电工证、电梯证、PLC编程，拿一个工资涨一截。<br><br>"
                f"<strong>比读虚头巴脑的文科强一百倍。手艺在身，到哪都饿不死。</strong>",
                ending={
                    "icon": "🔧", "title": "✅ 务实通关！",
                    "quote": "高级技师供不应求——电工证、电梯证，拿一个涨一截。\n手艺在身到哪都饿不死。\n比虚头巴脑的文科强一百倍。",
                    "color": "#047857",
                }
            )

    # --- ART ---
    elif major == "art":
        if wealth == "rich":
            _game_msg(
                f"家里有底子，艺术可以学。有钱人叫追求理想。<br><br>"
                f"<strong>但说句实话：别说你是211学音乐的，你就是985学音乐的又怎样？</strong><br>"
                f"四年比普通专业多花十几万，毕业后有几个人能靠艺术吃一辈子饭？<br>"
                f"艺术这行——天赋+资源+运气，缺一不可。<br><br>"
                f"你家输得起。但输得起不意味着值得输。自己掂量。",
                ending={
                    "icon": "🎨", "title": "🟡 有钱随便，但想想值不值",
                    "quote": "别说211学音乐，就是985学音乐又怎样？\n天赋+资源+运气缺一不可。\n你家输得起——但输得起不意味着值得输。",
                    "color": "#b45309",
                }
            )
        elif score == "<400":
            _game_msg(
                f"<strong>💀 哈哈哈哈哈哈专科搞艺术？</strong><br><br>"
                f"我先笑一会儿。别说你是211学音乐的，你就是985学音乐的又怎样？<br>"
                f"何况你是专科。四年多花十几万，毕业对口岗位有几个？<br>"
                f"<strong>80%艺术生毕业转行。你自己算——你专科艺术毕业后能干什么？</strong><br><br>"
                f"换方向！电工、轨道、口腔——这些才是你的赛道。<br>"
                f"<strong>别拿父母血汗钱赌博。</strong>",
                ending={
                    "icon": "💀", "title": "💀 哈哈哈哈专科搞艺术？",
                    "quote": "专科+艺术=地狱笑话。四年多花十几万，80%转行。\n别说211学音乐，985学音乐又怎样？何况专科。\n电工、轨道、口腔——那才是你的赛道！",
                    "color": "#be123c",
                }
            )
        else:
            _game_msg(
                f"<strong>💀 艺术？你想清楚了。</strong><br><br>"
                f"别说你是211学音乐的，你就是985学音乐的又怎样？<br>"
                f"四年比普通专业多花十几万。毕业对口岗位少、薪资低。<br>"
                f"<strong>80%艺术生毕业没从事本专业——你自己去查。</strong><br><br>"
                f"你家条件{wealth}，这十几万是你父母攒了多少年的？<br>"
                f"<strong>别拿血汗钱赌博。换计算机、电气、会计——哪个都比艺术靠谱。</strong>",
                ending={
                    "icon": "💀", "title": "💀 别拿父母钱赌博",
                    "quote": "别说211学音乐，985学音乐又怎样？\n四年多花十几万，80%转行。\n别拿父母血汗钱赌博——换计算机、电气、会计。",
                    "color": "#be123c",
                }
            )

    # --- CIVIL ---
    elif major == "civil":
        _game_msg(
            f"土木/建筑……<strong>{'你考这么高就是为了去工地？' if score in ('650+','550-650') else ''}</strong><br><br>"
            f"基建红利吃完了。房地产下行，设计院裁员，项目越来越少。<br>"
            f"本科去工地，研究生去设计院——都在缩编。<br><br>"
            f"<strong>你家不是搞工程的——打晕也别报。</strong><br>"
            f"换计算机、电气、哪怕会计——闭着眼睛摸一个都比土木强。",
            ending={
                "icon": "🏗️", "title": "🔴 打晕警告！",
                "quote": "基建红利吃完了。房地产下行。\n你家不是搞工程的——打晕也别报土木。\n闭着眼睛摸一个都比土木强。",
                "color": "#be123c",
            }
        )

    # --- CLINICAL DIP ---
    elif major == "clin_dip":
        _game_msg(
            f"<strong>💀 专科临床医学——绝对不要碰！</strong><br><br>"
            f"医科大学招研究生明确只要五年一贯制本科。<br>"
            f"专升本后考研无法考专硕。<strong>等你能正式工作已经四十多岁了。</strong><br><br>"
            f"这是死路。<strong>换口腔医学！</strong>专科口腔可以去民营诊所、自己开店。<br>"
            f"或者电力专科、铁道专科。都比临床强一万倍。",
            ending={
                "icon": "💀", "title": "💀 死路！千万别！",
                "quote": "专科临床是死路。\n研究生只要五年制本科。\n等你能工作已经四十多了。换口腔！",
                "color": "#be123c",
            }
        )


# ---- Render Game Tab ----
if active_page == PAGE_LABELS[4]:
    st.markdown("### 🎮 选高薪专业闯关挑战")
    st.caption("回答几个问题，看看你的选择通向哪里。答错了别怪我说话难听——就业市场比我难听一百倍。")

    if not st.session_state.game_started:
        st.session_state.game_started = True

    # Reset button
    if st.session_state.game_step > 0:
        c1, c2 = st.columns([4, 1])
        with c2:
            if st.button("🔄 重来", use_container_width=True):
                for k in ["game_step","game_history","game_gender","game_wealth","game_score","game_major"]:
                    st.session_state[k] = DEFAULTS[k]
                st.rerun()

    render_game()

    # Show path
    if st.session_state.game_history:
        st.divider()
        path = " → ".join(st.session_state.game_history)
        st.caption(f"你的路径：{path}")


# ═══════════════════════════════════════════════════════════════
#  Footer
# ═══════════════════════════════════════════════════════════════

st.markdown("""
<div class="app-footer">
    ❄️ <strong>雪碧</strong> v0.3 · MIT License · 开源项目<br>
    非张雪峰或其机构官方产品 · 非教育考试院/高校官方产品<br>
    ⚠️ 仅供信息整理参考。填报志愿请以各省教育考试院、阳光高考网 (gaokao.chsi.com.cn) 及招生章程为准
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════
#  Export helper
# ═══════════════════════════════════════════════════════════════

def _export(prov: str, pf: dict, report, drafts, local_check) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    L = [
        f"# 雪碧·高考志愿分析报告",
        f"**{prov} · {pf.get('year','')} · 导出 {now}**",
        "", "---", "",
        "## 📋 考生画像",
        f"- 分数：{pf.get('score','')}  |  位次：{pf.get('rank') or '未提供'}",
        f"- 科类/选科：{pf.get('division','')}  |  批次：{pf.get('batch','')}",
        f"- 预算：{pf.get('budget','')}  |  城市：{pf.get('city_pref') or '无'}",
        f"- 专业：{pf.get('major_pref') or '无'}  |  就业：{pf.get('career') or '未提供'}",
        "", "---", "",
    ]
    if report:
        L += ["## 🤖 AI 分析报告",
              f"**定位**：{report.get('positioning',{}).get('summary','')}",
              f"**竞争力**：{report.get('positioning',{}).get('competitive_level','')}",
              f"**置信度**：{report.get('positioning',{}).get('confidence','')}",
              "", "### 🎯 冲·稳·保·垫"]
        s = report.get("strategy", {})
        for lb, k in [("冲刺","rush"),("稳妥","match"),("保底","safe"),("垫底","backup")]:
            L.append(f"- **{lb}**：{'、'.join(s.get(k,[]) or ['无'])}")
        L.append("")
        for m in report.get("major_advice", []):
            L.append(f"- **{m.get('direction','')}**：{m.get('fit_reason','')} | 风险：{m.get('risk','')}")
        L.append("")
        for r in report.get("risk_warnings", []):
            L.append(f"- ⚠️ {r}")
        L.append("")
    if drafts:
        L += ["## 📋 志愿草案",
              "| 学校 | 专业 | 城市 | 档位 | 学费 |",
              "|------|------|------|------|------|"]
        for d in drafts:
            L.append(f"| {d.school} | {d.major} | {d.city} | {d.tier} | {d.tuition} |")
        L.append("")
    if local_check:
        L += ["## 🔍 草案体检", format_check_report(local_check), ""]
    L += ["---", "", "> ⚠️ 本报告由 AI 生成，仅供信息整理参考。以官方文件为准。", "",
          "> ❄️ Generated by 雪碧·高考志愿决策助手 (MIT)"]
    return "\n".join(L)
