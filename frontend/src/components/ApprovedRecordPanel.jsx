import React from "react";
import { getFhirUrl, getPdfUrl } from "../api/client";

const SOAP_FIELDS = ["subjective", "objective", "assessment", "plan"];
const LABELS = { subjective: "S — Subjective", objective: "O — Objective", assessment: "A — Assessment", plan: "P — Plan" };

export default function ApprovedRecordPanel({ record, recordId, onApprove, approving }) {
  const soap = record?.soap || {};

  return (
    <div style={styles.panel}>
      <div style={styles.header}>
        <span style={styles.badge}>3</span> Approved Record
        {record && <span style={styles.approvedTag}>✓ Approved</span>}
      </div>
      <div style={styles.body}>
        {!record ? (
          <p style={styles.placeholder}>The clinician-approved record will appear here.</p>
        ) : (
          <>
            {SOAP_FIELDS.map((field) => (
              <div key={field} style={styles.section}>
                <div style={styles.label}>{LABELS[field]}</div>
                <p style={styles.text}>{soap[field] || "—"}</p>
              </div>
            ))}
            <div style={styles.exportRow}>
              <a href={getFhirUrl(recordId)} target="_blank" rel="noreferrer" style={styles.exportBtn}>
                ↓ FHIR JSON
              </a>
              <a href={getPdfUrl(recordId)} target="_blank" rel="noreferrer" style={{ ...styles.exportBtn, background: "#065f46" }}>
                ↓ PDF
              </a>
            </div>
          </>
        )}
        {!record && onApprove && (
          <button onClick={onApprove} disabled={approving} style={styles.approveBtn}>
            {approving ? "Approving..." : "✓ Approve Record"}
          </button>
        )}
      </div>
    </div>
  );
}

const styles = {
  panel: { flex: 1, border: "1px solid #d1d5db", borderRadius: 8, display: "flex", flexDirection: "column", overflow: "hidden", background: "#f0fdf4" },
  header: { padding: "12px 16px", background: "#15803d", color: "#fff", fontWeight: 600, fontSize: 14, display: "flex", alignItems: "center", gap: 8 },
  badge: { background: "#fff", color: "#15803d", borderRadius: "50%", width: 22, height: 22, display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: 12, fontWeight: 700 },
  approvedTag: { marginLeft: "auto", fontSize: 12, background: "rgba(255,255,255,0.25)", borderRadius: 4, padding: "2px 8px" },
  body: { padding: 16, overflowY: "auto", flex: 1 },
  placeholder: { color: "#9ca3af", fontStyle: "italic", fontSize: 14 },
  section: { marginBottom: 16 },
  label: { fontWeight: 600, fontSize: 12, color: "#166534", marginBottom: 4, textTransform: "uppercase", letterSpacing: "0.05em" },
  text: { fontSize: 14, color: "#111827", lineHeight: 1.7, margin: 0, whiteSpace: "pre-wrap" },
  approveBtn: { marginTop: 16, width: "100%", padding: "10px 0", background: "#15803d", color: "#fff", border: "none", borderRadius: 6, fontWeight: 600, fontSize: 14, cursor: "pointer" },
  exportRow: { display: "flex", gap: 8, marginTop: 16 },
  exportBtn: { flex: 1, padding: "8px 0", background: "#1e40af", color: "#fff", borderRadius: 6, textAlign: "center", textDecoration: "none", fontWeight: 600, fontSize: 13 },
};
