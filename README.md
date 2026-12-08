# Web User Guide

The web app consists of **3 tabs** for generating Abaqus input file sets (`.inut`, `.inp`) for multi-layer ring-core models (Mode A).

## Quick Start

Requires **Python 3.9+** (no external packages needed):

```bash
git clone https://github.com/phu-quoc/build-abaqus.git
cd build-abaqus
python3 -m abaqus_tool.web_server
```

Open **http://127.0.0.1:8000** in your browser (use `--port 8123` to change the port).  
Run unit tests: `python3 -m unittest discover tests`

### Deploy to Render.com

1. On [Render](https://render.com), click **New + → Blueprint** (uses `render.yaml`) or **Web Service** and connect this GitHub repo.
2. Start Command: `python3 -m abaqus_tool.web_server --host 0.0.0.0 --port $PORT` (no Build Command needed; Health Check Path: `/healthz`).
3. Note: Render's free tier uses an ephemeral disk — download your `.ZIP` right after generating.

```mermaid
flowchart LR
    T1["1. Generate<br/>Single Model"] --> ZIP["Download .ZIP"]
    T2["2. Read from Image<br/>AI Extraction"] --> T1
    T2 --> T3["3. Batch<br/>Multiple Models"]
    T1 --> T3 --> ZIP
```

---

## 1. `Generate` Tab — Single Model & Material Management

1. Enter **Case ID**, **D_in** (2–5 µm), **D_out** (defaults automatically to `D_in + 2`), and **R_max**.
2. Enter **dh** (thickness per layer) and **N** (1–100 layers) → **t_film** is calculated automatically.
3. Select the **Substrate material** and the material for each layer (`Layer 01` = top layer). To quickly assign the same material to all layers, use **Set all layers**.
4. Select the **Series scheme**:
   - **Integral** (`ringNN_Ajj.inp`): all combinations of milling steps and load application (`N(N+1)/2` files).
   - **Incremental** (`ringNN.inp`): load always applied at Layer 1 (`N` files).
5. Click **Generate files** → inspect the interactive **3D (Three.js)** or **2D (SVG)** model preview on the right (switch between generated `.inp` steps to see groove depth, per-layer materials, and `*Dsload` pressure arrows; drag to rotate, scroll to zoom, adjust **Z-Scale**, or toggle **Wireframe**) → click **Download .ZIP** (or click **+ Add to Batch** to run together in Tab 3).

**Add / Edit Materials (Material library panel on the right):**
Enter `Name`, `E (GPa)`, and `ν` (0 → <0.5) → click **Save material**. The list automatically sorts A→Z and immediately updates all dropdown selectors.

---

## 2. `Read from Image (AI)` Tab — Extract Parameters from Image

1. Select the **AI provider** (Gemini / OpenAI) and enter your **API key**.
2. Upload an image or paste it (`Ctrl+V` / `Cmd+V`), and optionally add notes in the **Extra hint** field.
3. Click **Extract cases from image** → verify the values extracted by the AI.
4. Click **Load first case into form** (sends to Tab 1) or **+ Add all to Batch** (sends to Tab 3).

---

## 3. `Batch` Tab — Generate Multiple Models at Once

1. Add models from Tab 1 (**+ Add to Batch**) or Tab 2 (**+ Add all to Batch**).
2. Click **Edit** to send a case back to Tab 1 for editing, **Delete** to remove it, or **Reset to examples** to restore the 3 default sample cases.
3. Click **Generate all cases** → check the log (`SUCCESS` / `FAILED`) → click **Download .ZIP**.

---

## Quick Notes

- **`.ZIP` package contents:** `.inut` mesh file, `.inp` input files, execution scripts (`run_inp.bat`/`.sh`), and `generation_log.txt`.
- **No `.dat` files:** The web app only generates input files; `.dat` files are produced by Abaqus when you run the simulation on a machine with Abaqus installed.
- **Overwriting previous results:** Each new Generate run deletes previous results on the server — download your `.ZIP` before running the next generation.
- **`Unknown material` error:** Add the missing material in the **Material library** panel (Tab 1) and run again.