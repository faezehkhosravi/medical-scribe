import React, { useState } from "react";
import TranscriptPanel from "./components/TranscriptPanel";
import AIDraftPanel from "./components/AIDraftPanel";
import ApprovedRecordPanel from "./components/ApprovedRecordPanel";
import { uploadAudio, generateDraft, approveRecord } from "./api/client";

export default function App() {
  const [step, setStep] = useState("idle"); // idle | uploading | generating | reviewing | approved
  const [recordId, setRecordId] = useState(null);
  const [transcript, setTranscript] = useState(null);
  const [draft, setDraft] = useState(null);
  const [approved, setApproved] = useState(null);
  const [corrections, setCorrections] = useState([]);
  const [error, setError] = useState(null);

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setError(null);
    setStep("uploading");
    try {
      const res = await uploadAudio(file);
      setRecordId(res.data.record_id);
      setTranscript(res.data.transcript);
      setStep("generating");
      const draftRes = await generateDraft(res.data.record_id);
      setDraft(draftRes.data.ai_draft);
      setStep("reviewing");
    } catch (err) {
      setError(err.response?.data?.detail || "Something went wrong.");
      setStep("idle");
    }
  };

  const handleDraftChange = (updatedDraft) => {
    // Track what changed for the corrections log
    const origSoap = draft?.soap || {};
    const newSoap = updatedDraft?.soap || {};
    const newCorrections = [];
    for (const field of ["subjective", "objective", "assessment", "plan"]) {
      if (origSoap[field] !== newSoap[field]) {
        newCorrections.push({ field, original: origSoap[field], corrected: newSoap[field] });
      }
    }
    setCorrections(newCorrections);
    setDraft(updatedDraft);
  };

  const handleApprove = async () => {
    setStep("approved");
    try {
      await approveRecord(recordId, draft, corrections);
      setApproved(draft);
    } catch (err) {
      setError(err.response?.data?.detail || "Approval failed.");
      setStep("reviewing");
    }
  };

  const reset = () => {
    setStep("idle"); setRecordId(null); setTranscript(null);
    setDraft(null); setApproved(null); setCorrections([]); setError(null);
  };

  return (
    <div style={styles.root}>
      <header style={styles.header}>
        <div style={styles.logo}>🩺 Medical Scribe</div>
        <div style={styles.subtitle}>AI-assisted consultation recording & structured record generation</div>
        {step !== "idle" && (
          <button onClick={reset} style={styles.resetBtn}>+ New Consultation</button>
        )}
      </header>

      {step === "idle" && (
        <div style={styles.uploadBox}>
          <p style={styles.uploadTitle}>Upload a consultation recording</p>
          <p style={styles.uploadHint}>Supported formats: .wav .mp3 .m4a .ogg .webm</p>
          <label style={styles.uploadLabel}>
            Choose Audio File
            <input type="file" accept=".wav,.mp3,.m4a,.ogg,.webm" onChange={handleUpload} style={{ display: "none" }} />
          </label>
        </div>
      )}

      {(step === "uploading" || step === "generating") && (
        <div style={styles.loading}>
          <div style={styles.spinner} />
          <p>{step === "uploading" ? "Transcribing audio with Whisper..." : "Generating SOAP note with AI..."}</p>
        </div>
      )}

      {error && <div style={styles.error}>{error}</div>}

      {(step === "reviewing" || step === "approved") && (
        <>
          <div style={styles.panels}>
            <TranscriptPanel transcript={transcript} />
            <AIDraftPanel draft={draft} onChange={handleDraftChange} />
            <ApprovedRecordPanel
              record={approved}
              recordId={recordId}
              onApprove={step === "reviewing" ? handleApprove : null}
              approving={step === "approved" && !approved}
            />
          </div>
          {step === "reviewing" && (
            <div style={styles.approveBar}>
              <span style={styles.approveHint}>Review and edit the AI draft, then approve to save the record.</span>
              <button onClick={handleApprove} style={styles.approveBtn}>✓ Approve Record</button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

const styles = {
  root: { minHeight: "100vh", background: "#f3f4f6", fontFamily: "'Inter', system-ui, sans-serif" },
  header: { background: "#1e3a5f", color: "#fff", padding: "16px 32px", display: "flex", alignItems: "center", gap: 16 },
  logo: { fontSize: 20, fontWeight: 700 },
  subtitle: { fontSize: 13, opacity: 0.7, flex: 1 },
  resetBtn: { background: "rgba(255,255,255,0.15)", border: "1px solid rgba(255,255,255,0.3)", color: "#fff", borderRadius: 6, padding: "6px 14px", cursor: "pointer", fontSize: 13 },
  uploadBox: { maxWidth: 480, margin: "80px auto", background: "#fff", borderRadius: 12, padding: 40, textAlign: "center", boxShadow: "0 2px 12px rgba(0,0,0,0.08)" },
  uploadTitle: { fontSize: 18, fontWeight: 600, color: "#111827", marginBottom: 8 },
  uploadHint: { fontSize: 13, color: "#6b7280", marginBottom: 24 },
  uploadLabel: { display: "inline-block", background: "#1e40af", color: "#fff", padding: "10px 24px", borderRadius: 6, cursor: "pointer", fontWeight: 600, fontSize: 14 },
  loading: { display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", marginTop: 80, gap: 16, color: "#374151" },
  spinner: { width: 40, height: 40, border: "4px solid #e5e7eb", borderTop: "4px solid #1e40af", borderRadius: "50%", animation: "spin 0.8s linear infinite" },
  error: { maxWidth: 600, margin: "16px auto", background: "#fee2e2", border: "1px solid #fca5a5", color: "#991b1b", padding: "12px 16px", borderRadius: 8, fontSize: 14 },
  panels: { display: "flex", gap: 16, padding: "24px 24px 0", height: "calc(100vh - 160px)" },
  approveBar: { display: "flex", alignItems: "center", justifyContent: "space-between", padding: "12px 24px", background: "#fff", borderTop: "1px solid #e5e7eb" },
  approveHint: { fontSize: 13, color: "#6b7280" },
  approveBtn: { background: "#15803d", color: "#fff", border: "none", borderRadius: 6, padding: "10px 24px", fontWeight: 600, fontSize: 14, cursor: "pointer" },
};
