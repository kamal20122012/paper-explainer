# Analysis: Manifold-Aware Score-Based Generative Modeling of the 2D XY Model

Paper: "Capturing the Topological Phase Transition and Thermodynamics of the 2D XY Model via Manifold-Aware Score-Based Generative Modeling", Pratyush Jha (single author, Bengaluru), arXiv:2602.07548v1 [cond-mat.stat-mech], dated February 10, 2026 (arXiv stamp 7 Feb 2026). 16 pages, preprint.

Page numbers below are PDF page numbers (p. N), matching `paper/pages/pNN.png`.

---

## 1. One-sentence contribution

Teach an AI to invent snapshots of a grid of compass needles (the XY model) by running the "add noise, then rewind" recipe **on the circle where each needle angle actually lives**, instead of in flat space, and show that the invented snapshots reproduce the real physics (energy, heat capacity, stiffness, the vortex-unbinding transition), not just the look.

Verbatim (p. 1, abstract): "we demonstrate that training on the Euclidean space compromises the model's ability to learn the target distribution as it prioritizes to learn the manifold constraints. We address this limitation by proposing the use of Manifold-Aware Score-Based Generative Modeling framework applied to the 64×64 2D XY model (a 4096-dimensional torus)."

## 2. The pain before

- For physics, looking right is not enough. Verbatim (p. 1): "unlike computer vision tasks where visual fidelity suffices, physical systems require the rigorous reproduction of higher-order statistical moments and thermodynamic quantities."
- p. 1: "A generative model for spin systems must accurately capture not only the mean energy (first moment) but also quantities relying on higher-order moments such as the specific heat capacity."
- p. 2: prior work either used "data-specific architectural modifications that defeat the purpose of developing a generalized approach", or "explicitly modifying the loss function to match second-moment quantities" which "often compromise on this generalizability."
- p. 2: standard score-based models are "inherently on the Euclidean embedding space"; Ref. [13] showed "training on the Euclidean embedding space forces the model to prioritize learning the manifold constraint itself, compromising its ability to accurately learn the target distribution within the manifold."
- **Specific visible failure (Fig. 2, p. 7):** the flat-space ("Manifold-Agnostic") DDPM gets the specific heat badly wrong at low temperature. Text, p. 7: "the Manifold-Agnostic DDPM produces highly incorrect heat capacity values, particularly at lower temperatures (T < 1.0), where it fails to capture the correct energy variance." Read off Fig. 2 (approximate, from the plot, not printed numbers): DDPM Cv is about 5.9 at T = 0.3 and peaks near 8.8 at T = 0.8; the Monte Carlo truth is about 0.5 to 0.8 in that range, peaking near 1.5 around T ≈ 1.0–1.05. So roughly ten times too high at T = 0.8 (our reading of the plot).
- Nuance (Fig. 4, p. 8, legend): the same flat-space DDPM gets the stiffness (helicity modulus) crossing fairly close: legend "Monte Carlo (Ground Truth) [Tc ≈ 0.917]", "MALA [Tc ≈ 0.903]", "Manifold Agnostic DDPM [Tc ≈ 0.887]" (64×64 lattice). The paper says (p. 8): "This confirms that both the approaches exhibit tendency to correctly learn the global topological constraints of the system." So the flat model is roughly right on a first-look quantity and badly wrong on the second-moment one: "looks right, physics wrong."

## 3. The key insight

Each spin is an angle; an angle lives on a circle; all 4096 angles together live on a torus (p. 5: "The manifold for an L×L lattice is T^{L²} = S¹ × · · · × S¹, rather than Euclidean space R^N"). If you do diffusion in flat space, the noise knocks points off the circle, and near zero noise the learned "uphill arrow" (score) is dominated by a huge component pointing back onto the circle, which grows like 1/σ (p. 4, p. 6–7). The network spends its capacity on that geometry instead of the physics (p. 7: "This forces the neural network to expend the majority of its capacity learning the geometry of the manifold (i.e., satisfying the constraint x ∈ M) rather than the distribution on the manifold."). Doing the noise and the arrows on the circle itself removes that component: "The score vector lies entirely within the tangent space TxM, eliminating the need for an orthogonal component" (p. 7), and the score "remains O(1) and bounded" (p. 7).

## 4. But → therefore chain

1. **But** generating physics samples needs correct higher moments, not just looks → **therefore** use score-based models (stable, principled; p. 2) and judge them by thermodynamics.
2. **But** standard score models work in flat (Euclidean) space and angles live on circles → flat noise pushes samples off the circle (p. 5: "the use of Gaussian noise is geometrically ill-defined as it pushes the samples off the manifold") and the score explodes like 1/σ (Fig. 1a, p. 7) → **therefore** add noise with a Wrapped Normal distribution on the circle (Eq. 9, p. 5) and train with denoising score matching adapted to periodic coordinates (Eq. 12, p. 5).
3. **But** a network fed raw angle numbers doesn't know 0 and 2π are the same → **therefore** feed each angle as (sin θ, cos θ) (p. 5, "Input Representation").
4. **But** standard convolutions pad edges with zeros, creating fake walls, while the lattice wraps around → **therefore** circular padding (p. 5).
5. **But** the energy doesn't change if every needle is rotated by the same amount → **therefore** random global rotation augmentation, φ ~ Uniform[0, 2π) (Eq. 11, p. 5).
6. **But** the physics depends on temperature → **therefore** condition the network on T as well as the noise level: sθ(x, t, T) (p. 4).
7. **But** the deterministic ODE sampler has discretization error that spoils second-moment quantities like heat capacity (p. 6; Fig. 10, p. 13) → **therefore** polish with MALA (Metropolis-Adjusted Langevin), using the learned score (p. 6).
8. **But** MALA's accept/reject step needs probability ratios, and the network only gives the score → **therefore** integrate the score along the geodesic path on the torus between the two states (p. 6, "Implementation Details").
9. **But** the model's score is less accurate at low temperatures → **therefore** use the T = 1.0 conditioned score scaled by T_model/T_lattice at the lowest noise level, only for the MALA step (p. 6, p. 9–10, Fig. 6).

Nine but→therefore steps; the video uses 1, 2, 3+4+5+6 (one "build" scene), 7, 8 lightly, 9 lightly.

## 5. The evidence (exact numbers, with pages)

Headline (at most 3 in the video):

- **BKT temperature by finite-size scaling (Fig. 9, p. 12; text p. 12):** "The extrapolation to the thermodynamic limit (L → ∞) yields a critical temperature of TBKT ≈ 0.893 for the MALA-corrected samples, and TBKT ≈ 0.871 for the ODE sampler without MALA. The critical temperature from our Monte Carlo dataset is TBKT ≈ 0.902." Fig. 9 legend: "Fit: TBKT = 0.902" (Monte Carlo), "Fit: TBKT = 0.871" (ODE RK3), "Fit: TBKT = 0.893" (ODE + MALA).
- **Scale:** 64 × 64 lattice = "a 4096-dimensional torus" (p. 1, p. 2).
- **Zero-shot to unseen sizes (p. 10, p. 12):** "we used the trained score network to directly sample configurations for a range of unobserved lattice sizes L ∈ {8, 16, 24, 32, 48} without any re-training or fine-tuning." p. 12: "Our generative model was trained solely on lattice configurations of size L = 64."

Supporting:

- **Score norm (Fig. 1, p. 7):** (a) DDPM score magnitude "explodes as O(1/σ) as σ → 0"; (b) manifold-aware "remains O(1) and bounded". Read-off (approximate): DDPM curve rises to about 4800 near σ ≈ 0 (x-axis noise scale 1.0 → 0); manifold-aware rises smoothly to about 115 at σ → 0 (x-axis 3.0 → 0). The panels have different x and y ranges; the manifold-aware curve does grow as noise shrinks, it just stays bounded.
- **Specific heat (Fig. 2, p. 7):** manifold-aware (ODE + MALA) "accurately tracks the ground truth across the entire temperature range"; flat DDPM "highly incorrect ... particularly at lower temperatures (T < 1.0)". Caption: "The Manifold-Agnostic model (light blue) increases significantly at low temperatures."
- **Helicity modulus at L = 64 (Fig. 4, p. 8, legend):** Monte Carlo Tc ≈ 0.917, MALA Tc ≈ 0.903, flat DDPM Tc ≈ 0.887. Caption: "The Manifold-Agnostic model (light blue) shows a lower critical temperature estimate."
- **Universal jump (Eq. 16, p. 10):** Υ(T_BKT) = (2/π) T_BKT. Tc is read where the Υ(T) curve crosses the line 2T/π (p. 3, p. 10).
- **White-box score check (Fig. 6, p. 9–10):** fixed 64×64 lattice at T_lattice = 0.1, rotate a central spin 0 → 2π, compare predicted score (solid) to theory (dashed). Central spin (red) and nearest neighbour (blue) follow sinusoids; "Green (Next-Nearest) & Orange (Distant): These lines remain flat. This is a critical validation that the model has correctly learned that the interactions do not extend beyond immediate neighbors in the XY model, even though it was never explicitly constrained to be local." (p. 9). With T_model = 1.0 and scaling by T_model/T_lattice the fit is "better and more robust" than T_model = 0.1 (p. 9). Read-off: curves span roughly ±40.
- **Fig. 5 (p. 9):** flat DDPM "is unable to accurately capture the amplitude and form of the Hamiltonian" and "fails to correctly understand that the dataset exhibits only the nearest-neighbor interactions" (p. 8–9).
- **Vortices (Fig. 3, p. 8; Fig. 7, p. 11):** Fig. 3 at T = 0.8 "bound vortex-antivortex pairs", T = 1.3 "free vortices"; p. 8: "the model has successfully learned the underlying physics of vortex-antivortex unbinding, though not completely accurately." Fig. 7 (ODE + MALA) at T = 0.895 bound pairs, T = 1.0 unbinding; red = vortex (+2π), blue = anti-vortex (−2π).
- **Heat capacity across sizes (Fig. 10, p. 13):** ODE + MALA (50 steps) closer to Monte Carlo; ODE RK3 alone deviates especially at low T, and "at larger lattice sizes (e.g., L = 32 and above) near the peak" (p. 12).
- **Energy per site (Fig. 11, p. 13):** "faithfully reproduces the energy curve across all lattice sizes and temperatures" (p. 12).
- **Magnetic susceptibility (Fig. 12, p. 14):** ODE + MALA "demonstrates remarkable agreement with the Monte Carlo ground truth compared to the ODE solver (RK3)" (p. 14).

Method facts (for on-screen labels):
- Hamiltonian H = −J Σ⟨i,j⟩ cos(θi − θj), nearest neighbours, J = 1 (Eq. 1, p. 2). Boltzmann p = (1/Z) e^{−βH}, β = 1/(kB T) (p. 2). kB = 1 (p. 3).
- Specific heat Cv = Var(E)/(N T²) (Eq. 4, p. 3).
- Score sθ(x) ≈ ∇x log p(x); Z drops out because its gradient is zero (Eq. 7, p. 4).
- Theoretical XY score s(x, T) = −(1/T) ∇E(x) (p. 9).
- Noise: geometric sequence, N = 147 levels, σmin = 0.01 to σmax = 3.0, Wrapped Normal (p. 5).
- Loss: DSM with λ(σ) ∝ σ² (Eq. 12, p. 5).
- Architecture: U-Net (inspired by [8]), circular padding, input (sin θ, cos θ) two channels, one-channel score output; EMA 0.9999 (p. 5).
- Data: Metropolis Monte Carlo, 64 × 64, temperatures 0.1 to 1.9 in steps of 0.01, "1500 lattice configurations, each for 190 temperature values", oversampled in the ordered phase and transition region (p. 5). (See ambiguities.)
- Sampling: Probability-Flow ODE (VE SDE, Eq. 13), third-order Runge-Kutta (p. 6); then MALA: proposal x̃ = x + ε∇log p(x) + √(2ε) z with wrapped Gaussian z, ε = ε0 T (Eq. 14, p. 6); accept with α = min(1, ...) (Eq. 15); log-p difference by integrating the score along the torus geodesic; "We typically run this polishing procedure for N = 50 steps." (p. 6). Score scaled by 1/T from a T = 1.0 baseline (p. 6).

## 6. What it opened up

- Paper's claims (p. 14): "a blueprint for modeling more complex continuous symmetries"; extensions to "skyrmions", "long-range ordering", and "discrete systems (like the Ising model)".
- General lesson: generative models for physics should respect the geometry of the variables (p. 4; Riemannian score models [12]). Paper's framing (p. 4): "manifold-aware training is intrinsically sufficient to achieve high accuracy estimation of these second-moment quantities directly from the generated samples, without the need for an auxiliary regularization."
- (context) The BKT transition earned Kosterlitz and Thouless (with Haldane) the 2016 Nobel Prize in Physics. Not from the paper.

## 7. Running-example candidates (ranked)

1. **WINNER: an 8 × 8 grid of compass needles with one bound vortex–antivortex pair, plus a featured neighbour pair A (350°) and B (10°).** L = 8 is one of the paper's own zero-shot test sizes (p. 10). Small enough to show every needle. Carries: the hook (right physics?), the XY model (bond energy; 350 vs 10 wrap-around), temperature (cold vs hot grid), vortices (walk around one square), measurements (energy, jiggle gauge), the flat-vs-circle mechanism (zoom into needle A's tip), the torus (A and B's two angles → donut), the sampler (rewind 64 needles), and the white-box check (twist A; watch B, a next-nearest and a distant needle).
2. **A single needle on its circle.** Best for the key insight (off-circle noise, 1/σ arrow) but can't carry vortices or thermodynamics. Used as a zoom-in on needle A.
3. **Two neighbouring needles (one bond).** Shows −cos(Δθ) and the two-angle torus, but no vortices or transition. Folded into the winner as the A–B pair.

## 8. Figures by page

| Fig. | Page | File | Shows | Use |
|---|---|---|---|---|
| 1a, 1b | 7 | figures/p07_0.png, p07_1.png | Score norm vs noise: flat DDPM explodes (red), manifold-aware bounded (blue) | Show directly, side by side. |
| 2 | 7 | figures/p07_2.png | Cv vs T: Monte Carlo (black), manifold-aware ODE+MALA (green), flat DDPM (light blue) far too high at T < 1 | Show directly; key evidence. |
| 3 | 8 | figures/p08_0.png | Generated 64×64 spins at T = 0.8 and 1.3 (small, hard to read) | Skip; prefer Fig. 7. |
| 4 | 8 | figures/p08_1.png | Υ vs T at L = 64: MC 0.917, MALA 0.903, DDPM 0.887, 2T/π line | Show directly, small: flat model "passes" this test. |
| 5 | 9 | figures/p09_0.png | Learned vs theoretical score, flat vs manifold-aware | Brief, with label-swap caveat. |
| 6 | 10 | figures/p10_0.png | Twist one spin; self (red), nearest (blue), next-nearest (green), distant (orange); (a) T_model 0.1, (b) T_model 1.0 scaled | Re-animate theory on our grid; show (b) directly. |
| 7 | 11 | figures/p11_0.png | Model samples at T = 0.895 (bound) and T = 1.0 (unbound), red vortex / blue antivortex | Show directly; colors match ours. |
| 8 | 11 | figures/p11_1.png | Υ vs T for L = 8…64, MC vs ODE vs ODE+MALA | Show briefly (zero-shot). |
| 9 | 12 | figures/p12_0.png | Tc(L) vs 1/(ln L)², fits 0.902 / 0.871 / 0.893 | Re-animate (numbers printed in legend). |
| 10 | 13 | figures/p13_0.png | Cv vs T for six sizes, MC vs ODE RK3 vs ODE+MALA | Show directly; panel titles all read "L = 64" (bug). |
| 11 | 13 | figures/p13_1.png | Energy per site vs T, six sizes | Show briefly. |
| 12 | 14 | figures/p14_0.png | Susceptibility χ vs T, six sizes | Show briefly. |

## 9. Prerequisites (and what the video must teach)

Must teach briefly: spin as compass needle (angle); neighbours align, bond energy −cos; temperature as shaking and the Boltzmann rule; vortex/antivortex (full turn around a square), bound vs free, BKT near 0.9; stiffness and the 2T/π crossing; heat capacity as energy jiggle (variance, second moment); susceptibility as direction jiggle; score-based generation (noise in, rewind with arrows; denoising score matching); circle vs plane, torus; accept/reject polish (MALA).

Skip or only name: Mermin–Wagner, Fokker–Planck, VE vs VP SDEs, Runge-Kutta order, EMA, the finite-size scaling formula (show only "bigger grids → straight line → extrapolate").

## 10. Honest limits

- Single-author preprint (arXiv v1); no statement of peer review.
- **Baseline is not a clean ablation.** The flat "Manifold-Agnostic DDPM" follows Ref. [8] (p. 6); it differs in more than geometry (DDPM/VP-style vs the paper's VE/NCSN-style schedule; the proposed model uses ODE + MALA sampling). Not all of the Fig. 2 gap can be pinned on geometry. (Our observation; not discussed in the paper.)
- **The MALA polish carries much of the weight.** Without it, Cv is wrong at low T and near the peak (Fig. 10, p. 12–13) and T_BKT is 0.871 vs 0.902 (p. 12). Paper (p. 14): "ODE sampling alone is insufficient for higher-order thermodynamics."
- Model results are a handful of temperature points vs dense Monte Carlo curves; no error bars or seeds reported.
- No cost/speed comparison with Monte Carlo, so the paper doesn't show the generator is cheaper than simulation.
- Trained on one size (64); zero-shot only to smaller sizes (8–48), not larger.
- Vortex results are visual only (Figs. 3, 7), "though not completely accurately" (p. 8). No vortex-density curve. Magnetization itself not plotted; susceptibility is (Fig. 12).
- At the smallest size, Fig. 10(a) (read-off) the ODE+MALA Cv peak looks lower than Monte Carlo (about 1.1 vs 1.4); not discussed.
- Only one system (XY); extensions proposed, not shown.
- The temperature-scaling trick is justified empirically (Fig. 6), with a speculative reason (p. 9: "One potential reason for this can be...").

## 11. Ambiguities and inconsistencies in the paper

- **Fig. 5 labels:** caption says "(a.) Manifold-agnostic ... (b.) Manifold-aware" but text says "manifold-aware model (Figure 5(a.))" and "manifold-agnostic DDPM ... (Figure 5(b.))" (p. 8–9). Panel (a) is visibly worse, so the caption is probably right. If shown, say the labels disagree.
- **Fig. 10 panel titles** all read "Lattice Size L = 64"; caption says L ∈ {8, 16, 24, 32, 48, 64}. Panels presumably run 8 → 64 in order.
- **Fig. 4** caption says "Manifold-Aware model (green)", legend says "MALA"; text: "Though the Manifold-Aware model shows greater accuracy, the MALA results also closely follows the ground truth" (p. 8). Unclear if two curves are meant. Treat green as ODE + MALA.
- **Dataset size:** 0.1 to 1.9 in steps of 0.01 is 181 values, but the paper says "190 temperature values"; "1500 lattice configurations" stated both as total and per temperature (p. 5).
- **Sign convention:** Eq. 5/6 and "∇log p(θ) = (1/T) Σ sin(θi − θj)" (p. 3). From H = −Σcos(θi − θj), ∂ log p/∂θi = (1/T) Σ sin(θj − θi), the opposite sign. Physically: each neighbour tugs a needle toward itself. The video uses the physical statement.
- **Two Tc's:** Fig. 4 (L = 64) MC Tc ≈ 0.917; Fig. 9 extrapolation (L → ∞) 0.902. Different quantities.
- (context) The literature T_BKT for the 2D XY model is about 0.893; the paper compares only to its own Monte Carlo (0.902). Not used in the video.

## 12. Simplifications we make (and say so)

- "Compass needle" for a classical planar spin ("a physicist's toy model of a magnet").
- "Temperature = shaking"; Boltzmann named, not derived.
- Vortex = needle makes a full turn when you walk around one square.
- "Stiffness" for helicity modulus; transition = crossing with a straight line from theory.
- "Heat capacity = how much the energy jiggles" (variance ÷ N T²).
- "Score = which way to turn each needle to make the grid more likely."
- Flat-space problem shown for one needle tip (cos θ, sin θ) in a plane; the paper's baseline embeds the 4096-torus in R^8192 (p. 6).
- Torus shown with two needles; 4096 is "the same with 4096 circles".
- ODE sampler = "smooth rewind"; MALA = "propose a small turn, check, keep or undo"; geodesic integration = "add up the arrows along the path".
- Our 8 × 8 grids are illustrations we construct, not model outputs; model outputs appear only as paper figures.
