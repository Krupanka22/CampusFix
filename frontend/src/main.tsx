import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  Routes,
  Route,
  Link,
  NavLink,
  Navigate,
  useNavigate,
  useLocation,
} from "react-router-dom";
import { client } from "./session";
import { QueryClientProvider } from "@tanstack/react-query";
import {
  Menu,
  LayoutDashboard,
  ClipboardList,
  ChartColumn,
  Bell,
  Settings,
  LogOut,
  Plus,
  Search,
  Users,
  Building2,
  History,
  ChevronRight,
} from "lucide-react";
import { Landing, Auth } from "./public";
import { Reports, Dashboard } from "./reports";
import { NewReport, Ticket } from "./ticket";
import {
  Row,
  api,
  useData,
  useAction,
  Brand,
  Load,
  Field,
  date,
} from "./shared";
import { Appearance } from "./extra";
import { Directory } from "./directory";
import "./style.css";
function Notices() {
  const q = useData("notifications/"),
    a = useAction();
  return (
    <>
      <div className="page-head">
        <h1>Notifications</h1>
        <button
          disabled={a.busy || !q.data?.unread}
          onClick={() =>
            a.run(async () => {
              await api("notifications/", {});
            })
          }
        >
          {a.busy ? "Updating..." : "Mark all as read"}
        </button>
      </div>
      <section className="panel">
        {q.data ? (
          q.data.rows.map((n: Row) => (
            <div
              key={n.id}
              className={
                "notice notification-row " + (!n.read ? "is-unread" : "")
              }
            >
              <Bell size={17} />
              <div>
                <strong>
                  {n.can_open ? (
                    <Link to={"/app/report/" + n.complaint_id}>
                      {n.message}
                    </Link>
                  ) : (
                    n.message
                  )}
                </strong>
                <small>{date(n.created)}</small>
              </div>
              {!n.read && (
                <button
                  disabled={a.busy}
                  onClick={() =>
                    a.run(async () => {
                      await api("notifications/", { id: n.id });
                    })
                  }
                >
                  Mark read
                </button>
              )}
            </div>
          ))
        ) : (
          <Load error={q.error} />
        )}{" "}
        {q.data && !q.data.rows.length && (
          <p className="pad">No notifications yet.</p>
        )}
      </section>
      {a.error && <p role="alert">{a.error}</p>}
    </>
  );
}
function Profile({ user }: { user: Row }) {
  const a = useAction(),
    [msg, M] = useState("");
  function save(e: React.FormEvent<HTMLFormElement>, op: string) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    M("");
    a.run(async () => {
      await api("auth/" + op + "/", {
        ...f,
        notifications_enabled: !!f.notifications_enabled,
      });
      M("Changes saved.");
    });
  }
  return (
    <>
      <h1>Profile & settings</h1>
      <section className="panel form-panel">
        <form onSubmit={(e) => save(e, "profile")}>
          <h3>Personal information</h3>
          <p className="account-caption">
            {user.email} ? {user.role === "hod" ? "Department head" : user.role}
          </p>
          <Field label="Name">
            <input name="name" defaultValue={user.name} required />
          </Field>
          <Field label="Phone">
            <input name="phone" defaultValue={user.phone} />
          </Field>
          <label>
            <input
              type="checkbox"
              name="notifications_enabled"
              defaultChecked={user.notifications_enabled}
            />{" "}
            Receive complaint updates
          </label>
          <button disabled={a.busy}>Save profile</button>
        </form>
        <hr />
        <form onSubmit={(e) => save(e, "password")}>
          <h3>Change password</h3>
          <Field label="Current password">
            <input name="current" type="password" required />
          </Field>
          <Field label="New password">
            <input name="password" type="password" required minLength={10} />
          </Field>
          <button disabled={a.busy}>Update password</button>
        </form>
        {a.error ? (
          <p role="alert">{a.error}</p>
        ) : (
          msg && (
            <p className="success" role="status">
              {msg}
            </p>
          )
        )}
      </section>
      <Appearance />
    </>
  );
}
function Audit() {
  const q = useData("audit/");
  return (
    <>
      <h1>Audit log</h1>
      <section className="panel pad">
        {q.data ? (
          Array.from(q.data as unknown as Row[]).map((r, i) => (
            <div key={i} className="preview-row">
              {r.action} · {r.entity} #{r.entity_id}
              <small>
                {r.by__email} · {date(r.created)}
              </small>
            </div>
          ))
        ) : (
          <Load error={q.error} />
        )}
      </section>
    </>
  );
}
function Shell({ user }: { user: Row }) {
  const [open, O] = useState(false),
    [profile, P] = useState(false),
    [notices, setNotices] = useState(false);
  const nav = useNavigate(),
    loc = useLocation(),
    a = useAction(),
    n = useData("notifications/");
  const links: [string, string, typeof Menu][] = [
    ["", "Overview", LayoutDashboard],
    ["complaints", "Complaints", ClipboardList],
    ...(user.role === "student"
      ? [["new", "New report", Plus] as [string, string, typeof Menu]]
      : []),
    ...(["admin", "hod"].includes(user.role)
      ? [
          ["analytics", "Reports & analytics", ChartColumn] as [
            string,
            string,
            typeof Menu,
          ],
        ]
      : []),
    ["notifications", "Notifications", Bell],
    ["settings", "Profile & settings", Settings],
  ];
  React.useEffect(() => {
    O(false);
    P(false);
    setNotices(false);
  }, [loc.pathname]);
  React.useEffect(() => {
    function dismiss(e: MouseEvent) {
      if (!(e.target as HTMLElement).closest(".header-popover")) {
        P(false);
        setNotices(false);
      }
    }
    function escape(e: KeyboardEvent) {
      if (e.key === "Escape") {
        P(false);
        setNotices(false);
        O(false);
      }
    }
    document.addEventListener("click", dismiss);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("click", dismiss);
      document.removeEventListener("keydown", escape);
    };
  }, []);
  return (
    <div className={"shell " + (open ? "expanded" : "")}>
      <aside className="sidebar">
        <Brand />
        <div className="eyebrow">WORKSPACE</div>
        {links.map(([path, title, I]) => (
          <NavLink end key={path} to={"/app" + (path ? "/" + path : "")}>
            <I size={18} />
            {title}
          </NavLink>
        ))}
        {user.role === "admin" && (
          <>
            <div className="eyebrow">ADMINISTRATION</div>
            <NavLink to="/app/users">
              <Users size={18} />
              User management
            </NavLink>
            <NavLink to="/app/infrastructure">
              <Building2 size={18} />
              Infrastructure
            </NavLink>
            <NavLink to="/app/audit">
              <History size={18} />
              Audit log
            </NavLink>
          </>
        )}
        <div className="side-foot">
          <strong>
            {user.role === "hod"
              ? "Department head"
              : user.role === "admin"
                ? "Administrator"
                : user.role === "staff"
                  ? "Maintenance staff"
                  : "Student"}
          </strong>
          <small>Report. Resolve. Improve.</small>
        </div>
      </aside>
      {open && (
        <button
          className="sidebar-backdrop"
          aria-label="Close sidebar"
          onClick={() => O(false)}
        />
      )}
      <div className="workspace">
        <header className="topbar">
          <button
            aria-label="Toggle sidebar"
            aria-expanded={open}
            onClick={() => O(!open)}
          >
            <Menu size={20} />
          </button>
          <nav className="breadcrumbs" aria-label="Breadcrumb">
            <Link to="/app">Workspace</Link> <ChevronRight size={13} />{" "}
            {{
              app: "Overview",
              complaints: "Complaints",
              new: "New report",
              notifications: "Notifications",
              settings: "Settings",
              analytics: "Analytics",
              users: "Users",
              infrastructure: "Infrastructure",
              audit: "Audit log",
              report: "Complaint detail",
            }[loc.pathname.split("/")[2] || "app"] || "Overview"}
          </nav>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              nav(
                "/app/complaints?search=" +
                  encodeURIComponent(
                    String(new FormData(e.currentTarget).get("q")),
                  ),
              );
            }}
          >
            <Search size={15} />
            <input
              name="q"
              aria-label="Global search"
              placeholder="Search reports…"
            />
          </form>
          <div className="header-popover">
            <button
              aria-label="Open notifications"
              aria-expanded={notices}
              aria-controls="notification-dropdown"
              onClick={() => {
                setNotices(!notices);
                P(false);
              }}
            >
              <Bell size={19} />
              {!!n.data?.unread && <b className="unread">{n.data.unread}</b>}
            </button>
            {notices && (
              <section
                id="notification-dropdown"
                className="notification-dropdown"
                aria-label="Recent notifications"
              >
                <div className="panel-head">
                  <strong>Notifications</strong>
                  <small>{n.data?.unread || 0} unread</small>
                </div>
                {!n.data ? (
                  <Load error={n.error} />
                ) : !n.data.rows.length ? (
                  <p className="pad">You're all caught up.</p>
                ) : (
                  n.data.rows.slice(0, 4).map((v: Row) => (
                    <div
                      className={
                        "dropdown-notice " + (!v.read ? "is-unread" : "")
                      }
                      key={v.id}
                    >
                      {v.can_open ? (
                        <Link
                          to={"/app/report/" + v.complaint_id}
                          onClick={() =>
                            a.run(async () => {
                              await api("notifications/", { id: v.id });
                            })
                          }
                        >
                          {v.message}
                        </Link>
                      ) : (
                        <span>{v.message}</span>
                      )}
                      <small>{date(v.created)}</small>
                    </div>
                  ))
                )}
                <Link className="dropdown-footer" to="/app/notifications">
                  View all notifications
                </Link>
              </section>
            )}
          </div>
          <div className="header-popover">
            <button
              className="avatar"
              aria-label="User menu"
              aria-expanded={profile}
              aria-controls="profile-dropdown"
              onClick={() => {
                P(!profile);
                setNotices(false);
              }}
            >
              {user.avatar ? (
                <img
                  width="30"
                  height="30"
                  src="/api/profile/image/"
                  alt="Profile"
                />
              ) : (
                user.name.slice(0, 1)
              )}
            </button>
            {profile && (
              <div id="profile-dropdown" className="profile-menu">
                <strong>{user.name}</strong>
                <small>{user.email}</small>
                <span className="role-label">
                  {user.role === "hod"
                    ? "Department head"
                    : user.role === "admin"
                      ? "Administrator"
                      : user.role === "staff"
                        ? "Maintenance staff"
                        : "Student"}
                </span>
                <Link to="/app/settings">Profile & settings</Link>
                <button
                  onClick={() =>
                    a.run(async () => {
                      await api("auth/logout/", {});
                      nav("/login");
                    })
                  }
                >
                  <LogOut size={15} /> Sign out
                </button>
              </div>
            )}
          </div>
        </header>
        <div className="content">
          <Routes>
            <Route index element={<Dashboard user={user} />} />
            <Route path="complaints" element={<Reports user={user} />} />
            <Route path="report/:id" element={<Ticket user={user} />} />
            <Route path="notifications" element={<Notices />} />
            <Route path="settings" element={<Profile user={user} />} />
            {user.role === "student" && (
              <Route path="new" element={<NewReport />} />
            )}{" "}
            {["admin", "hod"].includes(user.role) && (
              <Route
                path="analytics"
                element={<Dashboard user={user} analytics />}
              />
            )}{" "}
            {user.role === "admin" && (
              <>
                <Route path="audit" element={<Audit />} />
                <Route path="users" element={<Directory key="users" users />} />
                <Route
                  path="infrastructure"
                  element={<Directory key="infra" />}
                />
              </>
            )}
            <Route path="*" element={<Navigate to="/app" replace />} />
          </Routes>
        </div>
      </div>
    </div>
  );
}
function App() {
  const h = useData("health/");
  if (!h.data) return <Load error={h.error} />;
  const u = h.data.user;
  return (
    <Routes>
      <Route path="/" element={<Landing logged={!!u} />} />
      {["login", "register"].map((p) => (
        <Route
          key={p}
          path={"/" + p}
          element={
            u ? (
              <Navigate to="/app" replace />
            ) : (
              <Auth key={p} demo={h.data!.demo} register={p === "register"} />
            )
          }
        />
      ))}
      <Route
        path="/app/*"
        element={u ? <Shell user={u} /> : <Navigate to="/login" replace />}
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

document.documentElement.dataset.theme = "light";
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <QueryClientProvider client={client}>
      <App />
    </QueryClientProvider>
  </BrowserRouter>,
);
