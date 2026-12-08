from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app import service

api = APIRouter(prefix="/api")


class 触发体(BaseModel):
    单元号: str | None = None


class 漏跑体(BaseModel):
    单元号: str | None = None


class 裁决体(BaseModel):
    漏号: str | None = None
    裁决: str = "补跑"


class 启体(BaseModel):
    单元号: str | None = None
    触发号: str | None = None


class 结束体(BaseModel):
    实例号: str | None = None
    结局: str = "成功"


class 隔离体(BaseModel):
    单元号: str | None = None
    原因: str = "手动隔离"


class 解除体(BaseModel):
    隔离号: str | None = None


class 策略体(BaseModel):
    键: str
    值: str


@api.get("/健康")
def 健康():
    return {"ok": True, "名": "定时脊"}


@api.get("/总览")
def 总览():
    return service.总览()


@api.get("/日程核对")
def 日程核对():
    return service.日程核对()


@api.post("/清空数据")
def 清空数据():
    return service.清空数据()


@api.post("/登记日历单元")
def 登记日历单元():
    return service.登记日历单元()


@api.post("/模拟一次触发")
def 模拟一次触发(body: 触发体 = 触发体()):
    return service.模拟一次触发(body.单元号)


@api.post("/登记漏跑")
def 登记漏跑(body: 漏跑体 = 漏跑体()):
    return service.登记漏跑(body.单元号)


@api.post("/裁决漏跑")
def 裁决漏跑(body: 裁决体 = 裁决体()):
    return service.裁决漏跑(body.漏号, body.裁决)


@api.post("/启动运行实例")
def 启动运行实例(body: 启体 = 启体()):
    return service.启动运行实例(body.单元号, body.触发号)


@api.post("/结束运行实例")
def 结束运行实例(body: 结束体 = 结束体()):
    return service.结束运行实例(body.实例号, body.结局)


@api.post("/写入失败隔离")
def 写入失败隔离(body: 隔离体 = 隔离体()):
    return service.写入失败隔离(body.单元号, body.原因)


@api.post("/解除失败隔离")
def 解除失败隔离(body: 解除体 = 解除体()):
    return service.解除失败隔离(body.隔离号)


@api.post("/保存执行策略")
def 保存执行策略(body: 策略体):
    return service.保存执行策略(body.键, body.值)


@api.post("/一键跑通")
def 一键跑通():
    return service.一键跑通()
