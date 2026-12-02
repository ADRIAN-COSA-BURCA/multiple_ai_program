"use client";

import { useRef, useState } from "react";
import { browseSources, uploadSourceFolder, type BrowseSourceEntry } from "@/lib/api";

export interface IngestIntakeFormProps {
  sourcePath: string;
  onSourcePathChange: (path: string) => void;
  uploadStatus: string | null;
  onUploadStatusChange: (status: string | null) => void;
  busy: boolean;
  onBusyChange: (busy: boolean) => void;
  onError: (msg: string | null) => void;
}

export function IngestIntakeForm({
  sourcePath,
  onSourcePathChange,
  uploadStatus,
  onUploadStatusChange,
  busy,
  onBusyChange,
  onError,
}: IngestIntakeFormProps) {
  const [workspaceChoices, setWorkspaceChoices] = useState<BrowseSourceEntry[]>([]);
  const [showWorkspacePicker, setShowWorkspacePicker] = useState(false);
  const folderInputRef = useRef<HTMLInputElement | null>(null);

  async function handleFolderPicked(e: React.ChangeEvent<HTMLInputElement>) {
    const fileList = e.target.files;
    if (!fileList || fileList.length === 0) return;
    onError(null);
    onUploadStatusChange("Reading local folder...");
    onBusyChange(true);
    try {
      const skipDirs = new Set([
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".next",
        "dist",
        "build",
      ]);
      const payloadFiles: { path: string; content: string }[] = [];
      let folderName = "uploaded-app";
      for (const file of Array.from(fileList)) {
        const rel = (file.webkitRelativePath || file.name).replace(/\\/g, "/");
        const parts = rel.split("/").filter(Boolean);
        if (parts.length > 1) {
          folderName = parts[0];
        }
        const stripped = parts.length > 1 ? parts.slice(1) : parts;
        if (stripped.some((p) => skipDirs.has(p))) continue;
        if (file.size > 400_000) continue;
        if (/\.(png|jpe?g|gif|ico|pdf|zip|db|sqlite3|pyc|exe|dll)$/i.test(file.name)) continue;
        const text = await file.text();
        if (text.includes("\u0000")) continue;
        payloadFiles.push({ path: stripped.join("/"), content: text });
        if (payloadFiles.length >= 350) break;
      }
      if (payloadFiles.length === 0) {
        throw new Error("No readable text source files found in that folder.");
      }
      const res = await uploadSourceFolder({ folder_name: folderName, files: payloadFiles });
      onSourcePathChange(res.source_path);
      onUploadStatusChange(`Uploaded ${res.file_count} file(s) from "${folderName}"`);
    } catch (err) {
      onUploadStatusChange(null);
      onError(err instanceof Error ? err.message : "Could not upload folder");
    } finally {
      onBusyChange(false);
      e.target.value = "";
    }
  }

  async function handleBrowseWorkspaces() {
    onError(null);
    try {
      const items = await browseSources();
      setWorkspaceChoices(items);
      setShowWorkspacePicker((v) => !v);
    } catch (err) {
      onError(err instanceof Error ? err.message : "Could not list container workspaces");
    }
  }

  return (
    <div className="stack" style={{ gap: 8 }}>
      <div>
        <label htmlFor="source">Source folder or Git URL</label>
        <input
          id="source"
          value={sourcePath}
          onChange={(e) => onSourcePathChange(e.target.value)}
          placeholder="Pick a folder below, or enter Git URL / container path"
          required
        />
      </div>
      <div className="row">
        <input
          ref={folderInputRef}
          type="file"
          // @ts-expect-error webkitdirectory is supported in Chromium/Firefox/Safari
          webkitdirectory=""
          multiple
          style={{ display: "none" }}
          onChange={(e) => void handleFolderPicked(e)}
        />
        <button
          type="button"
          className="secondary"
          onClick={() => folderInputRef.current?.click()}
          disabled={busy}
        >
          Choose Windows Folder...
        </button>
        <button
          type="button"
          className="secondary"
          onClick={() => void handleBrowseWorkspaces()}
          disabled={busy}
        >
          Browse Workspaces
        </button>
      </div>
      {uploadStatus && <div className="muted">{uploadStatus}</div>}
      {showWorkspacePicker && (
        <div className="verification-box stack" style={{ gap: 6 }}>
          <div className="muted" style={{ fontWeight: 600 }}>
            Container Workspaces:
          </div>
          {workspaceChoices.length === 0 ? (
            <div className="muted">No workspaces found yet.</div>
          ) : (
            workspaceChoices.map((w) => (
              <button
                key={w.path}
                type="button"
                className="artifact-btn"
                onClick={() => {
                  onSourcePathChange(w.path);
                  setShowWorkspacePicker(false);
                }}
              >
                {w.name}
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}
