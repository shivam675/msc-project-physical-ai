import { useEffect, useMemo, useState } from "react";

import { api } from "./api/client.js";
import { connectSimulationSocket } from "./api/websocket.js";
import { CameraView } from "./components/CameraView.jsx";
import { CommandBox } from "./components/CommandBox.jsx";
import { ExecutionLog } from "./components/ExecutionLog.jsx";
import { Header } from "./components/Header.jsx";
import { ObjectPanel } from "./components/ObjectPanel.jsx";
import { PathPreview } from "./components/PathPreview.jsx";
import { PlanPanel } from "./components/PlanPanel.jsx";
import { SimControls } from "./components/SimControls.jsx";

const examples = [
  "Stack the red block on the blue cylinder",
  "Move the yellow block near the green cube",
  "Move the red block to the left of the blue cylinder",
  "Arrange all blocks in a row",
  "Clear the table",
];

export default function App() {
  const [worldState, setWorldState] = useState(null);
  const [commandText, setCommandText] = useState(examples[0]);
  const [currentPlan, setCurrentPlan] = useState(null);
  const [parsed, setParsed] = useState(null);
  const [activeStepIndex, setActiveStepIndex] = useState(null);
  const [logs, setLogs] = useState([]);
  const [cameraView, setCameraView] = useState("main");
  const [isConnected, setIsConnected] = useState(false);
  const [isPlanning, setIsPlanning] = useState(false);
  const [isExecuting, setIsExecuting] = useState(false);
  const [error, setError] = useState("");

  const status = useMemo(() => {
    if (error) return "Error";
    if (isExecuting || worldState?.execution?.active) return "Executing";
    if (isPlanning) return "Planning";
    if (currentPlan) return "Ready";
    return "Idle";
  }, [currentPlan, error, isExecuting, isPlanning, worldState]);

  useEffect(() => {
    api.world().then(setWorldState).catch((err) => setError(err.message));
    const socket = connectSimulationSocket((event) => {
      setIsConnected(true);
      if (event.type === "world_update") {
        setWorldState(event.world);
        setIsExecuting(Boolean(event.world.execution.active));
        setActiveStepIndex(event.world.execution.step_index);
        return;
      }
      if (event.type?.startsWith("execution")) {
        setLogs((items) => [{ ...event, at: new Date().toLocaleTimeString() }, ...items].slice(0, 80));
      }
      if (event.type === "execution_completed" || event.type === "execution_failed") {
        setIsExecuting(false);
      }
    });
    socket.onopen = () => setIsConnected(true);
    socket.onclose = () => setIsConnected(false);
    return () => socket.close();
  }, []);

  async function handlePlan() {
    setError("");
    setIsPlanning(true);
    try {
      const data = await api.plan(commandText);
      if (!data.ok) {
        setError(data.error);
        setCurrentPlan(null);
        return;
      }
      setParsed(data.parsed);
      setCurrentPlan({ task_id: data.task_id, ...data.plan });
      setLogs((items) => [{ type: "plan_generated", message: "Plan generated", at: new Date().toLocaleTimeString() }, ...items]);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsPlanning(false);
    }
  }

  async function handleExecute() {
    if (!currentPlan?.task_id) return;
    setError("");
    setIsExecuting(true);
    try {
      const data = await api.execute(currentPlan.task_id);
      if (!data.ok) {
        setError(data.error);
        setIsExecuting(false);
      }
    } catch (err) {
      setError(err.message);
      setIsExecuting(false);
    }
  }

  async function handleReset() {
    setError("");
    await api.reset();
    setCurrentPlan(null);
    setParsed(null);
    const world = await api.world();
    setWorldState(world);
  }

  async function handleRandomize() {
    setError("");
    await api.randomize();
    setCurrentPlan(null);
    setParsed(null);
    const world = await api.world();
    setWorldState(world);
  }

  return (
    <div className="app-shell">
      <Header status={status} isConnected={isConnected} />
      <main className="workspace">
        <section className="camera-region">
          <CameraView cameraView={cameraView} setCameraView={setCameraView} />
        </section>
        <aside className="command-region">
          <CommandBox
            commandText={commandText}
            setCommandText={setCommandText}
            examples={examples}
            onPlan={handlePlan}
            onExecute={handleExecute}
            canExecute={Boolean(currentPlan?.task_id) && !isExecuting}
            isPlanning={isPlanning}
            isExecuting={isExecuting}
            error={error}
          />
          <PlanPanel parsed={parsed} plan={currentPlan} activeStepIndex={activeStepIndex} />
        </aside>
        <section className="path-region">
          <PathPreview worldState={worldState} path={currentPlan?.path_preview || []} activeStepIndex={activeStepIndex} />
        </section>
        <aside className="object-region">
          <ObjectPanel objects={worldState?.objects || []} robot={worldState?.robot} />
          <SimControls onReset={handleReset} onRandomize={handleRandomize} cameraView={cameraView} setCameraView={setCameraView} />
        </aside>
        <section className="log-region">
          <ExecutionLog logs={logs} />
        </section>
      </main>
    </div>
  );
}

