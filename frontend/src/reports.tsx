import { Link, useSearchParams } from "react-router-dom";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";
import {
  Activity,
  CheckCheck,
  ClipboardList,
  Clock3,
  Plus,
  Search,
  Download,
} from "lucide-react";
import { useData, Load, Row, Tag, date, states, priorities } from "./shared";
export function Table({ rows }: { rows: Row[] }) {
  return (
    <div className="table-wrap complaint-table">
      <div className="mobile-report-list">
        {rows.map((c) => (
          <article key={c.id}>
            <small>{c.ticket}</small>
            <Link to={"/app/report/" + c.id}>
              <strong>{c.title}</strong>
            </Link>
            <p>{c.location}</p>
            <div className="actions">
              <Tag value={c.status} />
              <Tag value={c.priority} />
            </div>
            <small className="mobile-deadline">Due {date(c.deadline)}</small>
          </article>
        ))}
      </div>
      <table>
        <thead>
          <tr>
            {["Report", "Location", "Priority", "Status", "Deadline"].map(
              (h) => (
                <th key={h}>{h}</th>
              ),
            )}
          </tr>
        </thead>
        <tbody>
          {rows.map((c) => (
            <tr key={c.id}>
              <td>
                <Link to={"/app/report/" + c.id}>
                  <small>{c.ticket}</small>
                  <strong>{c.title}</strong>
                </Link>
              </td>
              <td>{c.location}</td>
              <td>
                <Tag value={c.priority} />
              </td>
              <td>
                <Tag value={c.status} />
              </td>
              <td>{date(c.deadline)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p className="pad">No reports match this view.</p>}
    </div>
  );
}
export function Filters({
  params,
  set,
  dates = false,
}: {
  params: URLSearchParams;
  set: (v: URLSearchParams) => void;
  dates?: boolean;
}) {
  const cat = useData("catalog/");
  function change(k: string, v: string) {
    const p = new URLSearchParams(params);
    p.delete("page");
    v ? p.set(k, v) : p.delete(k);
    set(p);
  }
  return (
    <div className="filters">
      {!dates && (
        <label className="search">
          <Search size={16} />
          <input
            aria-label="Search reports"
            placeholder="Search reports…"
            value={params.get("search") || ""}
            onChange={(e) => change("search", e.target.value)}
          />
        </label>
      )}
      {Object.entries({
        ...(dates
          ? {}
          : {
              status: states,
              priority: priorities,
              sort: ["oldest", "deadline", "title"],
            }),
        category: cat.data?.categories.map((c: Row) => c.name) || [],
        department: cat.data?.departments.map((d: Row) => d.name) || [],
      }).map(([key, vals]) => (
        <select
          key={key}
          aria-label={key}
          value={params.get(key) || ""}
          onChange={(e) => change(key, e.target.value)}
        >
          <option value="">
            {key === "sort" ? "Newest first" : "All " + key}
          </option>
          {(vals as string[]).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
      ))}
      {["from", "to"].map((k) => (
        <label key={k}>
          {k}
          <input
            type="date"
            aria-label={k === "from" ? "From date" : "To date"}
            min={k === "to" ? params.get("from") || undefined : undefined}
            max={k === "from" ? params.get("to") || undefined : undefined}
            value={params.get(k) || ""}
            onChange={(e) => change(k, e.target.value)}
          />
        </label>
      ))}
      {params.size > 0 && (
        <button onClick={() => set(new URLSearchParams())}>
          Clear filters
        </button>
      )}
    </div>
  );
}
export function Reports({ user }: { user: Row }) {
  const [p, set] = useSearchParams(),
    q = useData("complaints/?" + p);
  const page = Number(p.get("page") || 1);
  function move(n: number) {
    const next = new URLSearchParams(p);
    next.set("page", String(n));
    set(next);
  }
  return (
    <>
      <div className="page-head">
        <div>
          <div className="eyebrow">SERVICE DESK</div>
          <h1>Complaints</h1>
        </div>
        {user.role === "student" ? (
          <Link className="button primary" to="/app/new">
            <Plus size={16} /> New report
          </Link>
        ) : (
          ["admin", "hod"].includes(user.role) && (
            <a className="button" href={"/api/reports/?" + p}>
              <Download size={16} /> Export CSV
            </a>
          )
        )}
      </div>
      <Filters params={p} set={set} />
      <section className="panel">
        {q.data ? (
          <>
            <Table rows={q.data.rows} />
            <div className="pager">
              <span>{q.data.count} reports</span>
              <button disabled={page === 1} onClick={() => move(page - 1)}>
                Previous
              </button>
              <span>
                Page {page} of {Math.max(1, Math.ceil(q.data.count / 12))}
              </span>
              <button
                disabled={page * 12 >= q.data.count}
                onClick={() => move(page + 1)}
              >
                Next
              </button>
            </div>
          </>
        ) : (
          <Load error={q.error} />
        )}
      </section>
    </>
  );
}
const colors = [
  "#007d72",
  "#e9ae59",
  "#6987a9",
  "#99bba9",
  "#a87888",
  "#9c8bb6",
  "#adbecc",
  "#708479",
];
function Chart({
  title,
  data,
  type = "bar",
}: {
  title: string;
  data: Row[];
  type?: string;
}) {
  return (
    <section className="panel chart">
      <h3>{title}</h3>
      {data.length ? (
        <ResponsiveContainer width="100%" height={220}>
          {type === "pie" ? (
            <PieChart>
              <Pie
                isAnimationActive={false}
                data={data}
                dataKey="value"
                nameKey="name"
                innerRadius={45}
                outerRadius={82}
              >
                {data.map((_, i) => (
                  <Cell key={i} fill={colors[i % colors.length]} />
                ))}
              </Pie>
              <Tooltip />
              <Legend
                iconType="circle"
                iconSize={8}
                wrapperStyle={{ fontSize: 11 }}
              />
            </PieChart>
          ) : type === "area" ? (
            <AreaChart data={data}>
              <XAxis
                dataKey="name"
                tickFormatter={(v) =>
                  new Date(v).toLocaleString(undefined, { month: "short" })
                }
              />
              <YAxis width={30} />
              <Tooltip />
              <Area
                isAnimationActive={false}
                dataKey="value"
                stroke="#007d72"
                fill="#c9e8df"
                type="monotone"
              />
            </AreaChart>
          ) : (
            <BarChart layout="vertical" data={data}>
              <XAxis type="number" hide />
              <YAxis
                type="category"
                dataKey="name"
                width={110}
                tick={{ fontSize: 10 }}
              />
              <Tooltip />
              <Bar
                isAnimationActive={false}
                dataKey="value"
                fill="#298576"
                radius={[0, 4, 4, 0]}
              />
            </BarChart>
          )}
        </ResponsiveContainer>
      ) : (
        <p>No reports in this period.</p>
      )}
    </section>
  );
}
export function Dashboard({
  user,
  analytics = false,
}: {
  user: Row;
  analytics?: boolean;
}) {
  const [p, set] = useSearchParams(),
    q = useData("analytics/?" + (analytics ? p : "")),
    recent = useData(
      "complaints/?" + (user.role === "staff" ? "sort=deadline" : ""),
    );
  const d = q.data;
  return (
    <>
      <div className="page-head">
        <div>
          <div className="eyebrow">
            {user.role === "hod" ? "DEPARTMENT" : user.role.toUpperCase()}{" "}
            WORKSPACE
          </div>
          <h1>{analytics ? "Reports & analytics" : "Campus overview"}</h1>
          <p>
            {analytics
              ? "Explore service patterns calculated from live complaint records."
              : "Welcome back, " +
                user.name +
                ". " +
                (user.role === "staff"
                  ? "Review assigned work and upcoming deadlines."
                  : user.role === "admin"
                    ? "Monitor campus-wide activity and staff workload."
                    : user.role === "hod"
                      ? "Review infrastructure performance for your department."
                      : "Track your reports and verify completed repairs.")}
          </p>
        </div>
        {user.role === "student" && (
          <Link className="button primary" to="/app/new">
            <Plus size={17} /> New report
          </Link>
        )}
        {analytics && (
          <a className="button" href={"/api/reports/?" + p}>
            Export CSV
          </a>
        )}
      </div>
      {analytics && <Filters params={p} set={set} dates />}
      {d ? (
        <>
          <div className="kpis">
            {[
              ["Total reports", d.total, ClipboardList],
              ["Active reports", d.active, Activity],
              ["Resolved", d.resolved, CheckCheck],
              [
                user.role === "student" ? "To verify" : "Overdue",
                user.role === "student" ? d.verification : d.overdue,
                Clock3,
              ],
            ].map(([s, v, icon]) => {
              const I = icon as typeof Activity;
              return (
                <article key={s}>
                  <span className="icon-box">
                    <I size={19} />
                  </span>
                  <p>{s}</p>
                  <strong>{v}</strong>
                </article>
              );
            })}
          </div>
          <div className="charts">
            <Chart title="Complaint volume" data={d.months} type="area" />
            <Chart title="Status distribution" data={d.statuses} type="pie" />
          </div>
          {!analytics && (
            <div className="quick-actions">
              <div>
                <strong>
                  {user.role === "student"
                    ? "Your next step"
                    : user.role === "staff"
                      ? "Focus on today's repairs"
                      : "Keep campus work moving"}
                </strong>
                <p>
                  {user.role === "student"
                    ? "Check completed repairs and let the team know if the issue is resolved."
                    : user.role === "staff"
                      ? "Open your assigned queue to record progress and upload repair evidence."
                      : "Review new reports, monitor deadlines, and follow up on outstanding work."}
                </p>
              </div>
              <Link
                className="button"
                to={
                  "/app/complaints?status=" +
                  encodeURIComponent(
                    user.role === "student"
                      ? "Awaiting verification"
                      : user.role === "staff"
                        ? "Assigned"
                        : "Submitted",
                  )
                }
              >
                {user.role === "student"
                  ? "Verify repairs"
                  : user.role === "staff"
                    ? "View assigned tasks"
                    : "Review new reports"}
              </Link>
            </div>
          )}
          {!analytics && ["admin", "hod"].includes(user.role) && (
            <div className="charts">
              <Chart
                title={
                  user.role === "admin"
                    ? "Active staff workload"
                    : "Reports by priority"
                }
                data={user.role === "admin" ? d.workload : d.priorities}
              />
              <Chart title="Reports by category" data={d.categories} />
            </div>
          )}
          {(analytics || user.role === "admin" || user.role === "hod") && (
            <>
              <div className="stats">
                {Object.entries({
                  Critical: d.critical,
                  "Due in 24h": d.soon,
                  "Mean repair time": d.hours == null ? "—" : d.hours + "h",
                  "Resolution rate": d.total
                    ? Math.round((100 * d.resolved) / d.total) + "%"
                    : "—",
                  "SLA compliance": d.sla == null ? "—" : d.sla + "%",
                  Satisfaction: d.satisfaction?.toFixed(1) || "—",
                }).map(([k, v]) => (
                  <div key={k}>
                    <small>{k}</small>
                    <strong>{String(v)}</strong>
                  </div>
                ))}
              </div>
              {analytics && (
                <>
                  <div className="charts">
                    {[
                      ["By category", "categories"],
                      ["By department", "departments"],
                      ["By priority", "priorities"],
                      ["By building", "buildings"],
                      ["Active staff workload", "workload"],
                    ].map(([t, k]) => (
                      <Chart key={k} title={t} data={d[k]} />
                    ))}
                  </div>
                  <Chart
                    title="Average resolution time (hours)"
                    data={d.resolutionTrend}
                    type="area"
                  />
                  <section className="panel pad">
                    <h3>Building complaint intensity</h3>
                    <div className="table-wrap">
                      <table>
                        <thead>
                          <tr>
                            <th>Building</th>
                            {d.categories.map((c: Row) => (
                              <th key={c.name}>{c.name}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {d.buildings.map((b: Row) => (
                            <tr key={b.name}>
                              <th>{b.name}</th>
                              {d.categories.map((c: Row) => {
                                const n =
                                  d.matrix.find(
                                    (m: Row) =>
                                      m.building === b.name &&
                                      m.issue === c.name,
                                  )?.value || 0;
                                return (
                                  <td
                                    key={c.name}
                                    style={{
                                      background:
                                        "rgba(0,130,95," +
                                        Math.min(0.65, n * 0.04) +
                                        ")",
                                    }}
                                  >
                                    {n}
                                  </td>
                                );
                              })}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </section>
                  <section className="panel pad">
                    <h3>Recurring issues</h3>
                    {d.recurring.map((r: Row, i: number) => (
                      <p className="preview-row" key={i}>
                        {r.category__name} · {r.location__name}{" "}
                        {r.location__number}
                        <b>{r.value} reports</b>
                      </p>
                    ))}
                    {!d.recurring.length && (
                      <p>No repeated issues in this period.</p>
                    )}
                  </section>
                </>
              )}
            </>
          )}
        </>
      ) : (
        <Load error={q.error} />
      )}
      <section className="panel">
        <div className="panel-head">
          <h3>{user.role === "staff" ? "Task queue" : "Recent reports"}</h3>
          <Link to="/app/complaints">View all →</Link>
        </div>
        {recent.data ? (
          <Table rows={recent.data.rows.slice(0, 5)} />
        ) : (
          <Load error={recent.error} />
        )}
      </section>
    </>
  );
}
