from __future__ import annotations

import os
from pathlib import Path

from app.db import connect

STUBS = ['漏触发补记', '同单元互斥', '失败即隔离', '隔离后拒启', '策略改动生效窗', '触发幂等键', '双点并发互斥', '漏跑超时作废', '实例半截回滚', '跨单元禁借槽', '日历停用拒触发', '表达式世代钉', '忙点改策略拒', '邻单元禁串触发', '实例哈希核对', '触发序空洞搁置', '失败次数顶格', '隔离世代钉', '补跑与忽略互斥', '结束态禁再启', '单元迁册闸', '热切启停交错']


def 预置目录() -> Path:
    return Path(os.environ.get("预置目录", str(Path(__file__).resolve().parents[2] / "fixtures")))


def 初始化库() -> None:
    con = connect()
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS 元(
          键 TEXT PRIMARY KEY,
          值 TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS 日历单元(
          单元号 TEXT PRIMARY KEY,
          名称 TEXT NOT NULL,
          表达式摘要 TEXT NOT NULL,
          说明 TEXT NOT NULL DEFAULT '',
          态 TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS 触发记录(
          触发号 TEXT PRIMARY KEY,
          单元号 TEXT NOT NULL,
          计划时刻 TEXT NOT NULL,
          实际时刻 TEXT NOT NULL,
          结果 TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS 漏跑处理(
          漏号 TEXT PRIMARY KEY,
          触发号 TEXT NOT NULL,
          单元号 TEXT NOT NULL,
          裁决 TEXT NOT NULL,
          裁决时 TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS 运行实例(
          实例号 TEXT PRIMARY KEY,
          单元号 TEXT NOT NULL,
          触发号 TEXT NOT NULL,
          态 TEXT NOT NULL,
          开始时 TEXT NOT NULL,
          结束时 TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS 失败隔离(
          隔离号 TEXT PRIMARY KEY,
          单元号 TEXT NOT NULL,
          原因 TEXT NOT NULL,
          态 TEXT NOT NULL,
          写入时 TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS 执行策略(
          键 TEXT PRIMARY KEY,
          值 TEXT NOT NULL,
          说明 TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS 空桩名录(
          名 TEXT PRIMARY KEY
        );
        """
    )
    for name in STUBS:
        con.execute("INSERT OR IGNORE INTO 空桩名录(名) VALUES (?)", (name,))
    defaults = [
        ("允许并行实例", "否", "同一日历单元同时是否允许多个运行中实例"),
        ("失败后隔离", "是", "实例失败结束时是否自动写入失败隔离"),
        ("漏跑默裁决", "补跑", "新漏跑记录的默认裁决倾向"),
    ]
    for k, v, note in defaults:
        con.execute(
            "INSERT OR IGNORE INTO 执行策略(键,值,说明) VALUES (?,?,?)",
            (k, v, note),
        )
    con.execute("INSERT OR IGNORE INTO 元(键,值) VALUES ('清空版本','0')")
    con.commit()
    con.close()
