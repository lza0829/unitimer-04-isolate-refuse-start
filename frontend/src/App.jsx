import React, { useCallback, useEffect, useState } from "react";

const STAGES = [
  { id: "工作台", hint: "清空数据、登记日历单元，或一键跑通全流程" },
  { id: "日历单元", hint: "已登记的定时单元" },
  { id: "触发记录", hint: "到点或模拟触发留下的记录" },
  { id: "漏跑处理", hint: "漏跑记录的补跑或忽略" },
  { id: "运行实例", hint: "正在跑或已经结束的实例" },
  { id: "失败隔离", hint: "失败后被隔离的单元" },
  { id: "执行策略", hint: "并行、失败隔离、漏跑默认裁决" },
  { id: "日程核对", hint: "单元、触发、实例是否对齐，且未被隔离挡住" },
];

async function api(path, opts) {
  const r = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  return r.json();
}

function say(path, r) {
  if (!r) return { text: "无应答", bad: true };
  if (r.ok === false && r.err) return { text: r.err, bad: true };
  if (path === "/清空数据") return { text: `数据已清空 · 版本 ${r.清空版本 ?? "—"}` };
  if (path === "/登记日历单元") return { text: r.msg || `已登记日历单元 ${r.登记 ?? ""}`.trim() };
  if (path === "/模拟一次触发") return { text: `已写入触发 ${r.触发号}` };
  if (path === "/登记漏跑") return { text: `已登记漏跑 ${r.漏号}` };
  if (path === "/裁决漏跑") return { text: `漏跑 ${r.漏号} 已裁决为${r.裁决}` };
  if (path === "/启动运行实例") return { text: `实例 ${r.实例号} 已启动` };
  if (path === "/结束运行实例") {
    const pass = r.日程核对?.通过;
    return {
      text: `实例 ${r.实例号} 已结束为${r.结局}${r.隔离号 ? " · 已写入隔离 " + r.隔离号 : ""} · ${pass ? "日程核对通过" : "日程核对未齐"}`,
      bad: r.结局 === "失败" ? false : !pass,
    };
  }
  if (path === "/写入失败隔离") return { text: r.msg || `已隔离 ${r.隔离号}` };
  if (path === "/解除失败隔离") return { text: `已解除隔离 ${r.隔离号}` };
  if (path === "/保存执行策略") return { text: `策略已保存 · ${r.键}=${r.值}` };
  if (path === "/一键跑通") {
    const pass = r.日程核对?.通过;
    return {
      text: pass ? `全流程跑通 · 单元 ${r.日程核对?.单元号 || ""}` : (r.err || "全流程未齐"),
      bad: !pass,
    };
  }
  return { text: "已完成", bad: false };
}

function Sheet({ rows, cols }) {
  if (!rows?.length) return <p className="empty">这一页还没有行</p>;
  return (
    <div className="sheet">
      <table>
        <thead>
          <tr>{cols.map((c) => <th key={c.key}>{c.label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>{cols.map((c) => <td key={c.key}>{String(row[c.key] ?? "")}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function App() {
  const [stage, setStage] = useState("工作台");
  const [data, setData] = useState(null);
  const [flash, setFlash] = useState({ text: "", bad: false });

  const load = useCallback(async () => {
    const d = await api("/总览");
    setData(d);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const act = async (path, body) => {
    const r = await api(path, {
      method: "POST",
      body: body ? JSON.stringify(body) : undefined,
    });
    setFlash(say(path, r));
    await load();
  };

  const 核 = data?.日程核对;
  const stageMeta = STAGES.find((s) => s.id === stage);

  let ops = <p className="hint">本页以表格为主；操作在工作台或对应页面。</p>;
  if (stage === "工作台") {
    ops = (
      <div className="ops">
        <button className="primary" onClick={() => act("/清空数据")}>清空数据</button>
        <button onClick={() => act("/登记日历单元")}>登记日历单元</button>
        <button onClick={() => act("/模拟一次触发")}>模拟一次触发</button>
        <button onClick={() => act("/一键跑通")}>一键跑通</button>
      </div>
    );
  } else if (stage === "触发记录") {
    ops = (
      <div className="ops">
        <button onClick={() => act("/模拟一次触发")}>模拟一次触发</button>
      </div>
    );
  } else if (stage === "漏跑处理") {
    ops = (
      <div className="ops">
        <button onClick={() => act("/登记漏跑")}>登记漏跑</button>
        <button onClick={() => act("/裁决漏跑", { 裁决: "补跑" })}>裁决为补跑</button>
        <button onClick={() => act("/裁决漏跑", { 裁决: "忽略" })}>裁决为忽略</button>
      </div>
    );
  } else if (stage === "运行实例") {
    ops = (
      <div className="ops">
        <button className="primary" onClick={() => act("/启动运行实例")}>启动运行实例</button>
        <button onClick={() => act("/结束运行实例", { 结局: "成功" })}>结束为成功</button>
        <button className="danger" onClick={() => act("/结束运行实例", { 结局: "失败" })}>结束为失败</button>
      </div>
    );
  } else if (stage === "失败隔离") {
    ops = (
      <div className="ops">
        <button className="danger" onClick={() => act("/写入失败隔离")}>写入失败隔离</button>
        <button onClick={() => act("/解除失败隔离")}>解除失败隔离</button>
      </div>
    );
  } else if (stage === "执行策略") {
    ops = (
      <div className="ops">
        {(data?.执行策略 || []).map((p) => (
          <div className="policy-row" key={p.键}>
            <span>{p.键}</span>
            {p.键 === "漏跑默裁决" ? (
              <>
                <button onClick={() => act("/保存执行策略", { 键: p.键, 值: "补跑" })}>补跑</button>
                <button onClick={() => act("/保存执行策略", { 键: p.键, 值: "忽略" })}>忽略</button>
              </>
            ) : (
              <>
                <button onClick={() => act("/保存执行策略", { 键: p.键, 值: "是" })}>是</button>
                <button onClick={() => act("/保存执行策略", { 键: p.键, 值: "否" })}>否</button>
              </>
            )}
            <em style={{ color: "#8fa0b5", fontStyle: "normal", fontSize: "0.85rem" }}>当前 {p.值}</em>
          </div>
        ))}
      </div>
    );
  } else if (stage === "日程核对") {
    ops = (
      <div className="ops">
        <button onClick={() => load()}>重新读取核对</button>
      </div>
    );
  }

  let table = null;
  if (stage === "工作台" || stage === "日历单元") {
    table = (
      <Sheet
        rows={data?.日历单元}
        cols={[
          { key: "单元号", label: "单元号" },
          { key: "名称", label: "名称" },
          { key: "表达式摘要", label: "表达式摘要" },
          { key: "说明", label: "说明" },
          { key: "态", label: "状态" },
        ]}
      />
    );
  } else if (stage === "触发记录") {
    table = (
      <Sheet
        rows={data?.触发记录}
        cols={[
          { key: "触发号", label: "触发号" },
          { key: "单元号", label: "单元号" },
          { key: "计划时刻", label: "计划时刻" },
          { key: "实际时刻", label: "实际时刻" },
          { key: "结果", label: "结果" },
        ]}
      />
    );
  } else if (stage === "漏跑处理") {
    table = (
      <Sheet
        rows={data?.漏跑处理}
        cols={[
          { key: "漏号", label: "漏号" },
          { key: "触发号", label: "触发号" },
          { key: "单元号", label: "单元号" },
          { key: "裁决", label: "裁决" },
          { key: "裁决时", label: "裁决时" },
        ]}
      />
    );
  } else if (stage === "运行实例") {
    table = (
      <Sheet
        rows={data?.运行实例}
        cols={[
          { key: "实例号", label: "实例号" },
          { key: "单元号", label: "单元号" },
          { key: "触发号", label: "触发号" },
          { key: "态", label: "状态" },
          { key: "开始时", label: "开始时" },
          { key: "结束时", label: "结束时" },
        ]}
      />
    );
  } else if (stage === "失败隔离") {
    table = (
      <Sheet
        rows={data?.失败隔离}
        cols={[
          { key: "隔离号", label: "隔离号" },
          { key: "单元号", label: "单元号" },
          { key: "原因", label: "原因" },
          { key: "态", label: "状态" },
          { key: "写入时", label: "写入时" },
        ]}
      />
    );
  } else if (stage === "执行策略") {
    table = (
      <Sheet
        rows={data?.执行策略}
        cols={[
          { key: "键", label: "策略" },
          { key: "值", label: "当前值" },
          { key: "说明", label: "说明" },
        ]}
      />
    );
  } else if (stage === "日程核对") {
    table = (
      <>
        <div className="check-grid">
          <div className={`check-card ${核?.单元已启用 ? "ok" : "bad"}`}>
            <strong>单元已启用</strong>
            <span>{核?.单元已启用 ? "是" : "否"}</span>
          </div>
          <div className={`check-card ${核?.触发已齐 ? "ok" : "bad"}`}>
            <strong>触发已齐</strong>
            <span>{核?.触发已齐 ? "是" : "否"}</span>
          </div>
          <div className={`check-card ${核?.实例已齐 ? "ok" : "bad"}`}>
            <strong>实例已齐</strong>
            <span>{核?.实例已齐 ? "是" : "否"}</span>
          </div>
          <div className={`check-card ${!核?.隔离挡着 ? "ok" : "bad"}`}>
            <strong>隔离未挡</strong>
            <span>{核?.隔离挡着 ? "挡住" : "畅通"}</span>
          </div>
          <div className={`check-card ${核?.通过 ? "ok" : "bad"}`}>
            <strong>核对结果</strong>
            <span>{核?.通过 ? "通过" : "未齐"}</span>
          </div>
        </div>
        {!核?.通过 && <p className="hint">{核?.原因}</p>}
        <Sheet
          rows={data?.运行实例}
          cols={[
            { key: "实例号", label: "实例号" },
            { key: "单元号", label: "单元号" },
            { key: "态", label: "状态" },
          ]}
        />
      </>
    );
  }

  return (
    <div className="app">
      <header className="brand-bar">
        <h1>定时脊</h1>
        <p>日历单元到点触发，漏跑可裁决，同一单元的运行实例受互斥策略约束，失败可隔离，日程核对把单元、触发与实例对齐。</p>
      </header>
      <nav className="cal-nav" aria-label="主导航">
        {STAGES.map((s) => (
          <button
            key={s.id}
            type="button"
            className={stage === s.id ? "active" : ""}
            onClick={() => setStage(s.id)}
          >
            {s.id}
          </button>
        ))}
      </nav>
      <div className="main">
        <aside className="panel">
          <h2>{stage}</h2>
          <p className="hint">{stageMeta?.hint}</p>
          {ops}
          {flash.text ? <div className={`flash ${flash.bad ? "bad" : ""}`}>{flash.text}</div> : null}
        </aside>
        <section className="panel">{table}</section>
      </div>
    </div>
  );
}
