import React, { useEffect, useRef, useState } from "react";
import { CloudUpload, Star, Trash2, X } from "lucide-react";
import { api, resolveMediaUrl, uploadWithProgress } from "./api";

const ALLOWED_IMG_TYPES = ["image/jpeg", "image/png", "image/webp"];
const IMG_EXT_RE = /\.(jpe?g|png|webp)$/i;
const MAX_IMG_BYTES = 5 * 1024 * 1024;
export const MAX_PRODUCT_IMAGES = 10;

export function validateImageFile(file) {
  const type = (file.type || "").toLowerCase();
  const typeOk = ALLOWED_IMG_TYPES.includes(type) || (!type && IMG_EXT_RE.test(file.name || ""));
  if (!typeOk) return `${file.name}: only JPEG, PNG, or WebP images are allowed.`;
  if (file.size === 0) return `${file.name}: file is empty.`;
  if (file.size > MAX_IMG_BYTES) return `${file.name}: exceeds the 5 MB limit.`;
  return null;
}

function validateFiles(fileList) {
  const valid = [];
  const errors = [];
  [...fileList].forEach((file) => {
    const issue = validateImageFile(file);
    if (issue) errors.push(issue);
    else valid.push({ file, preview: URL.createObjectURL(file) });
  });
  return { valid, errors };
}

export function fetchAdminProduct(productId) {
  return api(`/products/admin/${productId}`).catch((err) => {
    if (err?.status === 404) return api(`/products/${productId}`);
    throw err;
  });
}

export function uploadProductImage(productId, file, onProgress, altText) {
  const form = new FormData();
  form.append("files", file);
  if (altText && altText.trim()) form.append("alt_text", altText.trim());
  return uploadWithProgress(`/products/${productId}/images`, form, onProgress);
}

export function PendingImagesPicker({ items, onChange, max = MAX_PRODUCT_IMAGES, existingCount = 0, label = "PRODUCT IMAGES" }) {
  const [errors, setErrors] = useState([]);
  const used = existingCount + items.length;
  const remaining = Math.max(0, max - used);

  function onSelect(e) {
    const chosen = e.target.files || [];
    if (!chosen.length) return;
    const { valid, errors: invalid } = validateFiles(chosen);
    const nextErrors = [...invalid];
    const allowed = valid.slice(0, remaining);
    valid.slice(allowed.length).forEach((v) => URL.revokeObjectURL(v.preview));
    if (valid.length > allowed.length) {
      nextErrors.push(`A product can have at most ${max} images. ${valid.length - allowed.length} file(s) were not added.`);
    }
    setErrors(nextErrors);
    if (allowed.length) onChange([...items, ...allowed]);
    e.target.value = "";
  }

  function removeAt(idx) {
    const copy = [...items];
    const [removed] = copy.splice(idx, 1);
    if (removed) URL.revokeObjectURL(removed.preview);
    onChange(copy);
  }

  return (
    <div className="img-panel">
      <div className="eyebrow" style={{ marginBottom: 8 }}>{label}</div>
      {errors.length > 0 && <div className="error" style={{ marginBottom: 10 }}>{errors.join(" ")}</div>}
      <label className="dropzone">
        <CloudUpload size={22} style={{ marginBottom: 6 }} />
        <div>Click to select JPEG, PNG or WebP images (max 5 MB each · {used}/{max} used)</div>
        <input type="file" accept="image/jpeg,image/png,image/webp" multiple hidden onChange={onSelect} disabled={remaining <= 0} />
      </label>
      {items.length > 0 && (
        <div className="preview-row">
          {items.map((q, idx) => (
            <div className="preview-item" key={q.preview}>
              <img src={q.preview} alt={q.file.name} title={q.file.name} />
              <button type="button" onClick={() => removeAt(idx)} title="Remove">×</button>
              <div className="preview-name" title={q.file.name}>{q.file.name}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function ProductImagesPanel({ productId, productName, onNotify, onChanged }) {
  const [detail, setDetail] = useState(null);
  const [loading, setLoading] = useState(true);
  const [queued, setQueued] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [altForNew, setAltForNew] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [altDraft, setAltDraft] = useState("");
  const [savingAlt, setSavingAlt] = useState(false);
  const queuedRef = useRef(queued);
  queuedRef.current = queued;

  async function loadProduct() {
    try {
      const d = await fetchAdminProduct(productId);
      setDetail(d);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    setDetail(null);
    setQueued([]);
    setError("");
    setNotice("");
    setEditingId(null);
    setLoading(true);
    loadProduct();
    return () => {
      queuedRef.current.forEach((q) => URL.revokeObjectURL(q.preview));
    };
  }, [productId]);

  const images = detail?.images || [];
  const remaining = Math.max(0, MAX_PRODUCT_IMAGES - images.length - queued.length);
  const retryable = queued.filter((q) => q.status === "pending" || q.status === "failed");

  function ping(message) {
    setNotice(message);
    if (onNotify) onNotify(message);
  }

  function onSelectFiles(e) {
    const chosen = e.target.files || [];
    if (!chosen.length) return;
    setError("");
    setNotice("");
    const { valid, errors: invalid } = validateFiles(chosen);
    const nextErrors = [...invalid];
    const allowed = valid.slice(0, remaining);
    valid.slice(allowed.length).forEach((v) => URL.revokeObjectURL(v.preview));
    if (valid.length > allowed.length) {
      nextErrors.push(`A product can have at most ${MAX_PRODUCT_IMAGES} images. ${valid.length - allowed.length} file(s) were not added.`);
    }
    if (nextErrors.length) setError(nextErrors.join(" "));
    if (allowed.length) {
      setQueued((prev) => [...prev, ...allowed.map((a) => ({ ...a, status: "pending", progress: 0, error: "" }))]);
    }
    e.target.value = "";
  }

  function removeQueued(preview) {
    if (uploading) return;
    setQueued((prev) => {
      const item = prev.find((q) => q.preview === preview);
      if (item) URL.revokeObjectURL(item.preview);
      return prev.filter((q) => q.preview !== preview);
    });
  }

  async function uploadQueued() {
    if (uploading || !retryable.length) return;
    setUploading(true);
    setError("");
    setNotice("");
    let uploaded = 0;
    const failures = [];
    const targets = queuedRef.current.filter((q) => q.status === "pending" || q.status === "failed");
    for (const item of targets) {
      setQueued((prev) => prev.map((q) => (q.preview === item.preview ? { ...q, status: "uploading", progress: 0, error: "" } : q)));
      try {
        const updated = await uploadProductImage(productId, item.file, (pct) => {
          setQueued((prev) => prev.map((q) => (q.preview === item.preview ? { ...q, progress: pct } : q)));
        }, altForNew);
        uploaded += 1;
        URL.revokeObjectURL(item.preview);
        setQueued((prev) => prev.filter((q) => q.preview !== item.preview));
        if (updated?.images) setDetail(updated);
      } catch (e) {
        failures.push(`${item.file.name}: ${e.message}`);
        setQueued((prev) => prev.map((q) => (q.preview === item.preview ? { ...q, status: "failed", error: e.message } : q)));
      }
    }
    setUploading(false);
    if (uploaded) {
      await loadProduct();
      if (onChanged) onChanged();
      if (failures.length) setError(`Some uploads failed — ${failures.join("; ")}`);
      else {
        if (altForNew) setAltForNew("");
        ping(`${uploaded} image${uploaded > 1 ? "s" : ""} uploaded successfully`);
      }
    } else if (failures.length) {
      setError(`Upload failed — ${failures.join("; ")}`);
    }
  }

  async function setPrimary(imageId) {
    setBusyId(imageId);
    setError("");
    setNotice("");
    try {
      const updated = await api(`/products/${productId}/images/${imageId}/primary`, { method: "POST" });
      if (updated?.images) setDetail(updated);
      else await loadProduct();
      if (onChanged) onChanged();
      ping("Primary product image updated");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyId(null);
    }
  }

  async function deleteImg(imageId) {
    if (!window.confirm("Delete this product image? It will also be removed from Cloudinary.")) return;
    setBusyId(imageId);
    setError("");
    setNotice("");
    try {
      const updated = await api(`/products/${productId}/images/${imageId}`, { method: "DELETE" });
      if (updated?.images) setDetail(updated);
      else await loadProduct();
      if (editingId === imageId) setEditingId(null);
      if (onChanged) onChanged();
      ping("Product image deleted");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusyId(null);
    }
  }

  function startEditAlt(img) {
    setError("");
    setEditingId(img.id);
    setAltDraft(img.alt_text || "");
  }

  async function saveAlt(imageId) {
    setSavingAlt(true);
    setError("");
    try {
      const updated = await api(`/products/${productId}/images/${imageId}`, {
        method: "PATCH",
        body: { alt_text: altDraft.trim() || null },
      });
      if (updated?.images) setDetail(updated);
      else await loadProduct();
      setEditingId(null);
      if (onChanged) onChanged();
      ping("Image alt text updated");
    } catch (e) {
      setError(e.message);
    } finally {
      setSavingAlt(false);
    }
  }

  return (
    <div>
      {error && <div className="error" style={{ marginBottom: 12 }}>{error}</div>}
      {notice && <div className="notice">{notice}</div>}

      {loading && !detail && <div className="loading"><span className="spinner" />Loading product images…</div>}

      {!loading && (
        <>
          <div className="eyebrow" style={{ marginBottom: 8 }}>UPLOAD NEW IMAGES · {images.length}/{MAX_PRODUCT_IMAGES} USED</div>
          <label className="dropzone">
            <CloudUpload size={22} style={{ marginBottom: 6 }} />
            <div>
              {remaining > 0
                ? `Click to select JPEG, PNG or WebP images (max 5 MB each · up to ${MAX_PRODUCT_IMAGES} per product)`
                : `Image limit reached (${MAX_PRODUCT_IMAGES}). Delete an image to upload another.`}
            </div>
            <input type="file" accept="image/jpeg,image/png,image/webp" multiple hidden onChange={onSelectFiles}
              disabled={remaining <= 0 || uploading} />
          </label>

          <label className="editor-field" style={{ marginTop: 10 }}>
            Alt text for new uploads (optional)
            <input value={altForNew} maxLength={200} disabled={uploading}
              onChange={(e) => setAltForNew(e.target.value)}
              placeholder="Describe the images for accessibility and SEO" />
          </label>

          {queued.length > 0 && (
            <div>
              <div className="queue-row">
                {queued.map((q) => (
                  <div className={`queue-item ${q.status === "failed" ? "failed" : ""}`} key={q.preview}>
                    <img src={q.preview} alt={q.file.name} title={q.file.name} />
                    <div className="q-name" title={q.file.name}>{q.file.name}</div>
                    {q.status === "uploading" ? (
                      <>
                        <div className="progress-track"><i style={{ width: `${q.progress}%` }} /></div>
                        <div className="q-status"><span>Uploading</span><span>{q.progress}%</span></div>
                      </>
                    ) : q.status === "failed" ? (
                      <>
                        <div className="q-status"><span title={q.error}>Failed</span></div>
                        <button type="button" className="q-remove" disabled={uploading} onClick={() => removeQueued(q.preview)}>Remove</button>
                      </>
                    ) : (
                      <div className="q-status"><span>Ready</span>
                        <button type="button" className="q-remove" disabled={uploading} onClick={() => removeQueued(q.preview)}>Remove</button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
              <div style={{ marginTop: 12, display: "flex", alignItems: "center", gap: 10 }}>
                <button type="button" className="primary" disabled={uploading || !retryable.length} onClick={uploadQueued}>
                  {uploading ? "Uploading…" : `${queued.some((q) => q.status === "failed") ? "Retry" : "Upload"} ${retryable.length} image${retryable.length === 1 ? "" : "s"}`}
                </button>
                {uploading && <span className="muted">Keep this window open until uploads finish.</span>}
              </div>
            </div>
          )}

          <div className="img-grid">
            {images.map((img) => (
              <div className={`img-card ${img.is_primary ? "primary" : ""}`} key={img.id}>
                <img src={resolveMediaUrl(img.url)} alt={img.alt_text || productName} />
                <div className="img-card-foot">
                  {img.is_primary ? (
                    <span className="primary-pill">Primary</span>
                  ) : (
                    <button type="button" className="text-btn" disabled={busyId === img.id || uploading} onClick={() => setPrimary(img.id)}>
                      <Star size={12} style={{ verticalAlign: "-2px", marginRight: 3 }} />Set primary
                    </button>
                  )}
                  <button type="button" className="text-btn" disabled={busyId === img.id || uploading} onClick={() => startEditAlt(img)}>
                    Edit alt
                  </button>
                  <button type="button" className="text-btn danger-text" disabled={busyId === img.id || uploading} onClick={() => deleteImg(img.id)}>
                    <Trash2 size={12} style={{ verticalAlign: "-2px" }} /> Delete
                  </button>
                </div>
                {editingId === img.id ? (
                  <div className="alt-row">
                    <input value={altDraft} maxLength={200} autoFocus placeholder="Image alt text"
                      onChange={(e) => setAltDraft(e.target.value)} />
                    <button type="button" className="text-btn" disabled={savingAlt} onClick={() => saveAlt(img.id)}>
                      {savingAlt ? "Saving…" : "Save"}
                    </button>
                    <button type="button" className="text-btn" disabled={savingAlt} onClick={() => setEditingId(null)}>Cancel</button>
                  </div>
                ) : (
                  <div className="img-alt" title={img.alt_text || ""}>Alt: {img.alt_text || "—"}</div>
                )}
              </div>
            ))}
          </div>

          {detail && !images.length && <div className="empty">No images uploaded for this product yet.</div>}
        </>
      )}
    </div>
  );
}

export function ProductImageManager({ product, onClose, onNotify, onRefresh }) {
  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="editor-modal">
        <div className="modal-head">
          <div>
            <div className="eyebrow">AFRIVA / MEDIA</div>
            <h2>Images · {product.name}</h2>
          </div>
          <button type="button" className="icon-btn" onClick={onClose}><X size={16} /></button>
        </div>

        <ProductImagesPanel productId={product.id} productName={product.name} onNotify={onNotify} onChanged={onRefresh} />

        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
}

export function AssetImageManager({ type, item, onClose, onNotify, onRefresh }) {
  const isBrand = type === "Brands";
  const currentUrl = isBrand ? item.logo_url : item.image_url;
  const uploadPath = isBrand ? `/brands/${item.id}/logo` : `/categories/${item.id}/image`;

  const [queued, setQueued] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    return () => {
      if (queued) URL.revokeObjectURL(queued.preview);
    };
  }, [queued]);

  function onSelectFile(e) {
    setError("");
    const { valid, errors } = validateFiles(e.target.files || []);
    if (errors.length) setError(errors.join(" "));
    if (valid[0]) setQueued(valid[0]);
    e.target.value = "";
  }

  async function upload() {
    if (!queued) return;
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", queued.file);
      await api(uploadPath, { method: "POST", body: form });
      URL.revokeObjectURL(queued.preview);
      setQueued(null);
      onRefresh();
      onNotify(`${type.slice(0, -1)} ${isBrand ? "logo" : "image"} uploaded`);
      onClose();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function removeExisting() {
    if (!window.confirm(`Remove this ${isBrand ? "logo" : "image"}?`)) return;
    setBusy(true);
    setError("");
    try {
      await api(uploadPath, { method: "DELETE" });
      onRefresh();
      onNotify(`${type.slice(0, -1)} ${isBrand ? "logo" : "image"} removed`);
      onClose();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="editor-modal" style={{ width: "min(520px, 100%)" }}>
        <div className="modal-head">
          <div>
            <div className="eyebrow">AFRIVA / MEDIA</div>
            <h2>{isBrand ? "Brand logo" : "Category image"} · {item.name}</h2>
          </div>
          <button type="button" className="icon-btn" onClick={onClose}><X size={16} /></button>
        </div>

        {error && <div className="error" style={{ marginBottom: 12 }}>{error}</div>}

        {currentUrl && (
          <div style={{ marginBottom: 16 }}>
            <div className="eyebrow" style={{ marginBottom: 8 }}>CURRENT {isBrand ? "LOGO" : "IMAGE"}</div>
            <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
              <img src={resolveMediaUrl(currentUrl)} alt={item.name} style={{ width: 96, height: 96, objectFit: "cover", borderRadius: 8, border: "1px solid #39372f" }} />
              <button type="button" className="text-btn danger-text" disabled={busy} onClick={removeExisting}>
                Remove current {isBrand ? "logo" : "image"}
              </button>
            </div>
          </div>
        )}

        <label className="dropzone">
          <CloudUpload size={20} style={{ marginBottom: 6 }} />
          <div>{currentUrl ? "Select replacement image" : "Select image to upload"} (JPEG, PNG, WebP · max 5 MB)</div>
          <input type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={onSelectFile} />
        </label>

        {queued && (
          <div style={{ marginTop: 14, display: "flex", alignItems: "center", gap: 14 }}>
            <img src={queued.preview} alt="Preview" style={{ width: 84, height: 84, objectFit: "cover", borderRadius: 8, border: "1px solid #d5b77d" }} />
            <button type="button" className="primary" disabled={busy} onClick={upload}>
              {busy ? "Uploading…" : currentUrl ? "Replace & Save" : "Upload & Save"}
            </button>
          </div>
        )}

        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
}

export function OrderDetailModal({ orderId, money, date, onClose, onStatusChange }) {
  const [order, setOrder] = useState(null);
  const [error, setError] = useState("");
  const [statusVal, setStatusVal] = useState("");

  useEffect(() => {
    api(`/orders/admin/${orderId}`)
      .then((d) => {
        setOrder(d);
        setStatusVal(d.status || "");
      })
      .catch((e) => setError(e.message));
  }, [orderId]);

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="editor-modal">
        <div className="modal-head">
          <div>
            <div className="eyebrow">AFRIVA / ORDER DETAILS</div>
            <h2>{order ? `Order #${order.order_number}` : `Order #${orderId}`}</h2>
          </div>
          <button type="button" className="icon-btn" onClick={onClose}><X size={16} /></button>
        </div>

        {error && <div className="error">{error}</div>}
        {!order && !error && <div className="loading"><span className="spinner" /> Loading order details…</div>}

        {order && (
          <>
            <div className="detail-grid">
              <div className="detail-box">
                <h4>Summary</h4>
                <p>Status: <span className={`badge ${order.status}`}>{order.status}</span></p>
                <p>Payment: <span className={`badge ${order.payment_status}`}>{order.payment_status}</span></p>
                <p>Placed: {date(order.created_at)}</p>
                <p>Total: <strong>{money(order.total)}</strong> (Subtotal {money(order.subtotal)})</p>
              </div>
              <div className="detail-box">
                <h4>Shipping Address</h4>
                {order.shipping_address ? (
                  <>
                    <p>{order.shipping_address.first_name} {order.shipping_address.last_name}</p>
                    <p>{order.shipping_address.street_address} {order.shipping_address.apartment || ""}</p>
                    <p>{order.shipping_address.city}, {order.shipping_address.postal_code}</p>
                    <p>{order.shipping_address.phone_number}</p>
                  </>
                ) : (
                  <p className="muted">No shipping address attached.</p>
                )}
              </div>
            </div>

            <div className="table-scroll" style={{ marginBottom: 16 }}>
              <table>
                <thead>
                  <tr><th>ITEM</th><th>VARIANT</th><th>QTY</th><th>UNIT PRICE</th><th>TOTAL</th></tr>
                </thead>
                <tbody>
                  {(order.items || []).map((it) => (
                    <tr key={it.id}>
                      <td>{it.product_name}</td>
                      <td>{[it.color, it.size].filter(Boolean).join(" / ") || "—"}</td>
                      <td>{it.quantity}</td>
                      <td>{money(it.unit_price)}</td>
                      <td>{money(it.line_total)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
              <select className="small-select" value={statusVal} onChange={(e) => setStatusVal(e.target.value)}>
                {["pending", "confirmed", "processing", "shipped", "delivered", "cancelled", "returned", "refunded"].map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
              <button
                type="button"
                className="primary"
                onClick={async () => {
                  await onStatusChange(order.id, statusVal);
                  onClose();
                }}
              >
                Update status
              </button>
            </div>
          </>
        )}

        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
}

export function ReturnDetailModal({ returnId, money, date, onClose, onRefresh, onNotify }) {
  const [ret, setRet] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      const d = await api(`/returns/admin/${returnId}`);
      setRet(d);
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    load();
  }, [returnId]);

  async function runAction(action, body = {}) {
    setBusy(true);
    setError("");
    try {
      await api(`/returns/${returnId}/${action}`, { method: "POST", body });
      await load();
      onRefresh();
      onNotify(`Return ${action} completed`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="editor-modal">
        <div className="modal-head">
          <div>
            <div className="eyebrow">AFRIVA / RETURNS</div>
            <h2>{ret ? `Return #${ret.return_number}` : `Return #${returnId}`}</h2>
          </div>
          <button type="button" className="icon-btn" onClick={onClose}><X size={16} /></button>
        </div>

        {error && <div className="error" style={{ marginBottom: 12 }}>{error}</div>}
        {!ret && !error && <div className="loading"><span className="spinner" /> Loading return details…</div>}

        {ret && (
          <>
            <div className="detail-grid">
              <div className="detail-box">
                <h4>Return Info</h4>
                <p>Status: <span className={`badge ${ret.status}`}>{ret.status}</span></p>
                <p>Reason: {ret.reason}</p>
                <p>Requested: {date(ret.created_at)}</p>
                <p>Refund amount: <strong>{money(ret.refund_amount)}</strong></p>
              </div>
              <div className="detail-box">
                <h4>Notes</h4>
                <p>{ret.description || "No customer description."}</p>
                {ret.admin_note && <p style={{ color: "#d5b77d" }}>Admin: {ret.admin_note}</p>}
              </div>
            </div>

            {ret.images?.length > 0 && (
              <div style={{ marginBottom: 16 }}>
                <div className="eyebrow">CUSTOMER RETURN PHOTOS</div>
                <div className="img-grid">
                  {ret.images.map((img) => (
                    <div className="img-card" key={img.id}>
                      <img src={resolveMediaUrl(img.url)} alt="Return evidence" />
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="row-actions" style={{ flexWrap: "wrap" }}>
              {ret.status === "requested" && (
                <>
                  <button type="button" className="primary" disabled={busy} onClick={() => runAction("approve", { note: "Approved in Admin Studio" })}>
                    Approve
                  </button>
                  <button type="button" className="secondary danger-text" disabled={busy} onClick={() => {
                    const note = window.prompt("Rejection reason:", "Does not meet return policy");
                    if (note !== null) runAction("reject", { note });
                  }}>
                    Reject
                  </button>
                </>
              )}
              {ret.status === "approved" && (
                <button type="button" className="primary" disabled={busy} onClick={() => runAction("receive", { restock: true, note: "Received and restocked" })}>
                  Mark Received & Restock
                </button>
              )}
              {ret.status === "received" && (
                <button type="button" className="primary" disabled={busy} onClick={() => {
                  const ref = window.prompt("Refund provider reference:", `REF-${ret.return_number}`);
                  if (ref !== null) runAction("complete-refund", { provider_reference: ref });
                }}>
                  Complete Refund
                </button>
              )}
            </div>
          </>
        )}

        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
}

export function CustomerDetailModal({ userId, date, money, onClose, onRefresh, onNotify }) {
  const [user, setUser] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function load() {
    try {
      const d = await api(`/admin/users/${userId}`);
      setUser(d);
    } catch (e) {
      setError(e.message);
    }
  }

  useEffect(() => {
    load();
  }, [userId]);

  async function toggleRole() {
    const nextRole = user.role === "admin" ? "customer" : "admin";
    if (!window.confirm(`Change role of ${user.email} to ${nextRole}?`)) return;
    setBusy(true);
    try {
      await api(`/admin/users/${user.id}/role`, { method: "PATCH", body: { role: nextRole } });
      await load();
      onRefresh();
      onNotify(`User role updated to ${nextRole}`);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="modal-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="editor-modal">
        <div className="modal-head">
          <div>
            <div className="eyebrow">AFRIVA / CUSTOMER</div>
            <h2>{user ? (user.first_name || user.username || user.email) : "Customer details"}</h2>
          </div>
          <button type="button" className="icon-btn" onClick={onClose}><X size={16} /></button>
        </div>

        {error && <div className="error" style={{ marginBottom: 12 }}>{error}</div>}
        {!user && !error && <div className="loading"><span className="spinner" /> Loading customer…</div>}

        {user && (
          <div className="detail-grid">
            <div className="detail-box">
              <h4>Account</h4>
              {user.profile_picture_url && (
                <img src={resolveMediaUrl(user.profile_picture_url)} alt={user.username} style={{ width: 52, height: 52, borderRadius: "50%", objectFit: "cover", marginBottom: 8 }} />
              )}
              <p>Email: {user.email}</p>
              <p>Username: {user.username}</p>
              <p>Role: <span className={`badge ${user.role}`}>{user.role}</span></p>
              <p>Joined: {date(user.created_at)}</p>
              <button type="button" className="text-btn" disabled={busy} onClick={toggleRole} style={{ marginTop: 8 }}>
                Switch to {user.role === "admin" ? "customer" : "admin"}
              </button>
            </div>
            <div className="detail-box">
              <h4>Activity</h4>
              <p>Orders: <strong>{user.orders_count ?? 0}</strong></p>
              <p>Total spent: <strong>{money(user.total_spent ?? 0)}</strong></p>
              <p>Reviews: {user.reviews_count ?? 0}</p>
              <p>Returns: {user.returns_count ?? 0}</p>
            </div>
          </div>
        )}

        <div className="modal-actions">
          <button type="button" className="secondary" onClick={onClose}>Close</button>
        </div>
      </div>
    </div>
  );
}
