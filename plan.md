# PLAN.md

# Voice-to-Kinematics Web App

## 1. Project Summary

Build a polished, lightweight web app where a user can control a simulated UR5 tabletop robot arm using natural language text commands.

The app must use:

- Frontend: React, preferably Vite
- Backend: FastAPI
- Simulation: PyBullet
- Robot: UR5 arm
- Control: PyBullet inverse kinematics using `calculateInverseKinematics`
- Perception in v1: PyBullet ground-truth object positions
- Perception later: replaceable VLM or camera-based perception module
- Input in v1: text command
- Input later: voice command
- UI style: fast, clean, polished demo app

The v1 goal is not to build a perfect robotics research platform. The goal is to build a reliable, impressive demo where users can enter commands like:

```text
Pick up the red block and place it on the blue cylinder.
Stack the green cube on the red cube.
Move the yellow block near the blue cylinder.
Clear the table.
Arrange all blocks in a row.
```

The app should show the robot camera feed, the parsed plan, object list, execution logs, and a simple animated dotted path showing the end-effector trajectory.

No ROS. No MoveIt. No heavy robotics stack. Keep it clean.

---

## 2. Product Direction

### 2.1 What the User Sees

The user opens the web app and sees:

1. A live PyBullet-rendered camera view of the tabletop scene.
2. A command input box.
3. A prominent `Plan` button.
4. A prominent `Execute` button.
5. A generated plan panel showing simple robot steps.
6. A dotted end-effector path preview.
7. A scene/object panel showing detected objects and positions.
8. A status/log panel showing execution progress.
9. Controls for reset, randomize scene, pause/resume, and camera view.

The app should feel like a robotics demo product, not a debug script with a UI glued on top.

### 2.2 What Happens Internally

The flow is:

```text
User command
  -> command parser
  -> structured task
  -> planner
  -> primitive action sequence
  -> ground-truth object lookup from PyBullet
  -> waypoint generation
  -> IK solving
  -> smooth joint execution
  -> scene update streamed to frontend
```

### 2.3 v1 Philosophy

Use ground-truth object positions from PyBullet for object detection.

Do not fake a VLM in v1. The code should be structured so that a VLM-based perception module can replace ground-truth perception later without changing the planner or UI contracts.

---

## 3. Mandatory Constraints

1. Use React and FastAPI.
2. Use PyBullet for simulation.
3. Use UR5 as the robot arm.
4. Do not use ROS, MoveIt, Gazebo, Isaac Sim, or Unity.
5. Text command first. Voice support should be designed as a future extension only.
6. Use PyBullet ground-truth positions in v1.
7. Show the generated plan before executing.
8. Show a simple dotted end-effector path preview.
9. Keep the app fast and lightweight.
10. Keep code modular enough that VLM perception and voice can be added later.
11. The robot should execute tasks smoothly, not jump instantly between poses.
12. Prioritize reliable demo behavior over physically perfect robotic manipulation.

---

## 4. Recommended Tech Stack

### 4.1 Backend

Use Python 3.10 or newer.

Required packages:

```txt
fastapi
uvicorn[standard]
pybullet
numpy
pydantic
opencv-python
pillow
python-multipart
```

Optional but useful:

```txt
pytest
ruff
black
```

### 4.2 Frontend

Use Vite React.

Required packages:

```txt
@vitejs/plugin-react
vite
react
react-dom
```

Optional lightweight packages:

```txt
lucide-react
zustand
```

Avoid heavy UI frameworks unless needed. Plain CSS or CSS modules are enough.

---

## 5. Repository Structure

Create the project with this structure:

```text
voice-to-kinematics/
  README.md
  PLAN.md
  .gitignore

  backend/
    requirements.txt
    main.py
    app/
      __init__.py
      config.py
      state.py

      api/
        __init__.py
        routes_health.py
        routes_sim.py
        routes_command.py
        routes_camera.py
        routes_ws.py

      schemas/
        __init__.py
        command.py
        world.py
        plan.py
        execution.py

      simulation/
        __init__.py
        pybullet_world.py
        robot_controller.py
        object_manager.py
        camera.py
        path_planner.py
        grasp_manager.py

      agents/
        __init__.py
        command_parser.py
        task_planner.py
        primitive_executor.py
        perception.py

      utils/
        __init__.py
        geometry.py
        logging.py

    assets/
      robots/
        ur5/
          ur5.urdf
          meshes/
      objects/

    tests/
      test_command_parser.py
      test_task_planner.py
      test_geometry.py

  frontend/
    package.json
    vite.config.js
    index.html
    src/
      main.jsx
      App.jsx
      api/
        client.js
        websocket.js
      components/
        Header.jsx
        CameraView.jsx
        CommandBox.jsx
        PlanPanel.jsx
        ObjectPanel.jsx
        ExecutionLog.jsx
        SimControls.jsx
        PathPreview.jsx
        StatusPill.jsx
      styles/
        globals.css
        layout.css
        components.css
      utils/
        tableProjection.js
```

---

## 6. Simulation Design

### 6.1 PyBullet Mode

Use PyBullet in `DIRECT` mode for the backend server. The frontend receives camera frames from the backend.

Do not open the PyBullet GUI by default.

Optional developer flag:

```bash
PYBULLET_GUI=1
```

If enabled, backend may start PyBullet GUI for debugging.

### 6.2 World Setup

The PyBullet world should contain:

- Ground plane
- Table
- UR5 robot mounted beside or on the table
- Simple gripper attached to UR5 end-effector
- Primitive objects:
  - red block
  - blue cylinder
  - green cube
  - yellow block
  - purple sphere
  - small tray or target area

The initial scene should be deterministic by default so demos are repeatable.

Also provide a `randomize_scene` endpoint that places objects randomly on the table with collision-safe spacing.

### 6.3 Units

Use meters.

Example table coordinate region:

```text
x: 0.35 to 0.85
y: -0.35 to 0.35
z: table_height + object_height / 2
```

The exact coordinates may need adjustment based on the UR5 base placement and reachable workspace.

### 6.4 Camera

Implement at least two camera views:

1. `main`: angled camera view showing robot and table
2. `top`: overhead table view for easier object/path understanding

The camera stream should be exposed through MJPEG or periodic JPEG frame fetch.

Preferred v1 option:

```text
GET /api/camera/stream?view=main
```

Return `multipart/x-mixed-replace` MJPEG stream.

Target camera FPS: 15 to 20 FPS.

Do not target 60 FPS. This is a web demo, not a Formula 1 onboard camera.

---

## 7. UR5 Robot Design

### 7.1 Robot Asset

Use a UR5 URDF located at:

```text
backend/assets/robots/ur5/ur5.urdf
```

The app should not depend on the user manually installing ROS packages.

If a complete UR5 asset is not present, add one directly to the repo or create a clearly documented minimal compatible UR5 asset.

Do not silently replace UR5 with KUKA or Panda. The user specifically requested UR5.

### 7.2 Gripper

Use a simple gripper model for v1.

Recommended approach:

- Visually show a simple two-finger gripper or small end-effector tool.
- For actual grasping, use a virtual fixed constraint when the gripper closes near an object.
- Release the constraint when the gripper opens.

This avoids unstable contact physics and makes the demo reliable.

### 7.3 End-Effector Link

The robot controller must identify the correct end-effector link index at startup.

Implement a debug utility that prints:

- joint names
- joint indices
- link names
- controllable joints
- end-effector link index

Store selected indices in config after verifying.

### 7.4 IK Control

Use:

```python
pybullet.calculateInverseKinematics(
    bodyUniqueId=robot_id,
    endEffectorLinkIndex=end_effector_link_index,
    targetPosition=[x, y, z],
    targetOrientation=target_quat,
)
```

Then command joints using:

```python
pybullet.setJointMotorControlArray(..., controlMode=pybullet.POSITION_CONTROL, ...)
```

Move smoothly by interpolating target poses or by stepping toward target joint positions over multiple simulation steps.

---

## 8. Object Model

Each scene object should have a stable ID and metadata.

Example object schema:

```json
{
  "id": "red_block",
  "label": "red block",
  "type": "box",
  "color": "red",
  "position": [0.55, -0.15, 0.66],
  "orientation": [0, 0, 0, 1],
  "size": [0.05, 0.05, 0.05],
  "graspable": true
}
```

The object manager should support:

- create default objects
- randomize objects
- get all objects
- get object by label/color/type
- get current pose
- update object metadata
- reset objects

---

## 9. Perception Module

Create a perception abstraction even though v1 uses ground truth.

File:

```text
backend/app/agents/perception.py
```

Interface:

```python
class PerceptionProvider:
    def get_scene_objects(self) -> list[SceneObject]:
        raise NotImplementedError

class GroundTruthPerceptionProvider(PerceptionProvider):
    def get_scene_objects(self) -> list[SceneObject]:
        # read from PyBullet object manager
```

Future placeholder:

```python
class VLMPerceptionProvider(PerceptionProvider):
    def get_scene_objects(self) -> list[SceneObject]:
        # future implementation
        raise NotImplementedError
```

The planner should use `PerceptionProvider`, not PyBullet directly.

---

## 10. Command Parser

### 10.1 v1 Parser Type

Use a deterministic rule-based parser in v1.

Do not require an LLM for v1. The app should work offline after installing dependencies.

The parser should convert natural language into structured tasks.

Example input:

```text
Pick up the red block and place it on the blue cylinder.
```

Example parsed output:

```json
{
  "intent": "stack",
  "source_object": "red_block",
  "target_object": "blue_cylinder",
  "raw_command": "Pick up the red block and place it on the blue cylinder.",
  "confidence": 0.96
}
```

### 10.2 Supported Intent Types

Mandatory v1 intents:

1. `pick`
2. `place`
3. `pick_and_place`
4. `stack`
5. `move_near`
6. `move_left_of`
7. `move_right_of`
8. `move_in_front_of`
9. `move_behind`
10. `clear_table`
11. `arrange_row`
12. `arrange_by_color`

The core demo must work well for:

- pick object
- place object on table position
- stack object A on object B
- move object A near object B

The extra intents can be implemented using the same primitive system.

### 10.3 Parser Examples

Support these commands:

```text
Pick up the red block.
Place the red block on the table.
Pick the red block and place it on the blue cylinder.
Stack the green cube on the red block.
Move the yellow block near the blue cylinder.
Move the red block to the left of the green cube.
Move the blue cylinder to the right of the yellow block.
Clear the table.
Arrange all blocks in a row.
Arrange objects by color.
Reset the scene.
Randomize the scene.
```

### 10.4 Ambiguity Handling

If the command is unclear, return a structured error.

Example:

```json
{
  "ok": false,
  "error": "I found multiple red objects. Please specify red block or red cylinder.",
  "suggestions": [
    "Pick up the red block",
    "Pick up the red cylinder"
  ]
}
```

Do not guess silently when multiple objects match.

---

## 11. Task Planner

The task planner converts parsed tasks into primitive steps.

File:

```text
backend/app/agents/task_planner.py
```

### 11.1 Primitive Actions

Supported primitive actions:

```text
move_home
open_gripper
close_gripper
move_above_object
move_to_grasp_pose
attach_object
lift_object
move_to_position
move_above_position
move_to_place_pose
detach_object
retreat
wait
```

### 11.2 Example Plan: Stack

Command:

```text
Stack the red block on the blue cylinder.
```

Plan:

```json
{
  "task_id": "task_001",
  "intent": "stack",
  "steps": [
    {"name": "open_gripper", "description": "Open the gripper"},
    {"name": "move_above_object", "object_id": "red_block", "description": "Move above the red block"},
    {"name": "move_to_grasp_pose", "object_id": "red_block", "description": "Move down to grasp the red block"},
    {"name": "close_gripper", "description": "Close the gripper"},
    {"name": "attach_object", "object_id": "red_block", "description": "Attach the red block to the gripper"},
    {"name": "lift_object", "object_id": "red_block", "description": "Lift the red block"},
    {"name": "move_above_object", "object_id": "blue_cylinder", "description": "Move above the blue cylinder"},
    {"name": "move_to_place_pose", "target_object_id": "blue_cylinder", "description": "Move to placement height"},
    {"name": "open_gripper", "description": "Open the gripper"},
    {"name": "detach_object", "object_id": "red_block", "description": "Release the red block"},
    {"name": "retreat", "description": "Move safely upward"}
  ],
  "path_preview": [
    [0.45, -0.10, 0.90],
    [0.45, -0.10, 0.72],
    [0.45, -0.10, 0.95],
    [0.62, 0.18, 0.95],
    [0.62, 0.18, 0.78],
    [0.62, 0.18, 0.95]
  ]
}
```

### 11.3 Placement Logic

For `stack`, calculate placement position as:

```text
target_x = target_object.x
target_y = target_object.y
target_z = target_object.top_z + source_object.height / 2 + small_margin
```

For `near`, calculate placement position as an offset from target:

```text
target_x = target_object.x + 0.10
target_y = target_object.y
target_z = table_top_z + source_object.height / 2
```

For `left_of`, `right_of`, `front_of`, and `behind`, use consistent table-coordinate offsets.

---

## 12. Primitive Executor

The primitive executor runs the plan step by step.

File:

```text
backend/app/agents/primitive_executor.py
```

It should:

1. Accept a generated plan.
2. Execute each primitive.
3. Emit progress events over WebSocket.
4. Update execution status.
5. Stop safely on errors.
6. Return final success/failure.

### 12.1 Execution Events

Emit events like:

```json
{
  "type": "execution_step_started",
  "task_id": "task_001",
  "step_index": 2,
  "step_name": "move_to_grasp_pose",
  "message": "Moving down to grasp the red block"
}
```

```json
{
  "type": "execution_step_completed",
  "task_id": "task_001",
  "step_index": 2,
  "step_name": "move_to_grasp_pose"
}
```

```json
{
  "type": "execution_completed",
  "task_id": "task_001",
  "success": true
}
```

### 12.2 Safety Checks

Before executing a plan:

- Confirm source object exists.
- Confirm target object exists if needed.
- Confirm target pose is inside reachable workspace.
- Confirm target pose is inside table bounds.
- Confirm object is graspable.
- Confirm robot is not already executing another task.

If a safety check fails, return a user-friendly error.

---

## 13. Grasping Strategy

For v1, implement virtual grasping.

### 13.1 Close Gripper

When `close_gripper` runs:

- Visually close gripper joints if the model supports it.
- Find the nearest graspable object within a threshold near the end-effector.
- Threshold example: 7 cm.

### 13.2 Attach Object

When `attach_object` runs:

- Create a fixed constraint between the robot end-effector and the object.
- Store the constraint ID.

### 13.3 Detach Object

When `detach_object` runs:

- Remove the fixed constraint.
- Let object settle for a few simulation steps.

This approach is intentionally practical. Physics-perfect gripper contact can be added later.

---

## 14. End-Effector Path Preview

The backend must include `path_preview` in each generated plan.

The frontend should draw this path as a dotted line in a top-down table map.

### 14.1 Backend Path Format

```json
{
  "path_preview": [
    {"x": 0.45, "y": -0.10, "z": 0.90, "label": "above red block"},
    {"x": 0.45, "y": -0.10, "z": 0.72, "label": "grasp red block"},
    {"x": 0.45, "y": -0.10, "z": 0.95, "label": "lift"},
    {"x": 0.62, "y": 0.18, "z": 0.95, "label": "above blue cylinder"},
    {"x": 0.62, "y": 0.18, "z": 0.78, "label": "place"},
    {"x": 0.62, "y": 0.18, "z": 0.95, "label": "retreat"}
  ]
}
```

### 14.2 Frontend Visualization

The frontend should render:

- Top-down table rectangle
- Object circles/squares with labels
- Dotted end-effector path
- Numbered waypoints
- Current active step highlighted during execution

Use SVG or Canvas.

Prefer SVG for v1 because it is simple and clean.

---

## 15. Backend API Design

### 15.1 Health

```http
GET /health
```

Response:

```json
{
  "ok": true,
  "service": "voice-to-kinematics-backend"
}
```

### 15.2 Get World State

```http
GET /api/world
```

Response:

```json
{
  "objects": [],
  "robot": {
    "status": "idle",
    "end_effector_position": [0.4, 0.0, 0.8],
    "holding_object_id": null
  },
  "execution": {
    "active": false,
    "task_id": null,
    "step_index": null
  }
}
```

### 15.3 Reset Simulation

```http
POST /api/sim/reset
```

Response:

```json
{
  "ok": true,
  "message": "Simulation reset"
}
```

### 15.4 Randomize Scene

```http
POST /api/sim/randomize
```

Response:

```json
{
  "ok": true,
  "message": "Scene randomized",
  "objects": []
}
```

### 15.5 Plan Command

```http
POST /api/command/plan
```

Request:

```json
{
  "command": "Pick up the red block and place it on the blue cylinder."
}
```

Response:

```json
{
  "ok": true,
  "task_id": "task_001",
  "parsed": {
    "intent": "stack",
    "source_object_id": "red_block",
    "target_object_id": "blue_cylinder"
  },
  "plan": {
    "steps": [],
    "path_preview": []
  }
}
```

### 15.6 Execute Plan

```http
POST /api/command/execute
```

Request:

```json
{
  "task_id": "task_001"
}
```

Response:

```json
{
  "ok": true,
  "message": "Execution started",
  "task_id": "task_001"
}
```

### 15.7 Plan and Execute Shortcut

```http
POST /api/command/run
```

Request:

```json
{
  "command": "Stack the red block on the blue cylinder."
}
```

Response:

```json
{
  "ok": true,
  "task_id": "task_001",
  "message": "Plan generated and execution started"
}
```

The UI should prefer the two-step flow: plan first, then execute.

### 15.8 Camera Stream

```http
GET /api/camera/stream?view=main
```

Return MJPEG stream.

### 15.9 WebSocket

```text
WS /ws/sim
```

Use for:

- execution events
- world updates
- active step updates
- robot status updates

---

## 16. Frontend Design

### 16.1 Layout

Use a clean dashboard layout.

Recommended structure:

```text
-------------------------------------------------
| Header: Voice-to-Kinematics UR5 Demo           |
-------------------------------------------------
| Camera View                    | Command Panel |
|                                | Plan Panel    |
|                                | Execute Btn   |
-------------------------------------------------
| Path Preview                   | Object Panel  |
-------------------------------------------------
| Execution Log                                  |
-------------------------------------------------
```

### 16.2 Core Components

#### `CameraView.jsx`

Responsibilities:

- Show MJPEG stream
- Allow camera selection: main/top
- Show connection status

#### `CommandBox.jsx`

Responsibilities:

- Text command input
- Example command chips
- Plan button
- Execute button
- Disable execute if no valid plan exists

Example chips:

```text
Stack red block on blue cylinder
Move yellow block near green cube
Arrange all blocks in a row
Clear the table
```

#### `PlanPanel.jsx`

Responsibilities:

- Show parsed intent
- Show source and target objects
- Show step-by-step plan
- Highlight active step during execution

#### `PathPreview.jsx`

Responsibilities:

- Draw table top-down map
- Draw objects
- Draw dotted path
- Draw numbered waypoints
- Highlight active waypoint

#### `ObjectPanel.jsx`

Responsibilities:

- Show object list
- Show color/type labels
- Show approximate coordinates
- Show whether object is graspable

#### `ExecutionLog.jsx`

Responsibilities:

- Show live execution events
- Keep newest logs visible
- Use friendly messages

#### `SimControls.jsx`

Responsibilities:

- Reset scene
- Randomize scene
- Pause/resume execution if implemented
- Return robot home

---

## 17. UI Style Guide

The app should look polished and minimal.

Style direction:

- Dark background or clean light theme. Choose one and keep it consistent.
- Use rounded cards.
- Use subtle borders.
- Use compact spacing.
- Avoid clutter.
- Use clear status labels: Idle, Planning, Executing, Done, Error.
- Use a prominent command input.
- Use smooth transitions where simple.

Suggested color mapping:

- Green: success/ready
- Blue: planning/info
- Yellow: executing/warning
- Red: error

Keep colors tasteful. No carnival dashboard.

---

## 18. State Management

Keep frontend state simple.

Track:

```js
{
  worldState,
  commandText,
  currentPlan,
  executionStatus,
  activeStepIndex,
  logs,
  cameraView,
  isConnected,
  isPlanning,
  isExecuting,
  error
}
```

Use React state or Zustand. Do not add Redux.

---

## 19. Backend Runtime Design

### 19.1 Simulation Thread

Run PyBullet in a background simulation loop.

Pseudo design:

```python
class SimulationState:
    world: PyBulletWorld
    current_plan: dict | None
    execution_status: str
    lock: threading.RLock
```

Use locks around simulation access because FastAPI requests and camera rendering may happen concurrently.

### 19.2 Simulation Loop

Target physics update:

```text
120 Hz simulation step internally
15 to 20 FPS camera stream externally
```

Do not block the server while executing long plans.

Task execution should run in a background task/thread and emit WebSocket events.

### 19.3 Error Handling

All API errors should return clean JSON.

Example:

```json
{
  "ok": false,
  "error": "The target object blue cylinder was not found.",
  "code": "OBJECT_NOT_FOUND"
}
```

---

## 20. Important Implementation Details

### 20.1 Table Bounds

Define table bounds in config:

```python
TABLE_X_MIN = 0.35
TABLE_X_MAX = 0.85
TABLE_Y_MIN = -0.35
TABLE_Y_MAX = 0.35
TABLE_Z = 0.65
```

Adjust based on the final UR5 placement.

### 20.2 Safe Heights

Use consistent heights:

```python
APPROACH_HEIGHT = 0.25
LIFT_HEIGHT = 0.25
PLACE_MARGIN = 0.015
GRASP_MARGIN = 0.005
```

For an object pose:

```python
above_pose.z = object_top_z + APPROACH_HEIGHT
grasp_pose.z = object_center_z + object_height / 2 + GRASP_MARGIN
```

### 20.3 Workspace Checks

Create a helper:

```python
def is_pose_reachable(position: tuple[float, float, float]) -> bool:
    ...
```

It can initially use simple bounding-box checks. Later, it can test IK quality.

### 20.4 IK Failure Detection

After solving IK and moving, check final end-effector distance from target.

If error exceeds threshold:

```text
threshold: 3 cm to 5 cm
```

Return a movement error.

### 20.5 Object Placement Collision

When randomizing scene, avoid overlapping objects.

Simple approach:

- sample candidate x/y
- check distance from existing objects
- require minimum spacing of 12 cm
- retry up to N times

---

## 21. Suggested Development Milestones

### Milestone 1: Backend Skeleton

Deliverables:

- FastAPI app starts
- Health endpoint works
- Basic project structure created
- CORS configured for React dev server
- Global app state initialized

Acceptance:

```bash
curl http://localhost:8000/health
```

returns successful JSON.

### Milestone 2: PyBullet World

Deliverables:

- PyBullet starts in DIRECT mode
- Plane and table load
- UR5 loads
- Objects spawn on table
- World reset works
- World state endpoint returns objects and robot status

Acceptance:

```bash
curl http://localhost:8000/api/world
```

returns object list and robot info.

### Milestone 3: Camera Stream

Deliverables:

- Backend renders camera frame
- MJPEG stream works
- Main and top views available

Acceptance:

Opening this in browser shows stream:

```text
http://localhost:8000/api/camera/stream?view=main
```

### Milestone 4: Robot Movement

Deliverables:

- Robot can move to a target pose
- IK works
- Motion is smooth
- Robot can return home
- End-effector position can be queried

Acceptance:

A test route or internal test moves the end-effector above the table and returns success.

### Milestone 5: Virtual Grasp

Deliverables:

- Gripper open/close functions exist
- Object attaches to end-effector when grasped
- Object releases correctly
- Pick and lift works reliably

Acceptance:

Robot picks up red block and lifts it without slipping.

### Milestone 6: Command Parser

Deliverables:

- Rule-based parser implemented
- Supports pick, place, stack, move-near, directional placement, clear table, arrange row
- Ambiguity errors handled cleanly
- Unit tests added

Acceptance:

Parser tests pass for all example commands.

### Milestone 7: Task Planner

Deliverables:

- Parsed commands convert to primitive plans
- Path preview generated
- Safety checks implemented
- Plan endpoint works

Acceptance:

`POST /api/command/plan` returns parsed task, step list, and path preview.

### Milestone 8: Plan Execution

Deliverables:

- Execute endpoint runs generated plan
- WebSocket emits execution events
- Status updates correctly
- Errors stop execution safely

Acceptance:

`Stack red block on blue cylinder` executes successfully from API.

### Milestone 9: React UI Skeleton

Deliverables:

- Vite React app runs
- App layout implemented
- API client created
- Camera stream visible
- Command input visible
- World state visible

Acceptance:

Frontend loads and shows live simulation camera.

### Milestone 10: Plan UI and Path Preview

Deliverables:

- Plan panel displays generated steps
- Path preview draws dotted trajectory
- Object map draws current objects
- Active step highlighting works

Acceptance:

Entering a command shows plan and dotted path before execution.

### Milestone 11: Full Demo Flow

Deliverables:

- User enters command
- App shows plan
- User clicks execute
- Robot performs task
- Logs update live
- Object states update
- UI remains responsive

Acceptance:

At least these commands work end to end:

```text
Pick up the red block.
Stack the red block on the blue cylinder.
Move the yellow block near the green cube.
Move the red block to the left of the blue cylinder.
Arrange all blocks in a row.
Clear the table.
```

### Milestone 12: Polish and Packaging

Deliverables:

- README setup instructions
- Clean UI styling
- Loading states
- Error states
- Example command chips
- No console spam
- Basic tests
- One-command backend start
- One-command frontend start

Acceptance:

A new developer can follow README and run the app locally.

---

## 22. Testing Requirements

### 22.1 Backend Unit Tests

Test:

- command parsing
- object matching
- task planning
- path preview generation
- table-bound checks
- placement pose calculation

### 22.2 Backend Integration Tests

Test:

- health endpoint
- world endpoint
- reset endpoint
- randomize endpoint
- plan endpoint

### 22.3 Manual Demo Tests

Run these manually before calling the project complete:

1. Reset scene.
2. Generate plan for stacking red block on blue cylinder.
3. Confirm plan is displayed correctly.
4. Confirm dotted path appears.
5. Execute plan.
6. Confirm robot moves smoothly.
7. Confirm red block ends on blue cylinder.
8. Randomize scene.
9. Repeat with move-near command.
10. Confirm frontend stays responsive.

---

## 23. README Requirements

The README must include:

1. Project overview
2. Screenshots placeholder section
3. Features
4. Backend setup
5. Frontend setup
6. How to run backend
7. How to run frontend
8. Example commands
9. Architecture explanation
10. Known limitations
11. Future roadmap

Example run commands:

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Windows backend:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

---

## 24. Future Extensions

Do not implement these in v1 unless everything else is complete.

### 24.1 Voice Input

Add voice command support using one of:

- Browser Web Speech API
- Local Whisper server
- Cloud speech-to-text provider

Flow:

```text
voice -> transcript -> existing command parser -> existing planner -> existing executor
```

The key point: voice should only replace text entry. It should not change the robot control architecture.

### 24.2 VLM Perception

Replace `GroundTruthPerceptionProvider` with `VLMPerceptionProvider`.

Possible flow:

```text
camera image -> VLM/object detector -> object labels and approximate positions -> planner
```

Because v1 planner already depends on the perception interface, this should not require rewriting the planner.

### 24.3 Better Gripper Physics

Replace virtual grasp constraints with physical gripper contact.

Only do this after v1 is stable.

### 24.4 More Robots

Later add:

- Franka Panda
- xArm
- custom tabletop arm

Use a robot adapter interface.

### 24.5 LLM Planner

Later add an LLM parser/planner adapter.

The LLM should output strict JSON matching the current task schema.

Never allow raw free-form LLM output to directly control robot motion.

---

## 25. Known Limitations to Document

Document these clearly:

1. v1 uses PyBullet ground-truth object coordinates.
2. v1 does not use real camera perception.
3. v1 does not use a real VLM.
4. v1 uses virtual grasping for reliability.
5. v1 is simulation only.
6. v1 is not intended for direct real-robot deployment.
7. UR5 reachability depends on final base/table configuration.

---

## 26. Definition of Done

The project is complete when:

1. Backend and frontend run locally.
2. PyBullet simulation runs from FastAPI backend.
3. UR5 appears in the scene.
4. Objects appear on a tabletop.
5. Camera stream is visible in React.
6. User can enter a text command.
7. Backend parses the command into structured task JSON.
8. Backend generates a primitive plan.
9. Frontend displays the generated plan.
10. Frontend displays a dotted end-effector path preview.
11. User can execute the plan.
12. Robot performs smooth pick/place/stack/move-near tasks.
13. Execution logs update live.
14. Reset and randomize scene work.
15. README explains how to run everything.
16. Core parser/planner tests exist.
17. No ROS or MoveIt dependency exists.

---

## 27. Implementation Notes for Codex Agent

When implementing, follow this order:

1. Create backend skeleton.
2. Make PyBullet world work.
3. Load UR5 and verify joint indices.
4. Render camera stream.
5. Implement robot IK movement.
6. Implement virtual grasp.
7. Implement parser.
8. Implement planner.
9. Implement executor.
10. Implement frontend.
11. Connect frontend to backend.
12. Polish UI.
13. Add tests and README.

Do not start with the frontend only. The hardest uncertainty is UR5 loading, IK, and grasp execution. Solve that first.

Do not over-engineer the agent system. Use deterministic rules in v1. The app can still feel agentic because it shows command parsing, planning, path preview, and execution progress.

Do not add a database in v1. Keep state in memory.

Do not add authentication in v1.

Do not add Docker unless the main app is already working.

Do not add voice until text command control is polished.

Do not add VLM perception until ground-truth perception is working end to end.

---

## 28. Final Expected Demo Script

The final demo should support this flow:

1. Open the web app.
2. See the UR5 robot, table, and objects.
3. Click example command: `Stack the red block on the blue cylinder`.
4. Click `Plan`.
5. See parsed task:

```text
Intent: stack
Source: red block
Target: blue cylinder
```

6. See generated steps:

```text
1. Open gripper
2. Move above red block
3. Move down to grasp
4. Close gripper
5. Lift red block
6. Move above blue cylinder
7. Place red block
8. Open gripper
9. Retreat
```

7. See a dotted path on the top-down table preview.
8. Click `Execute`.
9. Watch the UR5 perform the task smoothly.
10. See logs update step by step.
11. End with success message.

This should look like a real product prototype, not a university assignment held together with duct tape and prayers.
