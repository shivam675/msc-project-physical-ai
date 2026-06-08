# Voice-to-Kinematics UR5 Demo

Polished local demo for controlling a simulated UR5-style tabletop robot with text commands. The backend uses FastAPI and PyBullet; the frontend uses Vite React.

## Features

- PyBullet tabletop world with deterministic colored objects
- Repo-owned simplified six-joint UR5-compatible URDF
- Ground-truth object perception abstraction
- Rule-based text command parser
- Primitive task planner with dotted end-effector path preview
- Smooth IK movement using `calculateInverseKinematics`
- Virtual grasping through fixed constraints for reliable demos
- MJPEG robot camera stream and WebSocket execution events

## Backend Setup

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

```powershell
curl http://localhost:8000/health
```

Camera stream:

```text
http://localhost:8000/api/camera/stream?view=main
```

Set `PYBULLET_GUI=1` before backend startup to open PyBullet GUI for debugging.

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

Text command flows through deterministic parsing, primitive planning, ground-truth scene lookup, waypoint generation, PyBullet IK, and smooth joint execution. Frontend displays camera, scene objects, parsed plan, path preview, and live execution logs.

Perception uses `GroundTruthPerceptionProvider` in v1. `VLMPerceptionProvider` exists as a future replacement point without changing planner/UI contracts.

## Known Limitations

- v1 uses PyBullet ground-truth object coordinates.
- v1 uses a simplified UR5-compatible URDF, not a production UR5 mesh package.
- v1 uses virtual grasping for reliability.
- Simulation only; not for direct real-robot deployment.
- No ROS, MoveIt, Gazebo, Isaac Sim, Unity, database, auth, voice, VLM, or LLM in v1.

## Tests

```powershell
cd backend
pytest
```

