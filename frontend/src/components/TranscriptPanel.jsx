import React from "react";

export default function TranscriptPanel({ transcript, fallback }) {
  return (
    <div style={styles.panel}>
      <div style={styles.header}>
        <span style={styles.badge}>1</span> Raw Transcript
      </div>
      <div style={styles.body}>
        {transcript ? (
          <>
            {fallback && (
              <div style={styles.fallbackWarning}>
                ⚠️ Whisper could not transcribe this file — this is a local fallback
                placeholder, not a real transcript.
              </div>
            )}
            <p style={styles.text}>{transcript}</p>
          </>
        ) : (
          <p style={styles.placeholder}>Transcript will appear here after upload.</p>
        )}
      </div>
    </div>
  );
}

const styles = {
  panel: {
    flex: 1,
    border: "1px solid #d1d5db",
    borderRadius: 8,
    display: "flex",
    flexDirection: "column",
    overflow: "hidden",
    background: "#f9fafb",
  },
  header: {
    padding: "12px 16px",
    background: "#1e40af",
    color: "#fff",
    fontWeight: 600,
    fontSize: 14,
    display: "flex",
    alignItems: "center",
    gap: 8,
  },
  badge: {
    background: "#fff",
    color: "#1e40af",
    borderRadius: "50%",
    width: 22,
    height: 22,
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    fontSize: 12,
    fontWeight: 700,
  },
  body: { padding: 16, overflowY: "auto", flex: 1 },
  text: { whiteSpace: "pre-wrap", lineHeight: 1.7, fontSize: 14, color: "#111827" },
  placeholder: { color: "#9ca3af", fontStyle: "italic", fontSize: 14 },
  fallbackWarning: { background: "#fef2f2", border: "1px solid #fca5a5", color: "#991b1b", borderRadius: 6, padding: "10px 12px", fontSize: 12.5, lineHeight: 1.5, marginBottom: 12 },
};
