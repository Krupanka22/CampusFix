import React, { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import {
  Row,
  Field,
  Load,
  useData,
  useAction,
  api,
  priorities,
} from "./shared";
const configs: Record<string, string[]> = {
  users: [
    "first_name",
    "email",
    "role",
    "department",
    "specialization",
    "available",
    "is_active",
    "password",
  ],
  departments: ["name", "code"],
  buildings: ["name", "code", "description"],
  locations: ["building", "department", "floor", "number", "name"],
  categories: ["name", "priority", "hours", "description"],
};
const labels: Record<string, string> = {
  first_name: "Full name",
  is_active: "Active account",
  hours: "Resolution target (hours)",
  number: "Room number",
};
export function Directory({ users = false }: { users?: boolean }) {
  const [section, S] = useState("departments"),
    [edit, E] = useState<Row | null>(null);
  const [search, setSearch] = useState(""),
    [page, setPage] = useState(1),
    [sort, setSort] = useState("name"),
    [message, setMessage] = useState("");
  const [remove, setRemove] = useState<Row | null>(null);
  const name = users ? "users" : section,
    q = useData(name + "/"),
    catalog = useData("catalog/"),
    a = useAction();
  const rows = Array.from((q.data || []) as unknown as Row[])
    .filter((v) =>
      Object.values(v).some((value) =>
        String(value).toLowerCase().includes(search.toLowerCase()),
      ),
    )
    .sort((a, b) =>
      String(a[sort] || a.first_name || a.name).localeCompare(
        String(b[sort] || b.first_name || b.name),
      ),
    );
  const pages = Math.max(1, Math.ceil(rows.length / 12));
  const options: Record<string, Row[]> = {
    role: ["student", "staff", "hod", "admin"].map((name) => ({
      name,
      id: name,
    })),
    priority: priorities.map((name) => ({ name, id: name })),
    department: catalog.data?.departments || [],
    building: catalog.data?.buildings || [],
  };
  return (
    <>
      <div className="page-head">
        <div>
          <div className="eyebrow">ADMINISTRATION</div>
          <h1>{users ? "User management" : "Infrastructure"}</h1>
          <p>
            {users
              ? "Manage campus accounts, roles, and staff availability."
              : "Maintain departments, buildings, rooms, and service categories."}
          </p>
        </div>
        <button className="primary" onClick={() => E({})}>
          Add record
        </button>
      </div>
      {!users && (
        <div className="filters">
          {Object.keys(configs)
            .filter((k) => k !== "users")
            .map((k) => (
              <button
                key={k}
                className={section === k ? "primary" : ""}
                onClick={() => {
                  S(k);
                  E(null);
                  setSearch("");
                  setPage(1);
                  setMessage("");
                }}
              >
                {k[0].toUpperCase() + k.slice(1)}
              </button>
            ))}
        </div>
      )}
      {edit && (
        <section className="panel form-panel">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const data: Row = Object.fromEntries(
                new FormData(e.currentTarget),
              );
              for (const k of ["available", "is_active"])
                if (users) data[k] = !!data[k];
              if (users && !data.password) delete data.password;
              if (users && !data.department) data.department = null;
              a.run(async () => {
                await api(
                  name + "/" + (edit.id ? edit.id + "/" : ""),
                  data,
                  edit.id ? "PATCH" : "POST",
                );
                E(null);
                setMessage("Record saved successfully.");
              });
            }}
          >
            <h3>{edit.id ? "Edit" : "Create"} record</h3>
            {configs[name].map((key) => (
              <Field key={key} label={labels[key] || key}>
                {options[key] ? (
                  <select
                    name={key}
                    defaultValue={edit[key] || ""}
                    required={key !== "department" || !users}
                  >
                    <option value="">Select…</option>
                    {options[key].map((o) => (
                      <option value={o.id} key={o.id}>
                        {o.name}
                      </option>
                    ))}
                  </select>
                ) : ["available", "is_active"].includes(key) ? (
                  <input
                    name={key}
                    type="checkbox"
                    defaultChecked={edit[key] ?? true}
                  />
                ) : (
                  <input
                    name={key}
                    type={
                      key === "password"
                        ? "password"
                        : key === "email"
                          ? "email"
                          : ["hours", "floor"].includes(key)
                            ? "number"
                            : "text"
                    }
                    defaultValue={edit[key] ?? ""}
                    minLength={key === "password" ? 10 : undefined}
                    min={key === "hours" ? 1 : undefined}
                    required={
                      !["description", "specialization"].includes(key) &&
                      (key !== "password" || !edit.id)
                    }
                  />
                )}
              </Field>
            ))}
            <div className="actions">
              <button className="primary" disabled={a.busy}>
                Save record
              </button>
              <button type="button" onClick={() => E(null)}>
                Cancel
              </button>
            </div>
          </form>
        </section>
      )}
      {a.error && <p role="alert">{a.error}</p>}
      {message && (
        <p className="success" role="status">
          {message}
        </p>
      )}
      <div className="filters directory-tools">
        <label>
          Search records
          <input
            type="search"
            value={search}
            placeholder="Search by name, email, or code"
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </label>
        <label>
          Sort records
          <select
            value={sort}
            onChange={(e) => {
              setSort(e.target.value);
              setPage(1);
            }}
          >
            <option value="name">Name</option>
            <option value={users ? "email" : "id"}>
              {users ? "Email" : "Record ID"}
            </option>
            {users && <option value="role">Role</option>}
          </select>
        </label>
      </div>
      <section className="panel pad">
        {q.data ? (
          rows
            .slice((Math.min(page, pages) - 1) * 12, Math.min(page, pages) * 12)
            .map((v) => (
              <div className="preview-row" key={v.id}>
                <div>
                  <strong>{v.first_name || v.name}</strong>
                  <small>
                    {v.email || v.code || v.number || v.priority}{" "}
                    {v.role && " · " + v.role}
                  </small>
                </div>
                <div className="actions">
                  <button onClick={() => E(v)}>Edit</button>
                  {!users && (
                    <button onClick={() => setRemove(v)}>Delete</button>
                  )}
                </div>
              </div>
            ))
        ) : (
          <Load error={q.error} />
        )}
        {q.data && !rows.length && (
          <p className="empty-state">
            No matching records. Try a different search or add a record.
          </p>
        )}
        {q.data && (
          <div className="pager">
            <span>{rows.length} records</span>
            <button disabled={page <= 1} onClick={() => setPage(page - 1)}>
              Previous
            </button>
            <span>
              Page {Math.min(page, pages)} of {pages}
            </span>
            <button disabled={page >= pages} onClick={() => setPage(page + 1)}>
              Next
            </button>
          </div>
        )}
      </section>
      <Dialog.Root
        open={!!remove}
        onOpenChange={(open) => {
          if (!open) setRemove(null);
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="overlay" />
          <Dialog.Content className="dialog">
            <Dialog.Title>Delete {remove?.name}?</Dialog.Title>
            <Dialog.Description>
              This permanently removes this directory record. Records referenced
              by reports or rooms cannot be deleted.
            </Dialog.Description>
            <div className="actions">
              <button
                className="danger"
                disabled={a.busy}
                onClick={() =>
                  a.run(async () => {
                    await api(
                      name + "/" + remove?.id + "/",
                      undefined,
                      "DELETE",
                    );
                    setRemove(null);
                    setMessage("Record deleted.");
                  })
                }
              >
                {a.busy ? "Deleting…" : "Delete record"}
              </button>
              <Dialog.Close asChild>
                <button disabled={a.busy}>Cancel</button>
              </Dialog.Close>
            </div>
            {a.error && <p role="alert">{a.error}</p>}
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
