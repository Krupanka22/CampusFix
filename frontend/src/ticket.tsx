import React, { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { Upload, CheckCircle2, MapPin, Paperclip } from "lucide-react";
import {
  Row,
  useData,
  useAction,
  api,
  Load,
  Field,
  Tag,
  date,
  priorities,
} from "./shared";
function Options({ rows }: { rows: Row[] }) {
  return (
    <>
      {rows.map((v) => (
        <option key={v.id} value={v.id}>
          {v.number ? v.number + " · " : ""}
          {v.name}
        </option>
      ))}
    </>
  );
}
function Images({ files, set }: { files: File[]; set: (f: File[]) => void }) {
  const [err, E] = useState("");
  function add(incoming: File[]) {
    if (
      [...files, ...incoming].length > 5 ||
      incoming.some(
        (f) =>
          !["image/jpeg", "image/png", "image/webp"].includes(f.type) ||
          f.size > 5 * 1024 ** 2,
      )
    ) {
      E("Choose up to five JPEG, PNG or WebP images under 5 MB each.");
      return;
    }
    E("");
    set([...files, ...incoming]);
  }
  return (
    <>
      <label
        className="upload"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          add(Array.from(e.dataTransfer.files));
        }}
      >
        <Upload />
        Drop images here or browse
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          multiple
          onChange={(e) => {
            add(Array.from(e.target.files || []));
            e.target.value = "";
          }}
        />
      </label>
      {err && <p role="alert">{err}</p>}
      {files.map((f, i) => (
        <div key={i} className="preview-row">
          <Thumb file={f} />
          {f.name}
          <button
            type="button"
            onClick={() => set(files.filter((_, j) => i !== j))}
          >
            Remove
          </button>
        </div>
      ))}
    </>
  );
}
function Thumb({ file }: { file: File }) {
  const [src, set] = useState("");
  React.useEffect(() => {
    const u = URL.createObjectURL(file);
    set(u);
    return () => URL.revokeObjectURL(u);
  }, [file]);
  return <img width="60" src={src} alt={file.name} />;
}
export function NewReport() {
  const c = useData("catalog/"),
    a = useAction(),
    [f, F] = useState<Row>({}),
    [files, S] = useState<File[]>([]),
    [review, R] = useState<Row | null>(null),
    [done, D] = useState<Row | null>(null);
  const change = (key: string, value: string) =>
    F({
      ...f,
      [key]: value,
      ...(key === "department"
        ? { building: "", floor: "", location: "" }
        : key === "building"
          ? { floor: "", location: "" }
          : key === "floor"
            ? { location: "" }
            : {}),
    });
  if (!c.data) return <Load error={c.error} />;
  const db = c.data,
    rooms = db.locations.filter(
      (l: Row) => String(l.department_id) === f.department,
    ),
    buildingRooms = rooms.filter(
      (l: Row) => String(l.building_id) === f.building,
    );
  if (done)
    return (
      <section className="panel pad">
        <span className="icon-box">
          <CheckCircle2 size={20} />
        </span>
        <h1>{done.follow ? "Following report" : "Report submitted"}</h1>
        <p>
          {done.follow
            ? "You will receive updates on this existing ticket."
            : "Your complaint is now in the campus workflow."}
        </p>
        <p>
          Ticket number <strong>{done.ticket}</strong>
        </p>
        <Link
          className="button primary"
          to={done.follow ? "/app/notifications" : "/app/report/" + done.id}
        >
          {done.follow ? "View notifications" : "Track report"}
        </Link>
      </section>
    );
  return (
    <>
      <div className="eyebrow">SERVICE DESK</div>
      <h1>New complaint</h1>
      <section className="panel form-panel">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            a.run(async () => {
              if (!review) {
                R(await api("complaints/preview/", f));
                return;
              }
              const payload = new FormData();
              Object.entries(f).forEach(([k, v]) => payload.append(k, v));
              files.forEach((x) => payload.append("images", x));
              D(await api("complaints/", payload));
            });
          }}
        >
          {!review ? (
            <>
              <h3>Report details</h3>
              <Field label="Issue title">
                <input
                  required
                  minLength={3}
                  maxLength={150}
                  value={f.title || ""}
                  onChange={(e) => change("title", e.target.value)}
                />
              </Field>
              {[
                ["Category", "category", db.categories],
                ["Department", "department", db.departments],
                [
                  "Building",
                  "building",
                  db.buildings.filter((b: Row) =>
                    rooms.some((l: Row) => l.building_id === b.id),
                  ),
                ],
                [
                  "Floor",
                  "floor",
                  Array.from(
                    new Set(buildingRooms.map((l: Row) => l.floor)),
                  ).map((n) => ({ id: n, name: String(n) })),
                ],
                [
                  "Room",
                  "location",
                  buildingRooms.filter((l: Row) => String(l.floor) === f.floor),
                ],
              ].map(([label, key, rows]) => (
                <Field key={key} label={label}>
                  <select
                    required
                    value={f[key] ?? ""}
                    onChange={(e) => change(key, e.target.value)}
                  >
                    <option value="">Choose {label.toLowerCase()}</option>
                    <Options rows={rows} />
                  </select>
                </Field>
              ))}
              <Field label="Description">
                <textarea
                  required
                  minLength={10}
                  maxLength={8000}
                  value={f.description || ""}
                  onChange={(e) => change("description", e.target.value)}
                />
              </Field>
              <h3>Photographic evidence</h3>
              <Images files={files} set={S} />
            </>
          ) : (
            <>
              <h3>Review your report</h3>
              <strong>{f.title}</strong>
              <p>{f.description}</p>
              <p>
                {
                  db.locations.find((x: Row) => String(x.id) === f.location)
                    ?.name
                }{" "}
                · {files.length} attachments
              </p>
              <div>
                Rule-based priority <Tag value={review.priority} />
              </div>
              {review.matches.map((m: Row) => (
                <div className="notice" key={m.id}>
                  Possible duplicate {m.ticket} · {m.status}
                  <button
                    type="button"
                    onClick={() =>
                      a.run(async () => {
                        await api("complaints/preview/", {
                          ...f,
                          follow: m.id,
                        });
                        D({ ...m, follow: true });
                      })
                    }
                  >
                    Follow instead
                  </button>
                </div>
              ))}
              <button type="button" onClick={() => R(null)}>
                Edit report
              </button>
            </>
          )}
          {a.error && <p role="alert">{a.error}</p>}
          <button className="primary" disabled={a.busy}>
            {review ? "Submit complaint" : "Review report"}
          </button>
        </form>
      </section>
    </>
  );
}
export function Ticket({ user }: { user: Row }) {
  const { id } = useParams(),
    q = useData("complaints/" + id + "/"),
    cat = useData("catalog/"),
    a = useAction();
  const [note, N] = useState(""),
    [staff, S] = useState(""),
    [priority, P] = useState("Medium"),
    [rating, R] = useState("5"),
    [files, I] = useState<File[]>([]);
  React.useEffect(() => {
    if (q.data) P(q.data.priority);
    N("");
    S("");
    I([]);
  }, [q.data?.id]);
  if (!q.data) return <Load error={q.error} />;
  const c = q.data;
  async function act(op: string, target = "") {
    await a.run(async () => {
      if (["Rejected", "Reopened"].includes(target) && !note.trim())
        throw Error("Add remarks explaining this decision before continuing.");
      const d = new FormData();
      Object.entries({
        op,
        target,
        staff,
        remarks: note,
        priority,
        rating,
      }).forEach(([k, v]) => d.append(k, v));
      if (target === "Resolved") files.forEach((f) => d.append("images", f));
      await api("complaints/" + id + "/", d);
      N("");
      I([]);
    });
  }
  const status = c.status;
  let targets: string[] = [];
  if (user.role === "admin")
    targets = ["Submitted", "Reopened"].includes(status)
      ? ["Under review"]
      : status === "Under review"
        ? ["Assigned", "Rejected"]
        : ["Assigned", "In progress"].includes(status)
          ? ["Assigned"]
          : [];
  if (user.role === "staff" && c.staffId === user.id)
    targets =
      status === "Assigned"
        ? ["In progress"]
        : status === "In progress"
          ? ["Resolved"]
          : [];
  if (user.role === "student" && status === "Awaiting verification")
    targets = ["Closed", "Reopened"];
  const hours = Math.ceil(
    (new Date(c.deadline).getTime() - Date.now()) / 3600000,
  );
  return (
    <>
      <Link to="/app/complaints">← Complaints</Link>
      <div className="page-head">
        <div>
          <div className="eyebrow">{c.ticket}</div>
          <h1>{c.title}</h1>
          <div className="actions">
            <Tag value={status} />
            <Tag value={c.priority} />
          </div>
        </div>
      </div>
      <div className="details">
        <main>
          <section className="panel pad">
            <h3>Description</h3>
            <p>{c.description}</p>
            {c.images.length > 0 && (
              <>
                <h3>
                  <Paperclip size={17} /> Evidence
                </h3>
                <div className="evidence">
                  {c.images.map((v: Row) => (
                    <a
                      key={v.id}
                      href={"/api/images/" + v.id + "/"}
                      target="_blank"
                      rel="noreferrer"
                    >
                      <img
                        alt={v.kind + " evidence"}
                        src={"/api/images/" + v.id + "/"}
                      />
                      {v.kind}
                    </a>
                  ))}
                </div>
              </>
            )}
          </section>
          <section className="panel pad">
            <h3>Activity timeline</h3>
            {c.events.map((v: Row, i: number) => (
              <details className="timeline" key={i} open>
                <summary>
                  {v.status} <small>{date(v.created)}</small>
                </summary>
                <p>
                  {v.by__first_name} · {v.remarks || "Status updated"}
                </p>
              </details>
            ))}
          </section>
          <section className="panel pad">
            <h3>Comments & updates</h3>
            {c.comments.map((v: Row, i: number) => (
              <p key={i}>
                <b>{v.by__first_name}</b> · {v.message}
              </p>
            ))}
            <Field label="Remarks">
              <textarea
                value={note}
                onChange={(e) => N(e.target.value)}
                placeholder="Add a comment or explain a status change"
              />
            </Field>
            <button
              disabled={a.busy || !note.trim()}
              onClick={() => act("comment")}
            >
              Post comment
            </button>
          </section>
        </main>
        <aside>
          <section className="panel pad">
            <h3>
              <MapPin size={18} /> Report information
            </h3>
            {Object.entries({
              Location: c.location,
              Department: c.department,
              Category: c.category,
              "Reported by": c.student,
              Submitted: date(c.created),
              "Assigned staff": c.staff || "Unassigned",
              Deadline: date(c.deadline),
              SLA: c.resolved
                ? new Date(c.resolved) <= new Date(c.deadline)
                  ? "Met"
                  : "Missed"
                : status === "Rejected"
                  ? "Rejected"
                  : Math.abs(hours) +
                    "h " +
                    (hours < 0 ? "overdue" : "remaining"),
              "Student rating": c.rating ? c.rating + "/5" : "Pending",
            }).map(([k, v]) => (
              <div className="kv" key={k}>
                <small>{k}</small>
                {v}
              </div>
            ))}
          </section>
          {(targets.length > 0 || ["admin", "hod"].includes(user.role)) && (
            <section className="panel pad stack">
              <h3>Report actions</h3>
              {targets.includes("Assigned") && (
                <Field label="Maintenance staff">
                  <select value={staff} onChange={(e) => S(e.target.value)}>
                    <option value="">Select staff</option>
                    {cat.data?.staff
                      .slice()
                      .sort(
                        (a: Row, b: Row) =>
                          Number(b.specialization === c.category) -
                            Number(a.specialization === c.category) ||
                          a.active - b.active,
                      )
                      .map((s: Row) => (
                        <option key={s.id} value={s.id}>
                          {s.name} · {s.specialization} · {s.active} active
                        </option>
                      ))}
                  </select>
                </Field>
              )}
              {targets.includes("Closed") && (
                <Field label="Repair rating">
                  <select value={rating} onChange={(e) => R(e.target.value)}>
                    {[5, 4, 3, 2, 1].map((n) => (
                      <option key={n}>{n}</option>
                    ))}
                  </select>
                </Field>
              )}
              {targets.includes("Resolved") && <Images files={files} set={I} />}{" "}
              {targets.map((t) => (
                <button
                  className="primary"
                  key={t}
                  disabled={a.busy || (t === "Assigned" && !staff)}
                  onClick={() => act("transition", t)}
                >
                  {
                    {
                      "Under review": "Review complaint",
                      Assigned: "Assign staff",
                      Rejected: "Reject with remarks",
                      "In progress": "Accept & start work",
                      Resolved: "Mark repair resolved",
                      Closed: "Verify & close",
                      Reopened: "Reopen with remarks",
                    }[t]
                  }
                </button>
              ))}
              {user.role === "admin" && (
                <>
                  <Field label="Override priority">
                    <select
                      value={priority}
                      onChange={(e) => P(e.target.value)}
                    >
                      {priorities.map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </select>
                  </Field>
                  <button
                    disabled={!note.trim() || a.busy}
                    onClick={() => act("priority")}
                  >
                    Apply with remarks
                  </button>
                </>
              )}
              {user.role === "hod" &&
                hours < 0 &&
                !c.resolved &&
                status !== "Rejected" && (
                  <button disabled={a.busy} onClick={() => act("escalate")}>
                    Escalate overdue report
                  </button>
                )}
            </section>
          )}
        </aside>
      </div>
      {a.error && (
        <div role="alert" className="toast">
          {a.error}
        </div>
      )}
    </>
  );
}
