# Abaqus 3D Finite Element Modeling Configuration: Integral FIB-DIC Ring-Core Method

## 1. Overview & Modeling Strategy
* **Objective:** Simulate the incremental FIB ring-core milling process on a thin-film/substrate system to extract surface displacement fields and calculate integral calibration coefficients ($a_{ij}$, $b_{ij}$) or validate residual stress relaxation.
* **Reference Source:** N.M. Dang et al., *Measurement* 245 (2025) 116623.
* **Symmetry & Geometry Type:** Single-quarter 3D solid model (`1/4` axisymmetric-like quadrant in the $+X, +Y$ domain).
* **Consistent Unit System (Recommended for Abaqus):**
  * **Length:** $\mu\text{m}$ (micrometers)
  * **Force:** $\mu\text{N}$ (micronewtons)
  * **Stress / Modulus:** $\text{MPa}$ ($\mu\text{N}/\mu\text{m}^2$)

---

## 2. Parametric Geometry Configurations
Every simulation instance selects one combination from the parametric sweep matrix below. Because a **1/4 model** is constructed, sketch arcs using **radii** ($D/2$).

### 2.1. Core & Groove Diameter Configurations (4 Cases)
* **Rule:** $D_{out} = D_{in} + 2.0\ \mu\text{m}$ (constant groove width of $1.0\ \mu\text{m}$).

| Config ID | $D_{in}$ ($\mu\text{m}$) | $D_{out}$ ($\mu\text{m}$) | Sketch Inner Radius $R_{in} = D_{in}/2$ ($\mu\text{m}$) | Sketch Outer Radius $R_{out} = D_{out}/2$ ($\mu\text{m}$) | Analysis Radius $60\%$ ($r_{0,60\%} = 0.3 D_{in}$) ($\mu\text{m}$) | Analysis Radius $80\%$ ($r_{0,80\%} = 0.4 D_{in}$) ($\mu\text{m}$) | Valid Film Thicknesses ($t_{film}$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`Din2_Dout4`** | 2.0 | 4.0 | **1.0** | **2.0** | 0.6 | 0.8 | `250 nm`, `500 nm` *(Avoid `750 nm`: $t_{film}/D_{in} = 0.375 > 0.3$)* |
| **`Din3_Dout5`** | 3.0 | 5.0 | **1.5** | **2.5** | 0.9 | 1.2 | `250 nm`, `500 nm`, `750 nm` |
| **`Din4_Dout6`** | 4.0 | 6.0 | **2.0** | **3.0** | 1.2 | 1.6 | `250 nm`, `500 nm`, `750 nm` |
| **`Din5_Dout7`** | 5.0 | 7.0 | **2.5** | **3.5** | 1.5 | 2.0 | `250 nm`, `500 nm`, `750 nm` |

### 2.2. Thin Film Thickness & Depth Partitioning (3 Cases)
* **Incremental Step Depth ($dh$):** `0.05 µm` (`50 nm`) per layer.
* **Stability Criterion:** Maintain $0 \le \frac{t_{film}}{D_{in}} \le 0.3$.

| Film Thickness ID | $t_{film}$ ($\text{nm}$) | $t_{film}$ ($\mu\text{m}$) | Number of Film Depth Layers ($N$) | Validation Simulation Total Steps ($N + 1$) |
| :--- | :---: | :---: | :---: | :---: |
| **`T250`** | 250 | 0.25 | 5 | 6 (1 initial load step + 5 removal steps) |
| **`T500`** | 500 | 0.50 | 10 | 11 (1 initial load step + 10 removal steps) |
| **`T750`** | 750 | 0.75 | 15 | 16 (1 initial load step + 15 removal steps) |

### 2.3. Overall Domain Dimensions (Far-Field Boundaries)
* Set the outer square block width ($L_{block}$) and substrate thickness ($t_{subs}$) sufficiently large (e.g., $L_{block} \ge 5 \times R_{out}$ and $t_{subs} \ge 10 \times t_{film}$, such as $L_{block} = 20\ \mu\text{m}$, $t_{subs} = 10\ \mu\text{m}$) so fixed boundary conditions do not constrain core relaxation.

---

## 3. Material Properties (Linear Elastic, Isotropic)

| Layer | Material | Young's Modulus $E$ ($\text{GPa}$) | Young's Modulus $E$ ($\text{MPa}$) | Poisson's Ratio ($\nu$) |
| :--- | :--- | :---: | :---: | :---: |
| **Thin Film** | Titanium Nitride (`TiN`) | 550 | `550000.0` | `0.20` |
| **Substrate** | Silicon (`Si`) | 165 | `165000.0` | `0.22` |

---

## 4. Mesh Specifications
* **Element Type:** `C3D8R` (8-node linear brick, reduced integration with hourglass control).
* **Meshing Technique:** Structured / Hex-dominated fine-mapped mesh.
* **In-Plane Mesh Size (Core & Analysis Region):** `0.05 µm` (`50 nm`), gradually biased/coarsened toward the outer far-field boundaries.
* **Through-Thickness Mesh Size (Film Region):** Exactly `0.05 µm` (`50 nm`) per element layer to match $dh = 50\text{ nm}$.

---

## 5. Boundary Conditions (Quarter-Model Symmetry)
Referencing the surface numbering in Fig. 3a of the paper:
1. **Symmetry Plane $X = 0$ (Surface 1):** Constrain normal displacement (`U1 = 0` or `XSYMM`).
2. **Symmetry Plane $Y = 0$ (Surface 2):** Constrain normal displacement (`U2 = 0` or `YSYMM`).
3. **Far-Field Outer Side Faces ($X = L_{block}$, $Y = L_{block}$) & Bottom Substrate Face ($Z = -t_{subs}$) (Surfaces 4 & 5):** Encastre / Fully fixed (`U1 = U2 = U3 = 0`).

---

## 6. Loading & Step Execution Modes

### Mode A: Calibration Coefficient Determination ($a_{ij}$ and $b_{ij}$)
For a groove milled to depth step $i$ ($H_i = i \cdot dh$) and unit stress applied at layer $j$ ($h_j = j \cdot dh$, where $j \le i$), remove groove elements down to depth $H_i$ and apply equal and opposite tractions on the **inner groove wall ($r = R_{in}$)** and **outer groove wall ($r = R_{out}$)** within layer $j$:
1. **Equibiaxial Load Case (for $a_{ij}$):**
   * Uniform normal stress: $\sigma_n = \sigma_0$ (e.g., $\sigma_0 = 1\text{ MPa}$ or $100\text{ MPa}$) acting radially outward on the inner core wall and radially inward on the outer wall.
   * Coefficient formula:
     $$a = -\frac{E_{film}}{1 + \nu_{film}} \frac{2(r_{xx} - r_0)}{r_0 \sigma_0}$$
2. **Pure Shear Load Case (for $b_{ij}$):**
   * Normal stress traction: $\sigma_n(\beta) = -\sigma_0 \cos(2\beta)$
   * Shear (tangential) stress traction: $\tau(\beta) = -\sigma_0 \sin(2\beta)$
   * *(where $\beta = \arctan(Y/X)$ is the polar angle from the X-axis).*
   * Coefficient formula:
     $$b = -E_{film} \frac{(r_{xx} - r_0) - (r_{yy} - r_0)}{r_0 \sigma_0}$$

### Mode B: External / Initial Residual Stress Validation
1. **Step 1 (Initial Stress Equilibrium):** Apply uniform biaxial residual stress to the thin film:
   * $\sigma_{xx} = -100\text{ MPa}$, $\sigma_{yy} = -50\text{ MPa}$, $\tau_{xy} = 0\text{ MPa}$ ($\beta = 0^\circ$).
2. **Steps $2 \dots (N+1)$ (Incremental Milling):** Sequentially deactivate (`*MODEL CHANGE, REMOVE`) annular groove element sets layer-by-layer ($dh = 0.05\ \mu\text{m}$ per step) until reaching the film-substrate interface.

---

## 7. Output Extraction Rules
* **Target Nodes:** Top surface of the central pillar ($Z = 0$) along the $0^\circ$ ($X$-axis), $45^\circ$, and $90^\circ$ ($Y$-axis) paths at radial distance $r_0$ (`60%` or `80%` of $R_{in}$).
* **Variables to Extract:** Spatial displacements `U1` ($u_x$) and `U2` ($u_y$) to compute radial relaxed strains $\epsilon_1$ ($0^\circ$), $\epsilon_2$ ($45^\circ$), and $\epsilon_3$ ($90^\circ$).