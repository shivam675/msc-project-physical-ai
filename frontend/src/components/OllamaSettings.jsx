import { useEffect, useState } from "react";
import { KeyRound, PlugZap, Save } from "lucide-react";

import { api } from "../api/client.js";

const storageKey = "vtk-ollama-settings-v1";

export function OllamaSettings({ compact = false }) {
  const [endpoint, setEndpoint] = useState("http://localhost:11434");
  const [model, setModel] = useState("ministral-3:3b");
  const [bearerToken, setBearerToken] = useState("");
  const [hasBearerToken, setHasBearerToken] = useState(false);
  const [verifyTls, setVerifyTls] = useState(true);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const saved = JSON.parse(localStorage.getItem(storageKey) || "{}");
    api.ollamaSettings()
      .then((data) => {
        const settings = data.settings;
        setEndpoint(saved.endpoint || settings.endpoint);
        setModel(saved.model || settings.model);
        setVerifyTls(saved.verify_tls ?? settings.verify_tls ?? true);
        setHasBearerToken(settings.has_bearer_token);
      })
      .catch(() => {
        setEndpoint(saved.endpoint || "http://localhost:11434");
        setModel(saved.model || "ministral-3:3b");
        setVerifyTls(saved.verify_tls ?? true);
      });
  }, []);

  async function save() {
    setBusy(true);
    setStatus("");
    try {
      localStorage.setItem(storageKey, JSON.stringify({ endpoint, model, verify_tls: verifyTls }));
      const payload = { endpoint, model, verify_tls: verifyTls };
      if (bearerToken.trim()) payload.bearer_token = bearerToken;
      const data = await api.updateOllamaSettings(payload);
      setHasBearerToken(data.settings.has_bearer_token);
      setBearerToken("");
      setStatus("Saved");
    } catch (err) {
      setStatus(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function test() {
    setBusy(true);
    setStatus("");
    try {
      await save();
      const data = await api.testOllama();
      setStatus(data.ok ? "Connected" : data.error);
    } catch (err) {
      setStatus(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={compact ? "settings-panel settings-panel-compact" : "panel settings-panel"}>
      <div className="panel-header">
        <div className="title-row">
          <KeyRound size={18} />
          <h2>Ollama</h2>
        </div>
        <span className={hasBearerToken ? "token-pill active" : "token-pill"}>{hasBearerToken ? "Token in memory" : "Local/default"}</span>
      </div>
      <div className="settings-grid">
        <label>
          <span>Endpoint</span>
          <input value={endpoint} onChange={(event) => setEndpoint(event.target.value)} placeholder="http://localhost:11434" />
        </label>
        <label>
          <span>Model</span>
          <input value={model} onChange={(event) => setModel(event.target.value)} placeholder="ministral-3:3b" />
        </label>
        <label>
          <span>Bearer token</span>
          <input value={bearerToken} onChange={(event) => setBearerToken(event.target.value)} type="password" placeholder={hasBearerToken ? "Stored in backend memory" : "Only for remote endpoints"} />
        </label>
        <label className="checkbox-row">
          <input type="checkbox" checked={verifyTls} onChange={(event) => setVerifyTls(event.target.checked)} />
          <span>Verify TLS certificate</span>
        </label>
      </div>
      <div className="button-row settings-actions">
        <button onClick={save} disabled={busy}>
          <Save size={16} />
          Save
        </button>
        <button className="primary" onClick={test} disabled={busy}>
          <PlugZap size={16} />
          Test
        </button>
        {status && <span>{status}</span>}
      </div>
    </div>
  );
}
