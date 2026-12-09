// NEW: Video and 3D grading — browser recording or upload for each side.

import React, { useEffect, useRef, useState } from "react";

function SideCapture({ label, file, onFile, disabled, onRecording }) {
  const preview = useRef(null);
  const recorder = useRef(null);
  const stream = useRef(null);
  const timer = useRef(null);
  const mounted = useRef(true);

  const [recording, setRecording] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");
  const [url, setUrl] = useState("");

  function release() {
    clearTimeout(timer.current);
    stream.current?.getTracks().forEach(track => track.stop());
    stream.current = null;
  }

  useEffect(() => {
    mounted.current = true;

    return () => {
      mounted.current = false;

      if (recorder.current?.state === "recording") {
        recorder.current.stop();
      }

      release();
    };
  }, []);

  useEffect(() => {
    if (!file) {
      setUrl("");
      return;
    }

    const next = URL.createObjectURL(file);
    setUrl(next);

    return () => URL.revokeObjectURL(next);
  }, [file]);

  async function start() {
    setError("");
    setStarting(true);
    onRecording(true);

    try {
      if (
        !navigator.mediaDevices?.getUserMedia ||
        !window.MediaRecorder
      ) {
        throw new Error(
          "Recording is unavailable here. Use the video file picker instead."
        );
      }

      const media = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: "environment" },
          width: { ideal: 1280 },
          height: { ideal: 720 }
        },
        audio: false
      });

      if (!mounted.current) {
        media.getTracks().forEach(track => track.stop());
        return;
      }

      stream.current = media;

      const type = [
        "video/mp4",
        "video/webm;codecs=vp8",
        "video/webm"
      ].find(t => MediaRecorder.isTypeSupported(t));

      const instance = new MediaRecorder(media, {
        ...(type ? { mimeType: type } : {}),
        videoBitsPerSecond: 2500000
      });

      recorder.current = instance;

      const chunks = [];

      instance.ondataavailable = e => {
        if (e.data.size) {
          chunks.push(e.data);
        }
      };

      instance.onstop = () => {
        release();

        if (!mounted.current) return;

        const mime = (
          instance.mimeType ||
          chunks[0]?.type ||
          "video/webm"
        ).split(";")[0];

        const ext =
          mime === "video/mp4"
            ? "mp4"
            : mime === "video/quicktime"
            ? "mov"
            : "webm";

        const next = new File(
          chunks,
          `${label.toLowerCase()}.${ext}`,
          { type: mime }
        );

        setRecording(false);
        onRecording(false);

        if (!next.size || next.size > 30 * 1024 * 1024) {
          setError(
            "Recording is empty or over 30 MB. Record again."
          );
        } else {
          onFile(next);
        }
      };

      instance.onerror = () => {
        release();
        setRecording(false);
        onRecording(false);
        setError("Recording failed. Try the file picker.");
      };

      instance.start();
      setRecording(true);

      if (preview.current) {
        preview.current.srcObject = media;
        preview.current.play().catch(() => {});
      }

      timer.current = setTimeout(() => {
        if (instance.state === "recording") {
          instance.stop();
        }
      }, 15000);

    } catch (e) {
      release();
      onRecording(false);
      setError(e.message);

    } finally {
      if (mounted.current) {
        setStarting(false);
      }
    }
  }

  function stop() {
    if (recorder.current?.state === "recording") {
      recorder.current.stop();
    }
  }

  function choose(e) {
    const next = e.target.files?.[0];

    if (!next) return;

    setError("");

    if (next.size > 30 * 1024 * 1024) {
      setError("Video must be under 30 MB.");
      return;
    }

    onFile(next);
  }

  return (
    <section
      style={{
        border: "1px solid #ccd5d0",
        borderRadius: 8,
        padding: 10,
        margin: "8px 0"
      }}
    >
      <strong>{label} video</strong>

      <p style={{ fontSize: 13 }}>
        Keep all four corners visible. Move slowly through
        several angles.
      </p>

      <video
        ref={preview}
        muted
        playsInline
        autoPlay
        style={{
          display: recording ? "block" : "none",
          width: "100%",
          maxHeight: 240,
          background: "#111"
        }}
      />

      {url && !recording && (
        <video
          src={url}
          controls
          playsInline
          style={{
            width: "100%",
            maxHeight: 240
          }}
        />
      )}

      <div
        style={{
          display: "flex",
          gap: 8,
          flexWrap: "wrap",
          margin: "8px 0"
        }}
      >
        {recording ? (
          <button type="button" onClick={stop}>
            Stop recording
          </button>
        ) : (
          <button
            type="button"
            disabled={disabled || starting}
            onClick={start}
          >
            {starting
              ? "Opening camera..."
              : "Record video (15s max)"}
          </button>
        )}

        {file && !recording && (
          <button
            type="button"
            disabled={disabled}
            onClick={() => onFile(null)}
          >
            Remove video
          </button>
        )}
      </div>

      <input
        aria-label={`${label} video file`}
        type="file"
        accept="video/mp4,video/quicktime,video/webm,.mp4,.mov,.webm"
        capture="environment"
        disabled={disabled || recording || starting}
        onChange={choose}
      />

      {file && (
        <p style={{ fontSize: 12 }}>
          {file.name} ({(file.size / 1048576).toFixed(1)} MB)
        </p>
      )}

      {error && (
        <p role="alert" style={{ color: "#a33" }}>
          {error}
        </p>
      )}
    </section>
  );
}

export default function VideoCapture({
  apiUrl,
  sessionId,
  onResult,
  disabled = false,
  cardHint = "",
  onBusy
}) {
  const [front, setFront] = useState(null);
  const [back, setBack] = useState(null);

  // NEW: Bug fix — separate card hint and set hint variables.
  const [hint, setCardHint] = useState("");
  const [setHint, setSetHint] = useState("");

  const [busy, setBusy] = useState(false);
  const [frontActive, setFrontActive] = useState(false);
  const [backActive, setBackActive] = useState(false);
  const [message, setMessage] = useState("");

  async function submit() {
    if (
      !front ||
      !back ||
      busy ||
      frontActive ||
      backActive
    ) {
      return;
    }

    setBusy(true);
    onBusy?.(true);
    setMessage("");

    try {
      const form = new FormData();

      function append(key, file) {
        const mime =
          file.type.split(";")[0] ||
          {
            mp4: "video/mp4",
            mov: "video/quicktime",
            webm: "video/webm"
          }[file.name.split(".").pop().toLowerCase()];

        if (
          ![
            "video/mp4",
            "video/quicktime",
            "video/webm"
          ].includes(mime)
        ) {
          throw new Error("Choose MP4, MOV or WebM video.");
        }

        form.append(
          key,
          new Blob([file], { type: mime }),
          file.name
        );
      }

      append("front_video", front);
      append("back_video", back);

      form.append("card_hint", (hint || cardHint).trim());
      form.append("set_hint", setHint.trim());

      const path = sessionId
        ? `/api/mobile-sessions/${encodeURIComponent(sessionId)}/video`
        : "/api/assessments/video";

      const response = await fetch(apiUrl + path, {
        method: "POST",
        body: form
      });

      const body = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof body.detail === "string"
            ? body.detail
            : `Upload failed (${response.status})`
        );
      }

      onResult?.(body);

      setMessage(
        sessionId
          ? "Video assessment sent to laptop."
          : "Video assessment complete. See your report."
      );

      if (sessionId) {
        setFront(null);
        setBack(null);
      }

    } catch (e) {
      setMessage(e.message || "Video assessment failed.");

    } finally {
      setBusy(false);
      onBusy?.(false);
    }
  }

  return (
    <div
      style={{
        margin: "12px 0",
        padding: 12,
        border: "1px solid #a5b7ad",
        borderRadius: 10,
        background: "#f4faf6",
        color: "#173c2e"
      }}
    >
      <h3 style={{ margin: "0 0 8px" }}>
        Video card scan · 3D inspection
      </h3>

      <p style={{ fontSize: 13 }}>
        Record the front and back separately (same card).
        Use a dark background and diffuse lighting.
        Maximum 30 seconds and 30 MB per file.
      </p>

      <SideCapture
        label="Front"
        file={front}
        onFile={setFront}
        onRecording={setFrontActive}
        disabled={busy || disabled || backActive}
      />

      <SideCapture
        label="Back"
        file={back}
        onFile={setBack}
        onRecording={setBackActive}
        disabled={busy || disabled || frontActive}
      />

      {/* NEW: Bug fix — use the correct card hint setter. */}
      <label style={{ display: "block", fontSize: 13 }}>
        Optional card name and number

        <input
          value={hint}
          onChange={e => setCardHint(e.target.value)}
          placeholder="Charizard V 018/159"
          style={{
            display: "block",
            width: "95%",
            margin: "4px 0 8px"
          }}
          disabled={busy}
        />
      </label>

      <label style={{ display: "block", fontSize: 13 }}>
        Optional set

        <input
          value={setHint}
          onChange={e => setSetHint(e.target.value)}
          placeholder="Crown Zenith"
          style={{
            display: "block",
            width: "95%",
            margin: "4px 0 8px"
          }}
          disabled={busy}
        />
      </label>

      <button
        type="button"
        disabled={
          !front ||
          !back ||
          busy ||
          disabled ||
          frontActive ||
          backActive
        }
        onClick={submit}
        style={{
          padding: 10,
          width: "100%",
          fontWeight: 700
        }}
      >
        {busy
          ? "Analyzing videos..."
          : sessionId
          ? "Analyze and send to laptop"
          : "Analyze videos & build 3D card"}
      </button>

      {message && (
        <p role="status" style={{ fontSize: 13 }}>
          {message}
        </p>
      )}
    </div>
  );
}