import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowRight,
  ClipboardPenLine,
  Route,
  ShieldCheck,
  Layers3,
  GraduationCap,
  Wrench,
  Building2,
  Users,
  Menu,
  X,
  Clock3,
  Search,
  BarChart3,
} from "lucide-react";
import { api, Brand, Field, useAction, useData, Load } from "./shared";

const features = [
  {
    icon: ClipboardPenLine,
    num: "01",
    title: "Report an issue",
    text: "Share the location, describe the problem, and attach a photograph from anywhere on campus.",
  },
  {
    icon: Route,
    num: "02",
    title: "Track the repair",
    text: "See who is assigned, follow progress, and keep the conversation in one place.",
  },
  {
    icon: ShieldCheck,
    num: "03",
    title: "Verify the fix",
    text: "Inspect the completed work, rate your experience, or reopen a report that needs attention.",
  },
];

const lifecycle = [
  ["Submitted", "The student files a structured complaint."],
  ["Review", "An administrator validates and prioritises the report."],
  ["Assigned", "Maintenance staff with capacity take ownership."],
  ["Closed", "The student verifies the repair or reopens it."],
];

export function Landing({ logged }: { logged: boolean }) {
  const [menu, setMenu] = useState(false);
  const stats = useData("campus/");
  return (
    <div className="public">
      <header className="public-nav">
        <Brand />
        <nav aria-label="Primary">
          <a href="#problem">Problem</a>
          <a href="#workflow">How it works</a>
          <a href="#lifecycle">Lifecycle</a>
          <a href="#benefits">Benefits</a>
          <Link to={logged ? "/app" : "/register"}>Register</Link>
          <Link className="button dark" to={logged ? "/app" : "/login"}>
            {logged ? "Workspace" : "Sign in"}
          </Link>
        </nav>
        <button
          className="mobile-toggle"
          aria-label="Toggle navigation"
          onClick={() => setMenu(!menu)}
        >
          {menu ? <X size={18} /> : <Menu size={18} />}
        </button>
      </header>
      {menu && (
        <nav className="panel pad" aria-label="Mobile">
          <a href="#problem">Problem</a>
          {" · "}
          <a href="#workflow">How it works</a>
          {" · "}
          <a href="#lifecycle">Lifecycle</a>
          {" · "}
          <Link to="/login">Sign in</Link>
        </nav>
      )}
      <main>
        <section className="hero">
          <div>
            <div className="eyebrow">
              <span className="rule" /> Campus infrastructure management
            </div>
            <h1>
              A better campus starts with a <em>simple report.</em>
            </h1>
            <p>
              Report infrastructure problems, track repairs in real time, and
              help build a safer, more efficient campus.
            </p>
            <div className="actions">
              <Link
                className="button primary"
                to={logged ? "/app/new" : "/register"}
              >
                Report an issue <ArrowRight size={16} />
              </Link>
              <a className="text-link" href="#workflow">
                How it works
              </a>
            </div>
          </div>
          <figure className="campus">
            <img
              src="/campus.jpg"
              alt="Tree-lined university quadrangle with a brick academic hall"
            />
            <figcaption>Campus grounds</figcaption>
          </figure>
        </section>
        <section id="problem" className="problem">
          <div className="eyebrow">
            <span className="rule" /> Problem and solution
          </div>
          <h2>Scattered reports hide real campus problems.</h2>
          <div className="split">
            <article>
              <h3>The problem</h3>
              <p>
                Damaged equipment, leaks, and network failures are often
                reported through informal channels. There is no shared record of
                ownership, deadlines, or whether the repair was actually
                completed.
              </p>
            </article>
            <article>
              <h3>The CampusFix approach</h3>
              <p>
                One workspace connects students, administrators, maintenance
                staff, and department heads. Every complaint has a ticket,
                status, assignee, deadline, and verification step.
              </p>
            </article>
          </div>
        </section>
        <section id="workflow" className="workflow">
          <div className="eyebrow">
            <span className="rule" /> Core features
          </div>
          <h2>From report to resolution.</h2>
          <div className="feature-grid">
            {features.map(({ icon: I, ...f }) => (
              <article key={f.num}>
                <div className="feature-top">
                  <span className="icon-box">
                    <I size={18} />
                  </span>
                  <small>Step {f.num}</small>
                </div>
                <h3>{f.title}</h3>
                <p>{f.text}</p>
              </article>
            ))}
          </div>
        </section>
        <section id="lifecycle" className="lifecycle">
          <div className="eyebrow">
            <span className="rule" /> Complaint lifecycle
          </div>
          <h2>Every status change is recorded.</h2>
          <div className="steps">
            {lifecycle.map(([title, text]) => (
              <article key={title}>
                <small>{title}</small>
                <p>{String(text)}</p>
              </article>
            ))}
          </div>
        </section>
        <section id="platform" className="platform">
          <div>
            <Layers3 />
            <h2>One campus workspace.</h2>
            <p>
              Students follow their reports, maintenance teams manage repairs,
              and department leaders track service quality from live database
              metrics.
            </p>
            <Link className="button primary" to="/login">
              Explore the demo <ArrowRight size={16} />
            </Link>
          </div>
          <div className="preview">
            <div className="eyebrow">Live campus statistics</div>
            <h3>Operations snapshot</h3>
            {stats.data ? (
              <div className="dash-preview">
                {[
                  ["Open tickets", stats.data.active],
                  ["Overdue", stats.data.overdue],
                  [
                    "SLA met",
                    stats.data.sla == null
                      ? "No repairs yet"
                      : stats.data.sla + "%",
                  ],
                  [
                    "Satisfaction",
                    stats.data.satisfaction == null
                      ? "No ratings yet"
                      : Number(stats.data.satisfaction).toFixed(1),
                  ],
                ].map(([k, v]) => (
                  <div key={k}>
                    <small>{k}</small>
                    <strong>{v}</strong>
                  </div>
                ))}
              </div>
            ) : (
              <Load error={stats.error} />
            )}
          </div>
        </section>
        <section id="benefits" className="benefits">
          <div className="eyebrow">
            <span className="rule" /> Who it helps
          </div>
          <h2>Designed for every campus role.</h2>
          <div className="benefit-grid">
            {[
              [
                GraduationCap,
                "Students",
                "Submit issues, attach evidence, and confirm that a repair is actually complete.",
              ],
              [
                Wrench,
                "Maintenance",
                "Work from a priority queue with deadlines, notes, and before-and-after photographs.",
              ],
              [
                BarChart3,
                "Administrators",
                "Assign work, monitor SLA performance, and export reports without leaving the desk.",
              ],
            ].map(([I, title, text]) => {
              const Icon = I as typeof Search;
              return (
                <article key={String(title)}>
                  <span className="icon-box">
                    <Icon size={18} />
                  </span>
                  <h3>{String(title)}</h3>
                  <p>{String(text)}</p>
                </article>
              );
            })}
          </div>
        </section>
      </main>
      <footer>
        <Brand />
        <div className="footer-links">
          <a href="#workflow">Features</a>
          <Link to="/login">Sign in</Link>
          <span>Report. Resolve. Improve.</span>
        </div>
      </footer>
    </div>
  );
}

export function Auth({ register, demo }: { register: boolean; demo: boolean }) {
  const nav = useNavigate(),
    a = useAction();
  const [email, E] = useState(""),
    [password, P] = useState("");
  async function send(data: Record<string, unknown>) {
    await a.run(async () => {
      await api("auth/" + (register ? "register" : "login") + "/", data);
      nav("/app");
    });
  }
  return (
    <div className="auth">
      <aside>
        <Brand />
        <div>
          <div className="eyebrow">Campus operations</div>
          <h1>
            Report.
            <br />
            Resolve.
            <br />
            <em>Improve.</em>
          </h1>
          <p>
            Sign in with a demonstration account to walk through the full
            complaint lifecycle.
          </p>
        </div>
        <div className="eyebrow">
          <Clock3 size={14} /> Transparent SLAs
        </div>
      </aside>
      <main>
        <Link to="/" className="text-link">
          CampusFix home
        </Link>
        <h2>{register ? "Create a student account" : "Welcome back"}</h2>
        <p>
          {register
            ? "Start tracking infrastructure issues on your campus."
            : "Sign in to your campus workspace."}
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(Object.fromEntries(new FormData(e.currentTarget)));
          }}
        >
          {register && (
            <Field label="Full name">
              <input name="name" required />
            </Field>
          )}
          <Field label="Email address">
            <input
              type="email"
              name="email"
              required
              value={email}
              onChange={(e) => E(e.target.value)}
            />
          </Field>
          <Field label="Password">
            <input
              type="password"
              name="password"
              required
              minLength={register ? 10 : 1}
              value={password}
              onChange={(e) => P(e.target.value)}
              autoComplete={register ? "new-password" : "current-password"}
            />
          </Field>
          <button className="primary" disabled={a.busy}>
            {a.busy ? "Please wait…" : register ? "Create account" : "Sign in"}
          </button>
        </form>
        {a.error && <p role="alert">{a.error}</p>}
        <p>
          <Link to={register ? "/login" : "/register"}>
            {register
              ? "Already registered? Sign in"
              : "New to CampusFix? Register as a student"}
          </Link>
        </p>
        {!register && demo && (
          <>
            <h3>Demo workspaces</h3>
            <div className="demo-grid">
              {[
                ["Student", "student", GraduationCap],
                ["Administrator", "admin", Building2],
                ["Maintenance", "staff", Wrench],
                ["Department head", "hod", Users],
              ].map(([label, user, icon]) => {
                const I = icon as typeof Users;
                return (
                  <button
                    key={String(user)}
                    disabled={a.busy}
                    onClick={() => {
                      const next = user + "@campusfix.demo";
                      E(next);
                      P("CampusFix@123");
                      send({ email: next, password: "CampusFix@123" });
                    }}
                  >
                    <I size={17} />
                    {String(label)}
                  </button>
                );
              })}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
