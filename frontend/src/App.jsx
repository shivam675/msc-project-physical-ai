import { useEffect, useMemo, useRef, useState } from "react";

import { api } from "./api/client.js";
import { connectSimulationSocket } from "./api/websocket.js";
import { CommandBox } from "./components/CommandBox.jsx";
import { ExecutionLog } from "./components/ExecutionLog.jsx";
import { Header } from "./components/Header.jsx";
import { ObjectPanel } from "./components/ObjectPanel.jsx";
import { PathPreview } from "./components/PathPreview.jsx";
import { PlanPanel } from "./components/PlanPanel.jsx";
import { RobotScene } from "./components/RobotScene.jsx";
import { SimControls } from "./components/SimControls.jsx";
import { homeEndEffector } from "./utils/sceneState.js";

const examples = [
  "Stack the red block on the blue cylinder",
  "Move the yellow block near the green cube",
  "Move the red block to the left of the blue cylinder",
  "Arrange all blocks in a row",
  "Clear the table",
];

const defaultCinematicLights = {
  key: true,
  rim: true,
  fill: true,
  glow: true,
};

export default function App() {
  const [worldState, setWorldState] = useState(null);
  const [objects, setObjects] = useState([]);
  const [selectedObjectId, setSelectedObjectId] = useState(null);
  const [commandText, setCommandText] = useState(examples[0]);
  const [currentPlan, setCurrentPlan] = useState(null);
  const [parsed, setParsed] = useState(null);
  const [activeStepIndex, setActiveStepIndex] = useState(null);
  const [logs, setLogs] = useState([]);
  const [cameraView, setCameraView] = useState("main");
  const [cinematicLights, setCinematicLights] = useState(defaultCinematicLights);
  const [ikDebugEnabled, setIkDebugEnabled] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [isPlanning, setIsPlanning] = useState(false);
  const [isExecuting, setIsExecuting] = useState(false);
  const [error, setError] = useState("");
  const objectsRef = useRef([]);

  const robot = worldState?.robot;
  const execution = worldState?.execution;
  const status = useMemo(() => {
    if (error || worldState?.last_error) return "Error";
    if (isExecuting || execution?.active) return "Executing";
    if (isPlanning) return "Planning";
    if (currentPlan) return "Ready";
    return "Idle";
  }, [currentPlan, error, execution?.active, isExecuting, isPlanning, worldState?.last_error]);

  useEffect(() => {
    api.world()
      .then((world) => applyWorldState(world))
      .catch((err) => setError(err.message));

    const socket = connectSimulationSocket((event) => {
      setIsConnected(true);
      if (event.type === "world_update") {
        applyWorldState(event.world);
        return;
      }
      if (event.type?.startsWith("execution") || event.type?.startsWith("sim") || event.type === "scene_randomized") {
        addLog(event.type, event.message || event.step_name, event.task_id, event.step_index);
      }
      if (event.type === "execution_failed") {
        setError(event.message || "Execution failed.");
        setIsExecuting(false);
      }
      if (event.type === "execution_completed") {
        setIsExecuting(false);
      }
    });
    socket.onopen = () => setIsConnected(true);
    socket.onclose = () => setIsConnected(false);
    return () => socket.close();
  }, []);

  function applyWorldState(world) {
    setWorldState(world);
    setObjectsSynced(world.objects || []);
    setActiveStepIndex(world.execution?.step_index ?? null);
    setIsExecuting(Boolean(world.execution?.active));
    if (world.last_error) {
      setError(world.last_error);
    }
  }

  async function handlePlan() {
    setError("");
    setIsPlanning(true);
    try {
      const data = await api.plan(commandText, objectsRef.current, currentRobotState());
      if (!data.ok) {
        setError(data.error);
        setCurrentPlan(null);
        return;
      }
      setParsed(data.parsed);
      setCurrentPlan({ task_id: data.task_id, ...data.plan });
      addLog("plan_generated", "Plan generated", data.task_id);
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
    applyWorldState(world);
  }

  async function handleRandomize() {
    setError("");
    await api.randomize();
    setCurrentPlan(null);
    setParsed(null);
    const world = await api.world();
    applyWorldState(world);
  }

  function addLog(type, message, taskId = currentPlan?.task_id, stepIndex = null) {
    setLogs((items) => [{ type, message, task_id: taskId, step_index: stepIndex, at: new Date().toLocaleTimeString() }, ...items].slice(0, 80));
  }

  function setObjectsSynced(nextObjects) {
    objectsRef.current = nextObjects;
    setObjects(nextObjects);
  }

  function currentRobotState() {
    return robot || {
      status: isExecuting ? "executing" : "idle",
      end_effector_position: homeEndEffector,
      holding_object_id: null,
    };
  }

  function toggleCinematicLight(lightId) {
    setCinematicLights((lights) => ({
      ...lights,
      [lightId]: !lights[lightId],
    }));
  }

  return (
    <div className="app-shell">
      <Header status={status} isConnected={isConnected} />
      <main className="workspace">
        <section className="sim-region">
          <section className="camera-region">
            <div className="panel scene-panel">
              <div className="panel-header">
                <div className="title-row">
                  <h2>PyBullet-Truth Simulator</h2>
                </div>
                <div className="segmented" aria-label="Camera view">
                  <button className={cameraView === "main" ? "active" : ""} onClick={() => setCameraView("main")}>Main</button>
                  <button className={cameraView === "top" ? "active" : ""} onClick={() => setCameraView("top")}>Top</button>
                </div>
              </div>
              <RobotScene
                objects={objects}
                plan={currentPlan}
                activeStepIndex={activeStepIndex}
                endEffector={robot?.end_effector_position || homeEndEffector}
                gripperOpen={robot?.gripper_open ?? true}
                jointPositions={robot?.joint_positions || {}}
                selectedObjectId={selectedObjectId}
                onSelectObject={setSelectedObjectId}
                cameraView={cameraView}
                onCameraView={setCameraView}
                cinematicLights={cinematicLights}
                debugEnabled={ikDebugEnabled}
                debugState={worldState}
              />
            </div>
          </section>
          <section className="path-region">
            <PathPreview worldState={worldState} path={currentPlan?.path_preview || []} activeStepIndex={activeStepIndex} />
          </section>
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
        <aside className="object-region">
          <ObjectPanel objects={objects} robot={robot} />
          <SimControls
            onReset={handleReset}
            onRandomize={handleRandomize}
            cameraView={cameraView}
            setCameraView={setCameraView}
            cinematicLights={cinematicLights}
            onToggleLight={toggleCinematicLight}
            ikDebugEnabled={ikDebugEnabled}
            onToggleIkDebug={() => setIkDebugEnabled((enabled) => !enabled)}
          />
        </aside>
        <section className="log-region">
          <ExecutionLog logs={logs} />
        </section>
      </main>
    </div>
  );
}
