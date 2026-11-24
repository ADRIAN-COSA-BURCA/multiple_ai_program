"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  VaultEntryRead,
  VaultEntrySummary,
  deleteVaultEntry,
  getVaultEntry,
  ingestFromRun,
  listVaultEntries,
  updateVaultEntry,
} from "../lib/api";

interface VaultPanelProps {
  currentRunId?: string | null;
  onRefresh?: () => void;
}

export function VaultPanel({ currentRunId }: VaultPanelProps) {
  const [entries, setEntries] = useState<VaultEntrySummary[]>([]);
  const [selectedEntry, setSelectedEntry] = useState<VaultEntryRead | null>(null);
  const [activeFile, setActiveFile] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [showIngestModal, setShowIngestModal] = useState(false);

  // Ingest form state
  const [ingestName, setIngestName] = useState("");
  const [ingestSlug, setIngestSlug] = useState("");
  const [ingestCategory, setIngestCategory] = useState("frontend_ui");
  const [ingestLang, setIngestLang] = useState("javascript");
  const [ingestDesc, setIngestDesc] = useState("");
  const [ingestContract, setIngestContract] = useState("");
  const [ingesting, setIngesting] = useState(false);
  const [ingestSuccess, setIngestSuccess] = useState<string | null>(null);

  const refreshList = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await listVaultEntries({
        category: categoryFilter || undefined,
      });
      setEntries(data);
      if (data.length > 0 && !selectedEntry) {
        const first = await getVaultEntry(data[0].id);
        setSelectedEntry(first);
        const fNames = Object.keys(first.files || {});
        if (fNames.length > 0) setActiveFile(fNames[0]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Vault assets");
    } finally {
      setLoading(false);
    }
  }, [categoryFilter, selectedEntry]);

  useEffect(() => {
    void refreshList();
  }, [refreshList]);

  async function handleSelectEntry(id: string) {
    setError(null);
    try {
      const full = await getVaultEntry(id);
      setSelectedEntry(full);
      const fNames = Object.keys(full.files || {});
      setActiveFile(fNames.length > 0 ? fNames[0] : null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load vault item details");
    }
  }

  async function handleToggleActive(entry: VaultEntrySummary, e: React.MouseEvent) {
    e.stopPropagation();
    try {
      await updateVaultEntry(entry.id, { is_active: !entry.is_active });
      await refreshList();
      if (selectedEntry?.id === entry.id) {
        setSelectedEntry({ ...selectedEntry, is_active: !entry.is_active });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to toggle status");
    }
  }

  async function handleDelete(entry: VaultEntrySummary, e: React.MouseEvent) {
    e.stopPropagation();
    if (!confirm(`Delete or deactivate "${entry.name}" from Vault?`)) return;
    try {
      await deleteVaultEntry(entry.id);
      if (selectedEntry?.id === entry.id) {
        setSelectedEntry(null);
        setActiveFile(null);
      }
      await refreshList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete item");
    }
  }

  async function handleIngestSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!currentRunId) {
      setError("No run selected to ingest from.");
      return;
    }
    setIngesting(true);
    setError(null);
    setIngestSuccess(null);
    try {
      const created = await ingestFromRun({
        run_id: currentRunId,
        name: ingestName.trim(),
        slug: ingestSlug.trim(),
        category: ingestCategory.trim(),
        language: ingestLang.trim(),
        tags: [ingestCategory, ingestLang],
        description: ingestDesc.trim() || `Reusable asset extracted from run ${currentRunId.slice(0, 8)}`,
        interface_contract: ingestContract.trim() || `Pre-built asset ${ingestName.trim()}`,
      });
      setIngestSuccess(`Successfully ingested "${created.name}" with ${created.file_count} files into the Vault!`);
      setShowIngestModal(false);
      setIngestName("");
      setIngestSlug("");
      setIngestDesc("");
      setIngestContract("");
      await refreshList();
      await handleSelectEntry(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ingestion failed");
    } finally {
      setIngesting(false);
    }
  }

  const filtered = entries.filter((e) => {
    if (!search.trim()) return true;
    const term = search.toLowerCase();
    return (
      e.name.toLowerCase().includes(term) ||
      e.slug.toLowerCase().includes(term) ||
      e.description.toLowerCase().includes(term) ||
      (e.tags && e.tags.some((t) => t.toLowerCase().includes(term)))
    );
  });

  return (
    <div className="stack" style={{ gap: 16 }}>
      {/* Header & Ingest Action */}
      <div className="space-between" style={{ alignItems: "flex-start", flexWrap: "wrap", gap: 12 }}>
        <div>
          <h2 style={{ margin: "0 0 4px 0", fontSize: 20 }}>Universal Code & Asset Vault</h2>
          <div className="muted" style={{ fontSize: 13 }}>
            Battle-tested modules, UI components, and utilities injected directly into workspaces with <strong>0 tokens</strong>.
          </div>
        </div>
        <div className="row" style={{ gap: 8 }}>
          {currentRunId && (
            <button
              type="button"
              className="approve"
              style={{ fontSize: 13, padding: "7px 14px" }}
              onClick={() => {
                setIngestName(`Asset from ${currentRunId.slice(0, 8)}`);
                setIngestSlug(`asset-${currentRunId.slice(0, 8)}`);
                setShowIngestModal(true);
              }}
            >
              📥 Ingest Files from Current Run
            </button>
          )}
          <button
            type="button"
            className="secondary"
            style={{ fontSize: 13, padding: "7px 14px" }}
            onClick={() => void refreshList()}
          >
            ↻ Refresh Catalog
          </button>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}
      {ingestSuccess && <div className="success-banner">{ingestSuccess}</div>}

      {/* Filter and Search Bar */}
      <div className="card" style={{ padding: "10px 14px" }}>
        <div className="row" style={{ gap: 10, flexWrap: "wrap" }}>
          <div style={{ flex: 1, minWidth: 200 }}>
            <input
              placeholder="Search assets by name, slug, or tags (e.g. css, api, repository, darkmode)..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ width: "100%", margin: 0 }}
            />
          </div>
          <div>
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              style={{ margin: 0 }}
            >
              <option value="">All Categories</option>
              <option value="frontend_ui">Frontend & UI</option>
              <option value="backend_util">Backend & Repository</option>
              <option value="auth_security">Auth & Security</option>
              <option value="devops">DevOps & Docker</option>
              <option value="custom">Custom Ingested</option>
            </select>
          </div>
        </div>
      </div>

      {/* Main Split View: Left List, Right Inspector */}
      <div style={{ display: "grid", gridTemplateColumns: "360px 1fr", gap: 16, alignItems: "start" }}>
        {/* Left: Asset List */}
        <div className="stack" style={{ gap: 8 }}>
          {loading && entries.length === 0 && <div className="muted">Loading vault assets...</div>}
          {filtered.length === 0 && !loading && (
            <div className="card" style={{ padding: 24, textAlign: "center" }}>
              <div className="muted">No vault assets match your search.</div>
            </div>
          )}
          {filtered.map((item) => {
            const isSelected = selectedEntry?.id === item.id;
            return (
              <div
                key={item.id}
                className="card"
                onClick={() => void handleSelectEntry(item.id)}
                style={{
                  padding: "12px 14px",
                  cursor: "pointer",
                  borderLeft: isSelected ? "4px solid var(--accent)" : "1px solid var(--surface-border)",
                  backgroundColor: isSelected ? "var(--surface-hover)" : "var(--surface)",
                  transition: "background-color 150ms ease",
                }}
              >
                <div className="space-between" style={{ marginBottom: 4 }}>
                  <strong style={{ fontSize: 14 }}>{item.name}</strong>
                  <span
                    className={`badge ${item.is_active ? "passed" : "not_run"}`}
                    onClick={(e) => void handleToggleActive(item, e)}
                    title="Click to toggle auto-injection for this asset"
                    style={{ cursor: "pointer" }}
                  >
                    {item.is_active ? "ACTIVE" : "DISABLED"}
                  </span>
                </div>
                <div className="muted" style={{ fontSize: 12, marginBottom: 8 }}>
                  <code>{item.slug}</code> · {item.language} · {item.file_count} file(s) ({(item.total_bytes / 1024).toFixed(1)} KB)
                </div>
                <div style={{ fontSize: 12, color: "var(--text-secondary)", marginBottom: 8, display: "-webkit-box", WebkitLineClamp: 2, WebkitBoxOrient: "vertical", overflow: "hidden" }}>
                  {item.description}
                </div>
                <div className="space-between" style={{ alignItems: "center" }}>
                  <div style={{ display: "flex", gap: 4, flexWrap: "wrap" }}>
                    {item.is_builtin && <span className="badge" style={{ background: "rgba(56, 189, 248, 0.15)", color: "#38bdf8" }}>Builtin</span>}
                    {item.tags?.slice(0, 3).map((t) => (
                      <span key={t} className="badge" style={{ background: "var(--bg-tertiary)" }}>
                        {t}
                      </span>
                    ))}
                  </div>
                  {!item.is_builtin && (
                    <button
                      type="button"
                      className="secondary"
                      style={{ fontSize: 11, padding: "2px 8px", color: "var(--danger)" }}
                      onClick={(e) => void handleDelete(item, e)}
                    >
                      Delete
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Right: Asset Detail, Interface Contract & File Viewer */}
        <div>
          {selectedEntry ? (
            <div className="card stack" style={{ padding: 20, gap: 14 }}>
              <div className="space-between" style={{ alignItems: "flex-start" }}>
                <div>
                  <h3 style={{ margin: "0 0 4px 0" }}>{selectedEntry.name}</h3>
                  <div className="muted" style={{ fontSize: 13 }}>
                    Slug: <code>{selectedEntry.slug}</code> · Category: <code>{selectedEntry.category}</code> · Language: <code>{selectedEntry.language}</code>
                  </div>
                </div>
                <button
                  type="button"
                  className={selectedEntry.is_active ? "approve" : "secondary"}
                  style={{ fontSize: 12, padding: "5px 12px" }}
                  onClick={(e) => void handleToggleActive(selectedEntry, e)}
                >
                  {selectedEntry.is_active ? "✓ Auto-Inject Enabled" : "○ Auto-Inject Disabled"}
                </button>
              </div>

              <div>
                <strong>Description:</strong>
                <p style={{ marginTop: 4, fontSize: 13 }}>{selectedEntry.description}</p>
              </div>

              {/* Interface Contract */}
              <div style={{ background: "var(--bg-tertiary)", padding: "10px 14px", borderRadius: 6, border: "1px solid var(--surface-border)" }}>
                <div style={{ fontWeight: 600, fontSize: 12, marginBottom: 4, color: "var(--accent)" }}>
                  💡 Agent Prompt Contract (Zero-Token Interface):
                </div>
                <pre style={{ margin: 0, fontSize: 12, whiteSpace: "pre-wrap", fontFamily: "var(--font-mono)", color: "var(--text-primary)" }}>
                  {selectedEntry.interface_contract}
                </pre>
              </div>

              {/* Source Files Navigation */}
              <div>
                <strong style={{ fontSize: 13 }}>Packaged Files ({selectedEntry.file_count}):</strong>
                <div className="row" style={{ gap: 6, marginTop: 6, flexWrap: "wrap" }}>
                  {Object.keys(selectedEntry.files || {}).map((fPath) => (
                    <button
                      key={fPath}
                      type="button"
                      className={activeFile === fPath ? "artifact-btn selected" : "artifact-btn"}
                      style={{ fontSize: 12, padding: "4px 10px" }}
                      onClick={() => setActiveFile(fPath)}
                    >
                      📄 {fPath}
                    </button>
                  ))}
                </div>
              </div>

              {/* File Content Preview */}
              {activeFile && selectedEntry.files && selectedEntry.files[activeFile] !== undefined && (
                <div style={{ position: "relative" }}>
                  <div
                    style={{
                      background: "#0b1120",
                      color: "#94a3b8",
                      fontSize: 11,
                      padding: "6px 12px",
                      borderTopLeftRadius: 6,
                      borderTopRightRadius: 6,
                      borderBottom: "1px solid #1e293b",
                    }}
                  >
                    {activeFile} ({(selectedEntry.files[activeFile].length / 1024).toFixed(1)} KB)
                  </div>
                  <pre
                    style={{
                      margin: 0,
                      padding: 14,
                      background: "#030712",
                      color: "#f8fafc",
                      fontSize: 12,
                      lineHeight: 1.5,
                      maxHeight: 450,
                      overflow: "auto",
                      fontFamily: "var(--font-mono)",
                      borderBottomLeftRadius: 6,
                      borderBottomRightRadius: 6,
                    }}
                  >
                    <code>{selectedEntry.files[activeFile]}</code>
                  </pre>
                </div>
              )}
            </div>
          ) : (
            <div className="card" style={{ padding: 48, textAlign: "center" }}>
              <div className="muted">Select an asset from the catalog to view details and inspect its code.</div>
            </div>
          )}
        </div>
      </div>

      {/* Ingest from Run Modal */}
      {showIngestModal && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            backgroundColor: "rgba(0,0,0,0.6)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 1000,
          }}
        >
          <div className="card stack" style={{ width: 540, maxWidth: "90%", padding: 24, gap: 14 }}>
            <div className="space-between">
              <h3 style={{ margin: 0 }}>Ingest Files into Vault</h3>
              <button
                type="button"
                className="secondary"
                style={{ padding: "2px 8px" }}
                onClick={() => setShowIngestModal(false)}
              >
                ✕
              </button>
            </div>
            <div className="muted" style={{ fontSize: 13 }}>
              Extracts reusable code, styles, and templates from run <code>{currentRunId?.slice(0, 8)}</code> into your permanent Vault catalog.
            </div>

            <form className="stack" onSubmit={handleIngestSubmit} style={{ gap: 10 }}>
              <div>
                <label style={{ fontSize: 12, fontWeight: 600 }}>Asset Name</label>
                <input
                  required
                  value={ingestName}
                  onChange={(e) => setIngestName(e.target.value)}
                  placeholder="e.g. Modern E-Commerce Cart Component"
                />
              </div>

              <div className="row" style={{ gap: 10 }}>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: 12, fontWeight: 600 }}>Slug (URL safe)</label>
                  <input
                    required
                    value={ingestSlug}
                    onChange={(e) => setIngestSlug(e.target.value)}
                    placeholder="e.g. ecommerce-cart"
                  />
                </div>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: 12, fontWeight: 600 }}>Category</label>
                  <select
                    value={ingestCategory}
                    onChange={(e) => setIngestCategory(e.target.value)}
                  >
                    <option value="frontend_ui">Frontend UI</option>
                    <option value="backend_util">Backend Utility</option>
                    <option value="auth_security">Auth & Security</option>
                    <option value="database">Database</option>
                    <option value="devops">DevOps</option>
                    <option value="custom">Custom</option>
                  </select>
                </div>
              </div>

              <div>
                <label style={{ fontSize: 12, fontWeight: 600 }}>Short Description</label>
                <textarea
                  rows={2}
                  required
                  value={ingestDesc}
                  onChange={(e) => setIngestDesc(e.target.value)}
                  placeholder="What does this module do and when should it be used?"
                />
              </div>

              <div>
                <label style={{ fontSize: 12, fontWeight: 600 }}>Agent Prompt Usage Contract</label>
                <textarea
                  rows={3}
                  required
                  value={ingestContract}
                  onChange={(e) => setIngestContract(e.target.value)}
                  placeholder="How should future agents use these files? (e.g. import { cart } from './cart.js')"
                />
              </div>

              <div className="row" style={{ justifyContent: "flex-end", gap: 8, marginTop: 8 }}>
                <button
                  type="button"
                  className="secondary"
                  onClick={() => setShowIngestModal(false)}
                  disabled={ingesting}
                >
                  Cancel
                </button>
                <button type="submit" className="approve" disabled={ingesting}>
                  {ingesting ? "Ingesting..." : "Save to Vault"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
