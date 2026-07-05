import React from "react";

const SOAP_FIELDS = ["subjective", "objective", "assessment", "plan"];
const LABELS = {
  subjective: "S — Subjective",
  objective: "O — Objective",
  assessment: "A — Assessment",
  plan: "P — Plan",
};

export default function AIDraftPanel({ draft, onChange }) {
  const soap = draft?.soap || {};
  const entities = draft?.entities || {};

  return (
    <div style={styles.panel}>
      <div style={styles.header}>
        <span style={styles.badge}>2</span> AI Draft
        <span style={styles.tag}>Editable</span>
      </div>
      <div style={styles.body}>
        {!draft ? (
          <p style={styles.placeholder}>AI draft will appear here after processing.</p>
        ) : (
          <>
            {SOAP_FIELDS.map((field) => (
              <div key={field} style={styles.section}>
                <label style={styles.label}>{LABELS[field]}</label>
                <textarea
                  style={styles.textarea}
                  value={soap[field] || ""}
                  onChange={(e) =>
                    onChange({ ...draft, soap: { ...soap, [field]: e.target.value } })
                  }
                />
              </div>
            ))}
            <div style={styles.section}>
              <label style={styles.label}>Extracted Entities</label>
              {["symptoms", "diagnoses", "medications", "treatment_plan"].map((key) =>
                entities[key]?.length ? (
                  <div key={key} style={styles.entityBlock}>
                    <span style={styles.entityLabel}>{key}</span>
                    <ul style={styles.list}>
                      {entities[key].map((v, i) => <li key={i}>{v}</li>)}
                    </ul>
                  </div>
                ) : null
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

const styles = {
  panel: { flex: 1, border: "1px solid #d1d5db", borderRadius: 8, display: "flex", flexDirection: "column", overflow: "hidden", background: "#fffbeb" },
  header: { padding: "12px 16px", background: "#d97706", color: "#fff", fontWeight: 600, fontSize: 14, display: "flex", alignItems: "center", gap: 8 },
  badge: { background: "#fff", color: "#d97706", borderRadius: "50%", width: 22, height: 22, display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: 12, fontWeight: 700 },
  tag: { marginLeft: "auto", background: "rgba(255,255,255,0.25)", borderRadius: 4, padding: "2px 8px", fontSize: 11 },
  body: { padding: 16, overflowY: "auto", flex: 1 },
  placeholder: { color: "#9ca3af", fontStyle: "italic", fontSize: 14 },
  section: { marginBottom: 16 },
  label: { display: "block", fontWeight: 600, fontSize: 12, color: "#92400e", marginBottom: 4, textTransform: "uppercase", letterSpacing: "0.05em" },
  textarea: { width: "100%", minHeight: 80, padding: 8, borderRadius: 6, border: "1px solid #fcd34d", fontSize: 13, lineHeight: 1.6, resize: "vertical", fontFamily: "inherit", background: "#fff", boxSizing: "border-box" },
  entityBlock: { marginBottom: 8 },
  entityLabel: { fontSize: 11, fontWeight: 600, color: "#b45309", textTransform: "uppercase" },
  list: { margin: "4px 0 0 16px", fontSize: 13, color: "#374151" },
};
