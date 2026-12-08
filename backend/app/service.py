from __future__ import annotations

import json
from datetime import datetime, timezone

from app.db import connect, rows
from app.seed import 预置目录


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _next(con, prefix: str, table: str) -> str:
    n = con.execute(f"SELECT COUNT(*) AS c FROM {table}").fetchone()["c"] + 1
    return f"{prefix}{n:03d}"


def _策略(con, 键: str) -> str:
    r = rows(con, "SELECT 值 FROM 执行策略 WHERE 键=?", (键,))
    return r[0]["值"] if r else ""


def 日程核对(con=None) -> dict:
    own = con is None
    if own:
        con = connect()
    单元 = rows(con, "SELECT * FROM 日历单元 WHERE 态='启用' ORDER BY 单元号")
    单元有 = bool(单元)
    触发 = []
    实例 = []
    单元号 = ""
    if 单元:
        单元号 = 单元[0]["单元号"]
        触发 = rows(
            con,
            "SELECT * FROM 触发记录 WHERE 单元号=? AND 结果 IN ('已触发','补跑') ORDER BY 触发号",
            (单元号,),
        )
        实例 = rows(
            con,
            "SELECT * FROM 运行实例 WHERE 单元号=? AND 态 IN ('运行中','成功') ORDER BY 实例号",
            (单元号,),
        )
    触发齐 = bool(触发)
    实例齐 = bool(实例)
    隔离挡 = bool(
        rows(con, "SELECT 1 FROM 失败隔离 WHERE 单元号=? AND 态='隔离中' LIMIT 1", (单元号,))
    ) if 单元号 else False
    通过 = 单元有 and 触发齐 and 实例齐 and not 隔离挡
    out = {
        "通过": 通过,
        "单元号": 单元号,
        "单元已启用": 单元有,
        "触发已齐": 触发齐,
        "实例已齐": 实例齐,
        "隔离挡着": 隔离挡,
        "原因": ""
        if 通过
        else "核对未齐：需要启用中的日历单元、有效触发、可核实例，且该单元不在隔离中",
    }
    if own:
        con.close()
    return out


def 总览() -> dict:
    con = connect()
    out = {
        "日历单元": rows(con, "SELECT * FROM 日历单元 ORDER BY 单元号"),
        "触发记录": rows(con, "SELECT * FROM 触发记录 ORDER BY 触发号"),
        "漏跑处理": rows(con, "SELECT * FROM 漏跑处理 ORDER BY 漏号"),
        "运行实例": rows(con, "SELECT * FROM 运行实例 ORDER BY 实例号"),
        "失败隔离": rows(con, "SELECT * FROM 失败隔离 ORDER BY 隔离号"),
        "执行策略": rows(con, "SELECT * FROM 执行策略 ORDER BY 键"),
        "空桩": [r["名"] for r in rows(con, "SELECT 名 FROM 空桩名录 ORDER BY 名")],
        "日程核对": 日程核对(con),
    }
    con.close()
    return out


def 清空数据() -> dict:
    con = connect()
    for t in ("失败隔离", "运行实例", "漏跑处理", "触发记录", "日历单元"):
        con.execute(f"DELETE FROM {t}")
    gen = int(con.execute("SELECT 值 FROM 元 WHERE 键='清空版本'").fetchone()["值"]) + 1
    con.execute("UPDATE 元 SET 值=? WHERE 键='清空版本'", (str(gen),))
    con.commit()
    con.close()
    return {"ok": True, "清空版本": gen}


def 登记日历单元() -> dict:
    con = connect()
    if rows(con, "SELECT 1 FROM 日历单元 LIMIT 1"):
        con.close()
        return {"ok": True, "msg": "日历单元已在"}
    path = 预置目录() / "预置日历单元.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    n = 0
    last = ""
    for item in data:
        单元号 = _next(con, "单", "日历单元")
        con.execute(
            "INSERT INTO 日历单元(单元号,名称,表达式摘要,说明,态) VALUES (?,?,?,?,?)",
            (单元号, item["名称"], item["表达式摘要"], item.get("说明", ""), "启用"),
        )
        last = 单元号
        n += 1
    con.commit()
    con.close()
    return {"ok": True, "登记": n, "单元号": last}


def 模拟一次触发(单元号: str | None = None) -> dict:
    con = connect()
    if not 单元号:
        单 = rows(con, "SELECT * FROM 日历单元 WHERE 态='启用' ORDER BY 单元号 LIMIT 1")
        if not 单:
            con.close()
            return {"ok": False, "err": "无启用中的日历单元"}
        单元号 = 单[0]["单元号"]
    else:
        单 = rows(con, "SELECT * FROM 日历单元 WHERE 单元号=? AND 态='启用'", (单元号,))
        if not 单:
            con.close()
            return {"ok": False, "err": "无此启用中的日历单元"}
    if rows(con, "SELECT 1 FROM 失败隔离 WHERE 单元号=? AND 态='隔离中'", (单元号,)):
        con.close()
        return {"ok": False, "err": "该单元处于失败隔离，不能触发"}
    触发号 = _next(con, "触", "触发记录")
    now = _now()
    con.execute(
        "INSERT INTO 触发记录(触发号,单元号,计划时刻,实际时刻,结果) VALUES (?,?,?,?,?)",
        (触发号, 单元号, now, now, "已触发"),
    )
    con.commit()
    con.close()
    return {"ok": True, "触发号": 触发号, "单元号": 单元号}


def 登记漏跑(单元号: str | None = None) -> dict:
    con = connect()
    if not 单元号:
        单 = rows(con, "SELECT * FROM 日历单元 WHERE 态='启用' ORDER BY 单元号 LIMIT 1")
        if not 单:
            con.close()
            return {"ok": False, "err": "无启用中的日历单元"}
        单元号 = 单[0]["单元号"]
    触发号 = _next(con, "触", "触发记录")
    now = _now()
    con.execute(
        "INSERT INTO 触发记录(触发号,单元号,计划时刻,实际时刻,结果) VALUES (?,?,?,?,?)",
        (触发号, 单元号, now, "", "漏跑"),
    )
    漏号 = _next(con, "漏", "漏跑处理")
    默 = _策略(con, "漏跑默裁决") or "补跑"
    con.execute(
        "INSERT INTO 漏跑处理(漏号,触发号,单元号,裁决,裁决时) VALUES (?,?,?,?,?)",
        (漏号, 触发号, 单元号, f"待定({默})", ""),
    )
    con.commit()
    con.close()
    return {"ok": True, "漏号": 漏号, "触发号": 触发号, "单元号": 单元号}


def 裁决漏跑(漏号: str | None = None, 裁决: str = "补跑") -> dict:
    if 裁决 not in ("补跑", "忽略"):
        return {"ok": False, "err": "裁决只许补跑或忽略"}
    con = connect()
    if not 漏号:
        行 = rows(con, "SELECT * FROM 漏跑处理 WHERE 裁决时='' ORDER BY 漏号 LIMIT 1")
        if not 行:
            con.close()
            return {"ok": False, "err": "没有待裁决的漏跑"}
        漏号 = 行[0]["漏号"]
    行 = rows(con, "SELECT * FROM 漏跑处理 WHERE 漏号=?", (漏号,))
    if not 行:
        con.close()
        return {"ok": False, "err": "无此漏跑记录"}
    row = 行[0]
    now = _now()
    con.execute("UPDATE 漏跑处理 SET 裁决=?, 裁决时=? WHERE 漏号=?", (裁决, now, 漏号))
    if 裁决 == "补跑":
        con.execute(
            "UPDATE 触发记录 SET 结果='补跑', 实际时刻=? WHERE 触发号=?",
            (now, row["触发号"]),
        )
    else:
        con.execute(
            "UPDATE 触发记录 SET 结果='忽略' WHERE 触发号=?",
            (row["触发号"],),
        )
    con.commit()
    con.close()
    return {"ok": True, "漏号": 漏号, "裁决": 裁决}


def 启动运行实例(单元号: str | None = None, 触发号: str | None = None) -> dict:
    con = connect()
    if not 单元号:
        单 = rows(con, "SELECT * FROM 日历单元 WHERE 态='启用' ORDER BY 单元号 LIMIT 1")
        if not 单:
            con.close()
            return {"ok": False, "err": "无启用中的日历单元"}
        单元号 = 单[0]["单元号"]
    if rows(con, "SELECT 1 FROM 失败隔离 WHERE 单元号=? AND 态='隔离中'", (单元号,)):
        con.close()
        return {"ok": False, "err": "该单元处于失败隔离，不能启动实例"}
    允许并行 = _策略(con, "允许并行实例") == "是"
    忙 = rows(con, "SELECT * FROM 运行实例 WHERE 单元号=? AND 态='运行中'", (单元号,))
    if 忙 and not 允许并行:
        con.close()
        return {"ok": False, "err": "该单元已有运行中的实例，当前策略不允许并行"}
    if not 触发号:
        触 = rows(
            con,
            "SELECT * FROM 触发记录 WHERE 单元号=? AND 结果 IN ('已触发','补跑') ORDER BY 触发号 DESC LIMIT 1",
            (单元号,),
        )
        if not 触:
            con.close()
            return {"ok": False, "err": "没有可关联的有效触发"}
        触发号 = 触[0]["触发号"]
    实例号 = _next(con, "例", "运行实例")
    con.execute(
        "INSERT INTO 运行实例(实例号,单元号,触发号,态,开始时,结束时) VALUES (?,?,?,?,?,?)",
        (实例号, 单元号, 触发号, "运行中", _now(), ""),
    )
    con.commit()
    con.close()
    return {"ok": True, "实例号": 实例号, "单元号": 单元号, "触发号": 触发号}


def 结束运行实例(实例号: str | None = None, 结局: str = "成功") -> dict:
    if 结局 not in ("成功", "失败"):
        return {"ok": False, "err": "结局只许成功或失败"}
    con = connect()
    if not 实例号:
        行 = rows(con, "SELECT * FROM 运行实例 WHERE 态='运行中' ORDER BY 实例号 LIMIT 1")
        if not 行:
            con.close()
            return {"ok": False, "err": "没有运行中的实例"}
        实例号 = 行[0]["实例号"]
    行 = rows(con, "SELECT * FROM 运行实例 WHERE 实例号=?", (实例号,))
    if not 行:
        con.close()
        return {"ok": False, "err": "无此实例"}
    if 行[0]["态"] != "运行中":
        con.close()
        return {"ok": False, "err": "实例不在运行中"}
    now = _now()
    con.execute(
        "UPDATE 运行实例 SET 态=?, 结束时=? WHERE 实例号=?",
        (结局, now, 实例号),
    )
    隔离号 = ""
    if 结局 == "失败" and _策略(con, "失败后隔离") == "是":
        隔离号 = _next(con, "隔", "失败隔离")
        con.execute(
            "INSERT INTO 失败隔离(隔离号,单元号,原因,态,写入时) VALUES (?,?,?,?,?)",
            (隔离号, 行[0]["单元号"], f"实例{实例号}失败", "隔离中", now),
        )
    con.commit()
    核 = 日程核对(con)
    con.close()
    return {"ok": True, "实例号": 实例号, "结局": 结局, "隔离号": 隔离号, "日程核对": 核}


def 写入失败隔离(单元号: str | None = None, 原因: str = "手动隔离") -> dict:
    con = connect()
    if not 单元号:
        单 = rows(con, "SELECT * FROM 日历单元 ORDER BY 单元号 LIMIT 1")
        if not 单:
            con.close()
            return {"ok": False, "err": "无日历单元"}
        单元号 = 单[0]["单元号"]
    if rows(con, "SELECT 1 FROM 失败隔离 WHERE 单元号=? AND 态='隔离中'", (单元号,)):
        con.close()
        return {"ok": True, "msg": "该单元已在隔离中"}
    隔离号 = _next(con, "隔", "失败隔离")
    con.execute(
        "INSERT INTO 失败隔离(隔离号,单元号,原因,态,写入时) VALUES (?,?,?,?,?)",
        (隔离号, 单元号, 原因, "隔离中", _now()),
    )
    con.commit()
    con.close()
    return {"ok": True, "隔离号": 隔离号, "单元号": 单元号}


def 解除失败隔离(隔离号: str | None = None) -> dict:
    con = connect()
    if not 隔离号:
        行 = rows(con, "SELECT * FROM 失败隔离 WHERE 态='隔离中' ORDER BY 隔离号 LIMIT 1")
        if not 行:
            con.close()
            return {"ok": False, "err": "没有隔离中的记录"}
        隔离号 = 行[0]["隔离号"]
    con.execute("UPDATE 失败隔离 SET 态='已解除' WHERE 隔离号=?", (隔离号,))
    con.commit()
    con.close()
    return {"ok": True, "隔离号": 隔离号}


def 保存执行策略(键: str, 值: str) -> dict:
    if 键 not in ("允许并行实例", "失败后隔离", "漏跑默裁决"):
        return {"ok": False, "err": "不认识的策略键"}
    if 键 == "漏跑默裁决" and 值 not in ("补跑", "忽略"):
        return {"ok": False, "err": "漏跑默裁决只许补跑或忽略"}
    if 键 != "漏跑默裁决" and 值 not in ("是", "否"):
        return {"ok": False, "err": "该策略只许是或否"}
    con = connect()
    con.execute("UPDATE 执行策略 SET 值=? WHERE 键=?", (值, 键))
    con.commit()
    con.close()
    return {"ok": True, "键": 键, "值": 值}


def 一键跑通() -> dict:
    清空数据()
    r1 = 登记日历单元()
    if not r1.get("ok"):
        return r1
    r2 = 模拟一次触发()
    if not r2.get("ok"):
        return r2
    r3 = 启动运行实例(触发号=r2.get("触发号"))
    if not r3.get("ok"):
        return r3
    r4 = 结束运行实例(实例号=r3.get("实例号"), 结局="成功")
    if not r4.get("ok"):
        return r4
    核 = 日程核对()
    return {"ok": 核["通过"], "日程核对": 核, "err": "" if 核["通过"] else 核["原因"]}
