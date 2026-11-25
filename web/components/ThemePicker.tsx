"use client";

import { useEffect, useState } from "react";
import {
  listThemePresets,
  type CornerStyle,
  type SurfaceStyle,
  type ThemeConfig,
  type ThemePresetInfo,
} from "../lib/api";

interface ThemePickerProps {
  value: ThemeConfig;
  onChange: (next: ThemeConfig) => void;
}

const SURFACE_OPTIONS: { id: SurfaceStyle; label: string }[] = [
  { id: "glass", label: "Glass" },
  { id: "elevated", label: "Elevated" },
  { id: "flat", label: "Flat" },
  { id: "bordered", label: "Bordered" },
];

const CORNER_OPTIONS: { id: CornerStyle; label: string }[] = [
  { id: "sharp", label: "Sharp" },
  { id: "balanced", label: "Balanced" },
  { id: "rounded", label: "Rounded" },
];

export default function ThemePicker({ value, onChange }: ThemePickerProps) {
  const [presets, setPresets] = useState<ThemePresetInfo[]>([]);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    let active = true;
    listThemePresets()
      .then((items) => {
        if (active) setPresets(items);
      })
      .catch(() => {
        // Fallback silently; Auto preset remains usable even if API is loading
      });
    return () => {
      active = false;
    };
  }, []);

  const activePreset = presets.find((p) => p.id === value.preset);

  return (
    <div
      style={{
        border: "1px solid var(--border, rgba(255,255,255,0.12))",
        borderRadius: "10px",
        padding: "10px 12px",
        background: "rgba(255,255,255,0.02)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "8px",
        }}
      >
        <div>
          <div style={{ fontSize: "12px", fontWeight: 700 }}>
            Visual Theme &amp; Style Preset
          </div>
          <div style={{ fontSize: "11px", color: "var(--muted)" }}>
            {activePreset
              ? `${activePreset.name} (${activePreset.default_mode}) — ${activePreset.tagline}`
              : "Auto-matched to your prompt (0 extra tokens)"}
          </div>
        </div>
        <button
          type="button"
          className="secondary"
          style={{ padding: "4px 10px", fontSize: "11px", whiteSpace: "nowrap" }}
          onClick={() => setExpanded((prev) => !prev)}
        >
          {expanded ? "Hide Styles" : "Choose Theme"}
        </button>
      </div>

      {/* Compact Swatch Strip (always visible for 1-click selection) */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fill, minmax(118px, 1fr))",
          gap: "6px",
          marginTop: "10px",
        }}
      >
        <button
          type="button"
          onClick={() => onChange({ ...value, preset: "auto" })}
          style={{
            display: "flex",
            flexDirection: "column",
            alignItems: "flex-start",
            gap: "4px",
            padding: "7px 9px",
            borderRadius: "8px",
            border:
              value.preset === "auto"
                ? "1.5px solid #8b5cf6"
                : "1px solid var(--border, rgba(255,255,255,0.12))",
            background:
              value.preset === "auto"
                ? "rgba(139, 92, 246, 0.14)"
                : "rgba(255,255,255,0.03)",
            color: "inherit",
            cursor: "pointer",
            textAlign: "left",
          }}
        >
          <span style={{ fontSize: "11px", fontWeight: 700 }}>✨ Auto Match</span>
          <span style={{ fontSize: "10px", color: "var(--muted)" }}>
            Infers from prompt
          </span>
        </button>

        {presets.map((preset) => {
          const isSelected = value.preset === preset.id;
          return (
            <button
              key={preset.id}
              type="button"
              title={`${preset.name}: ${preset.best_for}`}
              onClick={() =>
                onChange({
                  ...value,
                  preset: preset.id,
                  surface_style: value.surface_style ?? preset.default_surface,
                  corner_style: value.corner_style ?? preset.default_corners,
                })
              }
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "flex-start",
                gap: "5px",
                padding: "7px 9px",
                borderRadius: "8px",
                border: isSelected
                  ? `1.5px solid ${preset.swatches[2] || "#8b5cf6"}`
                  : "1px solid var(--border, rgba(255,255,255,0.12))",
                background: isSelected
                  ? "rgba(139, 92, 246, 0.14)"
                  : "rgba(255,255,255,0.03)",
                color: "inherit",
                cursor: "pointer",
                textAlign: "left",
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  width: "100%",
                  gap: "4px",
                }}
              >
                <span style={{ fontSize: "11px", fontWeight: 700 }}>
                  {preset.name}
                </span>
                <span
                  style={{
                    fontSize: "9px",
                    opacity: 0.75,
                    textTransform: "uppercase",
                  }}
                >
                  {preset.default_mode}
                </span>
              </div>
              <div style={{ display: "flex", gap: "4px", alignItems: "center" }}>
                {preset.swatches.slice(0, 4).map((hex, idx) => (
                  <span
                    key={`${preset.id}-${idx}`}
                    style={{
                      width: "12px",
                      height: "12px",
                      borderRadius: "999px",
                      backgroundColor: hex,
                      border: "1px solid rgba(148,163,184,0.45)",
                      display: "inline-block",
                    }}
                  />
                ))}
              </div>
            </button>
          );
        })}
      </div>

      {/* Advanced Surface, Corners & Custom Brand Hex Controls */}
      {expanded && (
        <div
          style={{
            marginTop: "10px",
            paddingTop: "10px",
            borderTop: "1px solid var(--border, rgba(255,255,255,0.1))",
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
            gap: "10px",
          }}
        >
          <div>
            <div style={{ fontSize: "11px", fontWeight: 600, marginBottom: "4px" }}>
              Surface Style
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "4px" }}>
              {SURFACE_OPTIONS.map((opt) => {
                const active = value.surface_style === opt.id;
                return (
                  <button
                    key={opt.id}
                    type="button"
                    className={active ? "" : "secondary"}
                    style={{ padding: "3px 8px", fontSize: "11px" }}
                    onClick={() =>
                      onChange({
                        ...value,
                        surface_style: active ? null : opt.id,
                      })
                    }
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <div style={{ fontSize: "11px", fontWeight: 600, marginBottom: "4px" }}>
              Corner Shape
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "4px" }}>
              {CORNER_OPTIONS.map((opt) => {
                const active = value.corner_style === opt.id;
                return (
                  <button
                    key={opt.id}
                    type="button"
                    className={active ? "" : "secondary"}
                    style={{ padding: "3px 8px", fontSize: "11px" }}
                    onClick={() =>
                      onChange({
                        ...value,
                        corner_style: active ? null : opt.id,
                      })
                    }
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div>
            <div style={{ fontSize: "11px", fontWeight: 600, marginBottom: "4px" }}>
              Custom Brand Colors (Optional)
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <label style={{ display: "flex", alignItems: "center", gap: "4px", fontSize: "11px" }}>
                Primary
                <input
                  type="color"
                  value={value.primary_color || activePreset?.swatches[2] || "#8b5cf6"}
                  onChange={(e) => onChange({ ...value, primary_color: e.target.value })}
                  style={{ width: "26px", height: "24px", padding: 0, border: "none", cursor: "pointer" }}
                />
              </label>
              <label style={{ display: "flex", alignItems: "center", gap: "4px", fontSize: "11px" }}>
                Accent
                <input
                  type="color"
                  value={value.accent_color || activePreset?.swatches[3] || "#06b6d4"}
                  onChange={(e) => onChange({ ...value, accent_color: e.target.value })}
                  style={{ width: "26px", height: "24px", padding: 0, border: "none", cursor: "pointer" }}
                />
              </label>
              {(value.primary_color || value.accent_color) && (
                <button
                  type="button"
                  className="secondary"
                  style={{ padding: "2px 6px", fontSize: "10px" }}
                  onClick={() =>
                    onChange({ ...value, primary_color: null, accent_color: null })
                  }
                >
                  Clear
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
