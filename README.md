# Voice-to-Kinematics UR5 Demo

Polished local demo for controlling a simulated UR5-style tabletop robot with text commands. The backend uses FastAPI for planning/settings; the frontend owns the live simulator with React, Three.js, and Rapier.

## Features

- Browser-native 3D tabletop simulator with deterministic colored objects
- Three.js/Rapier workcell with orbit, pan, zoom, and top/main camera views
- Ollama-backed command planner, default model `ministral-3:3b`
- In-memory Ollama settings with optional bearer token for remote endpoints
- Backend-side plan validation and stable `TaskPlan` schemas
- Cinematic UR5-style arm movement and reliable virtual grasp/release
- Dotted end-effector path preview, object panel, controls, and local execution logs

## Backend Setup

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8010
```

Health check:

```powershell
curl http://localhost:8010/health
```

Ollama default:

```text
http://localhost:11434
model: ministral-3:3b
```

The frontend settings panel can change endpoint/model. Bearer tokens are stored only in backend memory.

## Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

## Example Commands

- `Pick up the red block.`
- `Stack the red block on the blue cylinder.`
- `Move the yellow block near the green cube.`
- `Move the red block to the left of the blue cylinder.`
- `Arrange all blocks in a row.`
- `Clear the table.`

## Architecture

Text command plus the current frontend scene snapshot flows to the backend. The backend asks Ollama for strict JSON, validates primitives/objects/poses, and returns a `TaskPlan`. The frontend executes that plan locally in the Three/Rapier simulator with cinematic IK-style animation and virtual object attachment.

Legacy PyBullet modules remain in the repo for reference, but they are no longer the active simulator path.

## Known Limitations

- Current robot is a cinematic UR5-style browser model, not a production UR5 mesh package.
- Current grasping is virtual for reliability.
- Current motion is waypoint/IK-style execution, not collision-aware industrial motion planning.
- Ollama must be running and have the selected model available for planning.
- Simulation only; not for direct real-robot deployment.
- No ROS, MoveIt, Gazebo, Isaac Sim, Unity, database, auth, voice, or VLM in this slice.

## Tests

```powershell
cd backend
pytest
```
