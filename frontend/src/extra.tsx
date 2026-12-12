import React, { useState } from "react";
import { api, Field, useAction } from "./shared";
export function Appearance() {
  const a = useAction(),
    [msg, M] = useState("");
  return (
    <section className="panel form-panel">
      <h3>Profile photograph</h3>
      <p>Choose a JPEG, PNG, or WebP image under 5 MB.</p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          M("");
          a.run(async () => {
            const image = f.get("image") as File;
            if (
              image.size > 5 * 1024 ** 2 ||
              !["image/jpeg", "image/png", "image/webp"].includes(image.type)
            )
              throw Error("Choose a JPEG, PNG, or WebP image under 5 MB.");
            await api("auth/avatar/", f);
            M("Profile image updated.");
          });
        }}
      >
        <Field label="Profile photo">
          <input
            name="image"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            required
          />
        </Field>
        <button disabled={a.busy}>Update photo</button>
        {a.error ? (
          <p role="alert">{a.error}</p>
        ) : (
          msg && (
            <p className="success" role="status">
              {msg}
            </p>
          )
        )}
      </form>
    </section>
  );
}
