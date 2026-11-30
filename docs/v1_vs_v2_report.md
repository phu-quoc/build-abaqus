# v1 vs v2 Overview (Lay‑person Summary)

## What was **v1**?
- **Single‑layer design** – the simulation handled only one material layer (e.g., a thin TiN film) on a single substrate.
- **One‑run workflow** – you generated a single mesh and an Abaqus input file.
- **Simple material handling** – the material was fixed in the code, no per‑layer overrides.

## What is **v2**?
- **Multi‑layer support** – you can now stack many material layers (TiN, Cu, Al, …) on top of the substrate.
- **Batch generation** – the tool automatically creates a series of input files, one for each layer configuration.
- **Per‑layer material overrides** – each layer can use a different material without editing code.
- **Same meshing engine** – the underlying mesher works the same way; it just repeats the process for every layer.

## Why does it matter?
- Researchers can explore many material stacks with a single command.
- No need to copy‑paste or manually edit the Abaqus `.inp` file for each layer.
- Saves time and reduces the chance of manual errors.

## How it works (high‑level flow)
```mermaid
flowchart TD
    A[Generate layer list] --> B[Create mesh for each layer]
    B --> C[Write .inp files]
    C --> D[Optional: run Abaqus]
    D --> E[Post‑process results]
```

## Visual comparison
```mermaid
flowchart TB
    subgraph v1[Single‑layer (v1)]
        direction TB
        L1[Thin film] --> S[Substrate]
    end
    subgraph v2[Multi‑layer (v2)]
        direction TB
        L1[Layer 1]
        L2[Layer 2]
        L3[Layer N]
        L1 --> L2 --> L3 --> S[Substrate]
    end
```

*The diagrams above show the structural difference: v1 has just one film, while v2 can stack many layers.*

---
*All commands and values shown can be changed via CLI options; the defaults are only suggestions.*
