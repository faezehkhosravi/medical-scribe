import React, { useState, useEffect } from "react";
import TranscriptPanel from "./components/TranscriptPanel";
import AIDraftPanel from "./components/AIDraftPanel";
import ApprovedRecordPanel from "./components/ApprovedRecordPanel";
import { uploadAudio, generateDraft, approveRecord, login, listRecords, getRecord, clearAuth, hasValidStoredToken } from "./api/client";

export default function App() {
  const [step, setStep] = useState("idle"); // idle | uploading | generating | reviewing | approved
  const [recordId, setRecordId] = useState(null);
  const [transcript, setTranscript] = useState(null);
  const [transcriptFallback, setTranscriptFallback] = useState(false);
  const [draft, setDraft] = useState(null);
  const [approved, setApproved] = useState(null);
  const [corrections, setCorrections] = useState([]);
  const [records, setRecords] = useState([]);
  const [error, setError] = useState(null);
  const [loginUser, setLoginUser] = useState("clinician");
  const [loginPassword, setLoginPassword] = useState("clinician");
  const [loginMode, setLoginMode] = useState(!hasValidStoredToken());

  const loadRecords = async () => {
    try {
      const res = await listRecords();
      setRecords(res.data || []);
    } catch (err) {
      if (err.response?.status === 401) {
        clearAuth();
        setLoginMode(true);
        reset();
        setError("Invalid authentication token. Please login again.");
        return;
      }
      setError(err.response?.data?.detail || "Unable to load records.");
    }
  };

  useEffect(() => {
    if (!hasValidStoredToken()) {
      clearAuth();
      setLoginMode(true);
      return;
    }
    if (!loginMode) {
      loadRecords();
    }
  }, []);

  const openRecord = async (recordId) => {
    setError(null);
    try {
      const res = await getRecord(recordId);
      const record = res.data || {};
      setRecordId(record.id);
      setTranscript(record.raw_transcript || "");
      setTranscriptFallback(false);
      setDraft(record.ai_draft || null);
      setApproved(record.approved_record || null);
      setCorrections([]);
      setStep(record.approved_record ? "approved" : "reviewing");
    } catch (err) {
      if (err.response?.status === 401) {
        clearAuth();
        setLoginMode(true);
        reset();
        setError("Invalid authentication token. Please login again.");
        return;
      }
      setError(err.response?.data?.detail || "Unable to load record detail.");
      setStep("idle");
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError(null);
    clearAuth();
    try {
      await login(loginUser, loginPassword);
      if (hasValidStoredToken()) {
        setLoginMode(false);
        await loadRecords();
        setStep("idle");
      } else {
        setLoginMode(true);
        setError("Invalid authentication token. Please login again.");
      }
    } catch (err) {
      clearAuth();
      setLoginMode(true);
      setError(err.response?.data?.detail || "Login failed.");
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setError(null);
    setStep("uploading");
    try {
      const res = await uploadAudio(file);
      setRecordId(res.data.record_id);
      setTranscript(res.data.transcript);
      setTranscriptFallback(!!res.data.transcript_fallback);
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
    setStep("idle"); setRecordId(null); setTranscript(null); setTranscriptFallback(false);
    setDraft(null); setApproved(null); setCorrections([]); setError(null);
  };

  const logout = () => {
    clearAuth();
    setLoginMode(true);
    reset();
  };

  return (
    <div style={styles.root}>
      <header style={styles.header}>
        <div style={styles.logo}>🩺 Medical Scribe</div>
        <div style={styles.subtitle}>AI-assisted consultation recording & structured record generation</div>
        {step !== "idle" && (
          <button onClick={reset} style={styles.resetBtn}>+ New Consultation</button>
        )}
        {!loginMode && (
          <button onClick={logout} style={styles.logoutBtn}>Logout</button>
        )}
      </header>

      {loginMode && (
        <div style={styles.loginBox}>
          <div style={styles.loginCard}>
            <p style={styles.uploadTitle}>Clinical Login</p>
            <p style={styles.uploadHint}>Sign in as a clinician to begin.</p>
            <form onSubmit={handleLogin} style={styles.form}>
              <label style={styles.inputLabel}>Username</label>
              <input style={styles.input} value={loginUser} onChange={(e) => setLoginUser(e.target.value)} autoComplete="username" />
              <label style={styles.inputLabel}>Password</label>
              <input style={styles.input} value={loginPassword} onChange={(e) => setLoginPassword(e.target.value)} type="password" autoComplete="current-password" />
              <button style={styles.loginBtn} type="submit">Login</button>
            </form>
          </div>
        </div>
      )}

      {!loginMode && step === "idle" && (
        <>
          <div style={styles.uploadBox}>
            <p style={styles.uploadTitle}>Upload a consultation recording</p>
            <p style={styles.uploadHint}>Supported formats: .wav .mp3 .m4a .ogg .webm</p>
            <label style={styles.uploadLabel}>
              Choose Audio File
              <input type="file" accept=".wav,.mp3,.m4a,.ogg,.webm" onChange={handleUpload} style={{ display: "none" }} />
            </label>
          </div>

          <div style={styles.recordsPanel}>
            <div style={styles.recordsHeader}>Clinical Record List</div>
            {records.length === 0 ? (
              <div style={styles.emptyRecords}>No records yet for this clinician.</div>
            ) : (
              <ul style={styles.recordsList}>
                {records.map((record) => (
                  <li key={record.id} style={styles.recordItem}>
                    <button onClick={() => openRecord(record.id)} style={styles.recordOpenBtn}>
                      <span style={styles.recordId}>#{record.id}</span>
                    </button>
                    <span style={styles.recordStatus}>{record.status}</span>
                    <span style={styles.recordDate}>{record.created_at || "New"}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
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
            <TranscriptPanel transcript={transcript} fallback={transcriptFallback} />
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
  logoutBtn: { background: "rgba(255,255,255,0.15)", border: "1px solid rgba(255,255,255,0.3)", color: "#fff", borderRadius: 6, padding: "6px 14px", cursor: "pointer", fontSize: 13 },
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
  recordsPanel: { maxWidth: 680, margin: "16px auto 60px", background: "#fff", borderRadius: 8, boxShadow: "0 2px 12px rgba(0,0,0,0.08)", overflow: "hidden" },
  recordsHeader: { background: "#1e40af", color: "#fff", padding: "12px 16px", fontWeight: 700, fontSize: 14 },
  recordsList: { margin: 0, padding: 0, listStyle: "none" },
  recordItem: { display: "flex", alignItems: "center", gap: 12, padding: "12px 16px", borderBottom: "1px solid #e5e7eb", fontSize: 13 },
  recordOpenBtn: { border: "none", background: "transparent", padding: 0, cursor: "pointer" },
  recordId: { fontWeight: 700, color: "#1e40af" },
  recordStatus: { marginLeft: "auto", background: "#e0f2fe", color: "#075985", borderRadius: 4, padding: "3px 8px" },
  recordDate: { color: "#64748b", fontSize: 12 },
  emptyRecords: { padding: 16, color: "#6b7280", fontSize: 13 },
  loginBox: { maxWidth: 480, margin: "80px auto", background: "#fff", borderRadius: 12, padding: 40, textAlign: "center", boxShadow: "0 2px 12px rgba(0,0,0,0.08)" },
  loginCard: { width: "100%" },
  form: { display: "flex", flexDirection: "column", gap: 8, textAlign: "left" },
  inputLabel: { fontSize: 12, fontWeight: 700, color: "#334155" },
  input: { padding: "10px 12px", borderRadius: 6, border: "1px solid #cbd5e1", fontSize: 14 },
  loginBtn: { marginTop: 16, background: "#1e40af", color: "#fff", border: "none", borderRadius: 6, padding: "10px 16px", fontWeight: 700, cursor: "pointer" },
};
