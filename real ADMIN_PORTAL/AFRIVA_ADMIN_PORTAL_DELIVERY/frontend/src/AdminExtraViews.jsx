import React, { useEffect, useState } from "react";
import { CloudUpload, X } from "lucide-react";
import { api, resolveMediaUrl } from "./api";

const PAGE_TYPES = [
  "return_policy",
  "privacy_policy",
  "terms",
  "delivery_details",
  "support_info",
  "company_info",
  "banner",
  "other",
];

export function ContentManagementView({ onNotify }) {
  const [tab, setTab] = useState("pages");
  const [pages, setPages] = useState([]);
  const [faqs, setFaqs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [pageEditor, setPageEditor] = useState(null);
  const [faqEditor, setFaqEditor] = useState(null);
  const [busy, setBusy] = useState(false);

  async function loadAll() {
    setLoading(true);
    setError("");
    try {
      const [p, f] = await Promise.all([
        api("/content/pages/admin"),
        api("/content/faqs/admin?page=1&page_size=50"),
      ]);
      setPages(Array.isArray(p) ? p : []);
      setFaqs(f?.items || []);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll();
  }, []);

  async function openPageEditor(summary = null) {
    if (!summary) {
      setPageEditor({ isNew: true, slug: "", page_type: "other", title: "", body: "", is_published: false });
      return;
    }
    try {
      const full = await api(`/content/pages/admin/${summary.slug}`);
      setPageEditor({ isNew: false, ...full });
    } catch (e) {
      onNotify(e.message);
    }
  }

  async function savePage(e) {
    e.preventDefault();
    setBusy(true);
    try {
      if (pageEditor.isNew) {
        await api("/content/pages", {
          method: "POST",
          body: {
            slug: pageEditor.slug.trim(),
            page_type: pageEditor.page_type,
            title: pageEditor.title.trim(),
            body: pageEditor.body,
            is_published: !!pageEditor.is_published,
          },
        });
        onNotify("Page created");
      } else {
        await api(`/content/pages/${pageEditor.slug}`, {
          method: "PATCH",
          body: {
            page_type: pageEditor.page_type,
            title: pageEditor.title.trim(),
            body: pageEditor.body,
            is_published: !!pageEditor.is_published,
          },
        });
        onNotify("Page updated");
      }
      setPageEditor(null);
      loadAll();
    } catch (err) {
      onNotify(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function togglePublish(p) {
    try {
      await api(`/content/pages/${p.slug}/${p.is_published ? "unpublish" : "publish"}`, { method: "POST" });
      onNotify(p.is_published ? "Page unpublished" : "Page published");
      loadAll();
    } catch (e) {
      onNotify(e.message);
    }
  }

  async function deletePage(p) {
    if (!window.confirm(`Delete page "${p.title}"?`)) return;
    try {
      await api(`/content/pages/${p.slug}`, { method: "DELETE" });
      onNotify("Page deleted");
      loadAll();
    } catch (e) {
      onNotify(e.message);
    }
  }

  async function saveFaq(e) {
    e.preventDefault();
    setBusy(true);
    try {
      const payload = {
        question: faqEditor.question.trim(),
        answer: faqEditor.answer.trim(),
        category: faqEditor.category?.trim() || null,
        sort_order: Number(faqEditor.sort_order || 0),
        is_published: !!faqEditor.is_published,
      };
      if (faqEditor.id) {
        await api(`/content/faqs/${faqEditor.id}`, { method: "PATCH", body: payload });
        onNotify("FAQ updated");
      } else {
        await api("/content/faqs", { method: "POST", body: payload });
        onNotify("FAQ created");
      }
      setFaqEditor(null);
      loadAll();
    } catch (err) {
      onNotify(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function deleteFaq(f) {
    if (!window.confirm("Delete this FAQ?")) return;
    try {
      await api(`/content/faqs/${f.id}`, { method: "DELETE" });
      onNotify("FAQ deleted");
      loadAll();
    } catch (e) {
      onNotify(e.message);
    }
  }

  return (
    <div className="panel">
      <div className="panel-head">
        <div>
          <h3>Website content management</h3>
          <p>Manage legal pages, store policies, banners, and FAQs shown on the AFRIVA storefront</p>
        </div>
        <button
          type="button"
          className="primary"
          onClick={() =>
            tab === "pages"
              ? openPageEditor(null)
              : setFaqEditor({ question: "", answer: "", category: "general", sort_order: 0, is_published: true })
          }
        >
          + Create {tab === "pages" ? "Page" : "FAQ"}
        </button>
      </div>

      <div className="tab-bar">
        <button type="button" className={`tab-btn ${tab === "pages" ? "active" : ""}`} onClick={() => setTab("pages")}>
          Pages ({pages.length})
        </button>
        <button type="button" className={`tab-btn ${tab === "faqs" ? "active" : ""}`} onClick={() => setTab("faqs")}>
          FAQs ({faqs.length})
        </button>
      </div>

      {error && <div className="error" style={{ marginBottom: 12 }}>{error}</div>}
      {loading && <div className="loading"><span className="spinner" /> Loading content…</div>}

      {tab === "pages" && (
        <div className="table-scroll">
          <table>
            <thead>
              <tr><th>SLUG</th><th>TITLE</th><th>TYPE</th><th>STATUS</th><th>ACTIONS</th></tr>
            </thead>
            <tbody>
              {pages.map((p) => (
                <tr key={p.slug}>
                  <td>{p.slug}</td>
                  <td>{p.title}</td>
                  <td>{p.page_type}</td>
                  <td><span className={`badge ${p.is_published ? "published" : "draft"}`}>{p.is_published ? "published" : "draft"}</span></td>
                  <td>
                    <div className="row-actions">
                      <button type="button" className="text-btn" onClick={() => openPageEditor(p)}>Edit</button>
                      <button type="button" className="text-btn" onClick={() => togglePublish(p)}>{p.is_published ? "Unpublish" : "Publish"}</button>
                      <button type="button" className="text-btn danger-text" onClick={() => deletePage(p)}>Delete</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!pages.length && !loading && <div className="empty">No content pages created yet.</div>}
        </div>
      )}

      {tab === "faqs" && (
        <div className="table-scroll">
          <table>
            <thead>
              <tr><th>QUESTION</th><th>CATEGORY</th><th>ORDER</th><th>STATUS</th><th>ACTIONS</th></tr>
            </thead>
            <tbody>
              {faqs.map((f) => (
                <tr key={f.id}>
                  <td>{f.question}</td>
                  <td>{f.category || "—"}</td>
                  <td>{f.sort_order}</td>
                  <td><span className={`badge ${f.is_published ? "published" : "draft"}`}>{f.is_published ? "published" : "draft"}</span></td>
                  <td>
                    <div className="row-actions">
                      <button type="button" className="text-btn" onClick={() => setFaqEditor({ ...f })}>Edit</button>
                      <button type="button" className="text-btn danger-text" onClick={() => deleteFaq(f)}>Delete</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {!faqs.length && !loading && <div className="empty">No FAQs created yet.</div>}
        </div>
      )}

      {pageEditor && (
        <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && setPageEditor(null)}>
          <form className="editor-modal" onSubmit={savePage}>
            <div className="modal-head">
              <div><div className="eyebrow">AFRIVA / CONTENT</div><h2>{pageEditor.isNew ? "Create" : "Edit"} Page</h2></div>
              <button type="button" className="icon-btn" onClick={() => setPageEditor(null)}><X size={16} /></button>
            </div>
            <div className="editor-grid">
              <label className="editor-field">Slug (e.g. privacy-policy)
                <input required disabled={!pageEditor.isNew} value={pageEditor.slug} onChange={(e) => setPageEditor((s) => ({ ...s, slug: e.target.value }))} />
              </label>
              <label className="editor-field">Type
                <select value={pageEditor.page_type} onChange={(e) => setPageEditor((s) => ({ ...s, page_type: e.target.value }))}>
                  {PAGE_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
              </label>
              <label className="editor-field">Title
                <input required minLength={2} value={pageEditor.title} onChange={(e) => setPageEditor((s) => ({ ...s, title: e.target.value }))} />
              </label>
              <label className="editor-field">Body (Plain text or Markdown)
                <textarea value={pageEditor.body || ""} onChange={(e) => setPageEditor((s) => ({ ...s, body: e.target.value }))} />
              </label>
              <label className="check-field">
                <input type="checkbox" checked={!!pageEditor.is_published} onChange={(e) => setPageEditor((s) => ({ ...s, is_published: e.target.checked }))} />
                Published
              </label>
            </div>
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setPageEditor(null)}>Cancel</button>
              <button className="primary" disabled={busy}>{busy ? "Saving…" : "Save page"}</button>
            </div>
          </form>
        </div>
      )}

      {faqEditor && (
        <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && setFaqEditor(null)}>
          <form className="editor-modal" onSubmit={saveFaq}>
            <div className="modal-head">
              <div><div className="eyebrow">AFRIVA / FAQ</div><h2>{faqEditor.id ? "Edit" : "Create"} FAQ</h2></div>
              <button type="button" className="icon-btn" onClick={() => setFaqEditor(null)}><X size={16} /></button>
            </div>
            <div className="editor-grid">
              <label className="editor-field">Question
                <input required minLength={5} value={faqEditor.question} onChange={(e) => setFaqEditor((s) => ({ ...s, question: e.target.value }))} />
              </label>
              <label className="editor-field">Category
                <input value={faqEditor.category || ""} onChange={(e) => setFaqEditor((s) => ({ ...s, category: e.target.value }))} />
              </label>
              <label className="editor-field">Sort order
                <input type="number" value={faqEditor.sort_order ?? 0} onChange={(e) => setFaqEditor((s) => ({ ...s, sort_order: e.target.value }))} />
              </label>
              <label className="editor-field">Answer
                <textarea required minLength={2} value={faqEditor.answer} onChange={(e) => setFaqEditor((s) => ({ ...s, answer: e.target.value }))} />
              </label>
              <label className="check-field">
                <input type="checkbox" checked={!!faqEditor.is_published} onChange={(e) => setFaqEditor((s) => ({ ...s, is_published: e.target.checked }))} />
                Published
              </label>
            </div>
            <div className="modal-actions">
              <button type="button" className="secondary" onClick={() => setFaqEditor(null)}>Cancel</button>
              <button className="primary" disabled={busy}>{busy ? "Saving…" : "Save FAQ"}</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}

export function AdminSettingsView({ onNotify }) {
  const [me, setMe] = useState(null);
  const [form, setForm] = useState({ first_name: "", last_name: "", phone_number: "", username: "" });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function loadMe() {
    setLoading(true);
    setError("");
    try {
      const d = await api("/users/me");
      setMe(d);
      setForm({
        first_name: d.first_name || "",
        last_name: d.last_name || "",
        phone_number: d.phone_number || "",
        username: d.username || "",
      });
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadMe();
  }, []);

  async function saveProfile(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("/users/me", { method: "PATCH", body: form });
      onNotify("Admin profile updated");
      loadMe();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function uploadAvatar(e) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      const fd = new FormData();
      fd.append("file", file);
      await api("/users/me/profile-picture", { method: "POST", body: fd });
      onNotify("Profile picture updated");
      loadMe();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <div className="loading"><span className="spinner" /> Loading profile & settings…</div>;

  return (
    <div className="panel">
      <div className="panel-head">
        <div>
          <h3>Administrator profile & settings</h3>
          <p>Manage your AFRIVA admin profile and avatar</p>
        </div>
      </div>

      {error && <div className="error" style={{ marginBottom: 14 }}>{error}</div>}

      {me && (
        <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 20 }}>
          {me.profile_picture_url ? (
            <img src={resolveMediaUrl(me.profile_picture_url)} alt={me.username} style={{ width: 64, height: 64, borderRadius: "50%", objectFit: "cover", border: "1px solid #d5b77d" }} />
          ) : (
            <div className="avatar" style={{ width: 64, height: 64, fontSize: 22 }}>{(me.first_name || me.email || "A")[0].toUpperCase()}</div>
          )}
          <div>
            <div style={{ fontWeight: 600 }}>{me.email}</div>
            <div className="muted" style={{ marginBottom: 8 }}>Role: {me.role}</div>
            <label className="secondary upload-label" style={{ display: "inline-flex", alignItems: "center", gap: 6, padding: "7px 12px" }}>
              <CloudUpload size={14} /> Upload avatar
              <input type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={uploadAvatar} />
            </label>
          </div>
        </div>
      )}

      <form className="editor-grid" onSubmit={saveProfile}>
        <label className="editor-field">First name
          <input value={form.first_name} onChange={(e) => setForm((f) => ({ ...f, first_name: e.target.value }))} />
        </label>
        <label className="editor-field">Last name
          <input value={form.last_name} onChange={(e) => setForm((f) => ({ ...f, last_name: e.target.value }))} />
        </label>
        <label className="editor-field">Username
          <input value={form.username} onChange={(e) => setForm((f) => ({ ...f, username: e.target.value }))} />
        </label>
        <label className="editor-field">Phone number
          <input value={form.phone_number} onChange={(e) => setForm((f) => ({ ...f, phone_number: e.target.value }))} />
        </label>
        <div style={{ gridColumn: "1/-1", display: "flex", justifyContent: "flex-end" }}>
          <button className="primary" disabled={busy}>{busy ? "Saving…" : "Save profile"}</button>
        </div>
      </form>
    </div>
  );
}

