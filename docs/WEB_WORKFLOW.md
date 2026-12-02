# Web workflow (multi-layer, English UI)

Run: `python3 -m abaqus_tool.web_server` → open `http://127.0.0.1:8000`

## Overview

```mermaid
flowchart LR
    U([User]) --> T1["Tab 1: Generate"]
    U --> T2["Tab 2: Read from Image (AI)"]
    U --> T3["Tab 3: Batch"]
    T2 -- "Load first case" --> T1
    T2 -- "Add all" --> T3
    T1 -- "Add to Batch" --> T3
    T1 --> S[("output/v2_single/")]
    T3 --> B[("output/v2_batch/‹case›/")]
    S --> Z[Download .ZIP]
    B --> Z
    S --> R["run_inp.bat / run_inp.sh"]
    B --> R
    R -- "Abaqus (Windows)" --> D[".dat result files"]
    D -- "CLI: ringcore_v2.py post" --> P["trimmed .dat, StrainEXP1.txt, profiles"]
```

## Tab 1 – Generate

```mermaid
flowchart TD
    A[Set D_in, D_out, R_max, dh, N layers] --> B[Pick material per layer + substrate]
    B --> C["POST /api/v2/generate"]
    C --> D{Valid? N ≤ 100, materials known}
    D -- No --> E[Show error]
    D -- Yes --> F["Mesh once → data_‹case›.inut"]
    F --> G["Loop steps → ringNN_Ajj.inp (or ringNN.inp)"]
    G --> H["run_inp.bat / .sh + generation_log.txt"]
    H --> P["GET /api/v2/preview<br/>đọc .inut + .inp → vẽ SVG (mặt cắt R-Z & 1/4 X-Y)"]
    P --> I[Show visual preview, file list, .inp text, ZIP]
```

## Tab 2 – Read from Image

```mermaid
flowchart TD
    A[Provider + API key] --> B[Upload / paste image]
    B --> C["POST /api/v2/vision-extract (sends known material names)"]
    C --> D["AI returns cases: layers top→bottom, materials, D_in/D_out, dh"]
    D --> E{Unknown material?}
    E -- Yes --> F[Warn: add it to the library]
    E -- No --> G[OK]
    F --> H{Use}
    G --> H
    H -- Load first --> I[Fill Tab 1 form]
    H -- Add all --> J[Append to Tab 3 list]
```

## Tab 3 – Batch

```mermaid
flowchart TD
    A[Case list: examples, Tab 1, Tab 2] --> B[Edit / delete rows]
    B --> C["POST /api/v2/batch"]
    C --> D["For each case: folder with .inut, .inp series, run scripts, log"]
    D --> E{Case failed?}
    E -- Yes --> F[Log FAILED, continue]
    E -- No --> G[Log SUCCESS]
    F --> H[generation_log.txt + ZIP]
    G --> H
```

## Files produced

| File | Made by | Where |
|---|---|---|
| `data_<case>.inut` (mesh + sets) | web / CLI | case folder |
| `ringNN_Ajj.inp` or `ringNN.inp` | web / CLI | case folder |
| `run_inp.bat`, `run_inp.sh` | web / CLI | case folder |
| `generation_log.txt` | web / CLI | case folder (batch: also root) |
| `.dat` (node/element results) | **Abaqus**, when the run scripts are executed | case folder |
| trimmed `.dat`, `StrainEXP1.txt`, `*_profile_x.txt` | CLI `scripts/ringcore_v2.py post` | chosen folder |

## API

| Endpoint | Purpose |
|---|---|
| `GET/POST /api/v2/materials` | list / add material (sorted A→Z) |
| `GET /api/v2/defaults` | example batch cases |
| `POST /api/v2/generate` | one case |
| `POST /api/v2/batch` | many cases |
| `POST /api/v2/vision-extract` | image → cases |
| `GET /api/v2/preview?subdir=v2_single&inp=<file>` | parse `.inut` + `.inp` → JSON for SVG visual preview |
| `GET /api/v2/download-zip?subdir=v2_single\|v2_batch` | ZIP |
