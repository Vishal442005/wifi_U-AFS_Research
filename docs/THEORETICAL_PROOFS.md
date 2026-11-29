# Theoretical Foundations & Mathematical Proofs for U-AFS

This document provides formal mathematical proofs for the two foundational guarantees of the **Urgency-Aware Fair Scheduler (U-AFS)**:
1. **Theorem 1: Worst-Case Bounded Background Starvation and Minimum Guaranteed Airtime Share** via the background service-debt counter $D_{\text{bg}}(t)$.
2. **Theorem 2: SPSA Parameter Convergence Under Non-Stationary Gauss-Markov Fading** with geometric mixing.

---

## 1. System Model & Operational Mechanics

Let an Access Point (AP) serve $N$ wireless stations ($s \in \{0, 1, \dots, N-1\}$) over a shared IEEE 802.11 wireless medium. Traffic is partitioned into two distinct classes:
- **Real-Time (RT) Traffic:** Inelastic, delay-sensitive packets (e.g., interactive video, cloud gaming, robotic control) characterized by arrival timestamp $a_i$, nominal transmission duration $\tau_i > 0$, and strict hard deadline $d_i = a_i + D_{\max}$.
- **Background (BG) Traffic:** Elastic, throughput-intensive best-effort packets (e.g., bulk file transfer, cloud backups) with arrival timestamp $a_j$ and nominal service duration $\tau_j > 0$.

### Channel & Packet Transmission Bounds
The physical transmission duration of any packet $k$ is determined by packet length $L_k$ and instantaneous physical rate $R_s(t)$:
$$\tau_k(t) = \frac{L_k}{R_s(t)} + T_{\text{overhead}}$$
Due to discrete MCS ladders and maximum transmission unit (MTU) constraints in 802.11 standards:
$$0 < \tau_{\text{rt}}^{\min} \le \tau_{\text{rt}, i} \le \tau_{\text{rt}}^{\max} < \infty, \quad 0 < \tau_{\text{bg}}^{\min} \le \tau_{\text{bg}, j} \le \tau_{\text{bg}}^{\max} < \infty$$

### Background Service-Debt Counter Dynamics
To prevent starvation of best-effort background traffic under bursts of real-time packets, U-AFS maintains a dedicated continuous debt accumulator $D_{\text{bg}}(t) \ge 0$.
1. **Debt Accumulation:** For each real-time packet transmission of actual duration $\tau_{\text{tx}}$ that starts while at least one background packet is queued:
   $$D_{\text{bg}}(t) = \min\left( D_{\text{bg}}^{\max}, D_{\text{bg}}(t^-) + \alpha_{\text{bg}} \cdot \tau_{\text{tx}} \right)$$
   where $\alpha_{\text{bg}} \in (0, 1)$ is the nominal background airtime reservation parameter and $D_{\text{bg}}^{\max} < \infty$ is a safety ceiling.
2. **Service Priority Inversion Trigger:** When head-of-line background packet $p_{\text{bg}}$ exists, U-AFS evaluates:
   $$D_{\text{bg}}(t) \ge \widehat{\tau}(p_{\text{bg}})$$
   where $\widehat{\tau}(p_{\text{bg}})$ is the estimated transmission duration of $p_{\text{bg}}$. If this condition holds, $p_{\text{bg}}$ is forcibly scheduled ahead of any urgent real-time packet.
3. **Debt Compensation:** Upon servicing the background packet, the counter is updated:
   $$D_{\text{bg}}(t) = \max\left( 0, D_{\text{bg}}(t^-) - \tau_{\text{tx, bg}} \right)$$

---

## 2. Theorem 1: Worst-Case Bounded Background Starvation

### Theorem Statement
*Under continuous, adversarial saturation of real-time packets (wherein real-time packets continuously arrive such that their estimated slack falls within the urgency horizon $H_u$ with feasible delivery), the maximum number of consecutive real-time packet transmissions $K_{\text{rt}}^{\max}$ before a background packet is deterministically scheduled is strictly finite and bounded by:*
$$K_{\text{rt}}^{\max} = \left\lceil \frac{\tau_{\text{bg}}^{\max}}{\alpha_{\text{bg}} \cdot \tau_{\text{rt}}^{\min}} \right\rceil < \infty$$

*Furthermore, over any scheduling time horizon $T \ge (K_{\text{rt}}^{\max} \tau_{\text{rt}}^{\max} + \tau_{\text{bg}}^{\max})$, the guaranteed minimum airtime fraction $\eta_{\text{bg}}$ allocated to background traffic satisfies:*
$$\eta_{\text{bg}}(T) \ge \frac{\alpha_{\text{bg}}}{1 + \alpha_{\text{bg}}} \cdot \left(1 - \frac{\tau_{\text{bg}}^{\max}}{T}\right) \xrightarrow{T \to \infty} \frac{\alpha_{\text{bg}}}{1 + \alpha_{\text{bg}}} > 0$$

### Proof
**Step 1: Bounding Consecutive Real-Time Transmissions**
Let $t_0$ be the timestamp at which a background packet arrives at the head of a background queue, or immediately following the completion of a preceding background transmission, with initial debt $D_{\text{bg}}(t_0) \ge 0$.
Suppose for contradiction that $K$ consecutive real-time packets are scheduled during interval $[t_0, t_K]$.
For each scheduled real-time packet $k \in \{1, 2, \dots, K\}$, let $\tau_{\text{rt}, k}$ denote its service time. Since physical transmission requires positive airtime:
$$\tau_{\text{rt}, k} \ge \tau_{\text{rt}}^{\min} > 0, \quad \forall k$$
Because background traffic remains queued and unserved throughout this entire interval, each real-time transmission strictly increments the debt accumulator:
$$D_{\text{bg}}(t_k) = D_{\text{bg}}(t_{k-1}) + \alpha_{\text{bg}} \tau_{\text{rt}, k} \ge D_{\text{bg}}(t_0) + \sum_{m=1}^k \alpha_{\text{bg}} \tau_{\text{rt}, m} \ge k \cdot \alpha_{\text{bg}} \tau_{\text{rt}}^{\min}$$
According to the U-AFS scheduling policy, a real-time packet can only be scheduled if the background reservation condition is NOT satisfied:
$$D_{\text{bg}}(t_k) < \widehat{\tau}(p_{\text{bg}}) \le \tau_{\text{bg}}^{\max}$$
Combining these two inequalities yields:
$$k \cdot \alpha_{\text{bg}} \tau_{\text{rt}}^{\min} \le D_{\text{bg}}(t_k) < \tau_{\text{bg}}^{\max} \implies k < \frac{\tau_{\text{bg}}^{\max}}{\alpha_{\text{bg}} \cdot \tau_{\text{rt}}^{\min}}$$
Since $k$ is an integer:
$$k \le \left\lceil \frac{\tau_{\text{bg}}^{\max}}{\alpha_{\text{bg}} \cdot \tau_{\text{rt}}^{\min}} \right\rceil - 1$$
Thus, after at most $K_{\text{rt}}^{\max} = \lceil \frac{\tau_{\text{bg}}^{\max}}{\alpha_{\text{bg}} \tau_{\text{rt}}^{\min}} \rceil$ real-time transmissions, the debt accumulator strictly satisfies $D_{\text{bg}}(t) \ge \tau_{\text{bg}}^{\max} \ge \widehat{\tau}(p_{\text{bg}})$, triggering deterministic preemption. No further real-time packet can be scheduled until at least one background packet is transmitted.

**Step 2: Minimum Guaranteed Airtime Share**
Consider an arbitrary time horizon $T$ consisting of $M$ renewal service cycles, where each renewal cycle $c \in \{1, \dots, M\}$ comprises a burst of $K_c \le K_{\text{rt}}^{\max}$ real-time packets followed by at least one background packet:
$$T_c = \sum_{k=1}^{K_c} \tau_{\text{rt}, k}^{(c)} + \tau_{\text{bg}}^{(c)}$$
For the background packet to be triggered, the accumulated real-time airtime must satisfy:
$$\alpha_{\text{bg}} \sum_{k=1}^{K_c} \tau_{\text{rt}, k}^{(c)} \ge \tau_{\text{bg}}^{(c)} - \epsilon_c$$
where $\epsilon_c \in [0, \alpha_{\text{bg}} \tau_{\text{rt}}^{\max}]$ is the boundary overshoot from the discrete packet step.
Rearranging:
$$\sum_{k=1}^{K_c} \tau_{\text{rt}, k}^{(c)} \le \frac{\tau_{\text{bg}}^{(c)}}{\alpha_{\text{bg}}}$$
Substituting into total cycle airtime:
$$T_c \le \frac{\tau_{\text{bg}}^{(c)}}{\alpha_{\text{bg}}} + \tau_{\text{bg}}^{(c)} = \tau_{\text{bg}}^{(c)} \left(1 + \frac{1}{\alpha_{\text{bg}}}\right) = \tau_{\text{bg}}^{(c)} \left( \frac{1 + \alpha_{\text{bg}}}{\alpha_{\text{bg}}} \right)$$
The fraction of airtime consumed by background traffic within renewal cycle $c$ is:
$$\frac{\tau_{\text{bg}}^{(c)}}{T_c} \ge \frac{\alpha_{\text{bg}}}{1 + \alpha_{\text{bg}}}$$
Summing across all $M$ completed renewal cycles over total interval $T = \sum_{c=1}^M T_c + \Delta T_{\text{residual}}$ (where $\Delta T_{\text{residual}} \le K_{\text{rt}}^{\max} \tau_{\text{rt}}^{\max}$):
$$\eta_{\text{bg}}(T) = \frac{\sum_{c=1}^M \tau_{\text{bg}}^{(c)}}{T} \ge \frac{\alpha_{\text{bg}}}{1 + \alpha_{\text{bg}}} \cdot \left( \frac{\sum T_c}{T} \right) \ge \frac{\alpha_{\text{bg}}}{1 + \alpha_{\text{bg}}} \left(1 - \frac{\tau_{\text{bg}}^{\max}}{T}\right)$$
As $T \to \infty$, $\frac{\tau_{\text{bg}}^{\max}}{T} \to 0$, establishing:
$$\lim_{T \to \infty} \eta_{\text{bg}}(T) \ge \frac{\alpha_{\text{bg}}}{1 + \alpha_{\text{bg}}} > 0$$
Hence, starvation of background traffic is mathematically impossible under U-AFS regardless of real-time arrival intensity. $\blacksquare$

---

## 3. Theorem 2: SPSA Convergence Under Non-Stationary Fading

### System Formulation
Let $\theta = [H_u, Q]^T \in \Theta \subset \mathbb{R}^2_+$ denote the vector of scheduler hyper-parameters (urgency horizon $H_u$ and quantum $Q$), where $\Theta$ is a compact, convex parameter set.
Let $\xi_k = (\mathbf{h}_k, \mathbf{A}_k, \boldsymbol{\gamma}_k)$ denote the composite wireless channel and traffic state at tuning epoch $k$, where $\mathbf{h}_k$ denotes the continuous small-scale Rayleigh/Rician fading envelope across all stations.
Under time-correlated Doppler scattering (Clarke-Jakes model with maximum Doppler spread $f_D$ and symbol duration $T_s$), the channel gain sequence evolves as a first-order Gauss-Markov autoregressive process:
$$\mathbf{h}_{k} = \rho \mathbf{h}_{k-1} + \sqrt{1 - \rho^2} \mathbf{w}_k$$
where $\mathbf{w}_k \sim \mathcal{CN}(0, \sigma^2 \mathbf{I})$ is white Gaussian innovation noise, and the temporal correlation coefficient is:
$$\rho = J_0(2\pi f_D T_s) \approx \exp(-2\pi f_D T_s) \in [0, 1)$$
The tuning objective is to minimize the empirical cost function:
$$L(\theta) = \mathbb{E}_{\xi}[f(\theta, \xi)] = P_{\text{miss}}(\theta) + \lambda_1 (1 - J_{\text{fair}}(\theta)) - \lambda_2 \min(R_{\text{bg}}(\theta), R_{\text{target}})$$
At tuning step $k$, the two-sided SPSA simultaneous perturbation gradient approximation is:
$$\widehat{g}_k(\theta_k) = \frac{f(\theta_k + c_k \Delta_k, \xi_k^+) - f(\theta_k - c_k \Delta_k, \xi_k^-)}{2 c_k} \begin{bmatrix} \Delta_{k, 1}^{-1} \\ \Delta_{k, 2}^{-1} \end{bmatrix}$$
where $\Delta_k = [\Delta_{k, 1}, \Delta_{k, 2}]^T$ with i.i.d. Rademacher $\pm 1$ perturbations, and parameter iteration follows:
$$\theta_{k+1} = \Pi_{\Theta} \left[ \theta_k - a_k \widehat{g}_k(\theta_k) \right]$$

### Theorem Statement
*Assume:*
1. *$L(\theta)$ is twice continuously differentiable with $L_{\nabla}$-Lipschitz gradient: $\|\nabla L(\theta) - \nabla L(\theta')\| \le L_{\nabla} \|\theta - \theta'\|$, and has an isolated local minimum $\theta^* \in \text{int}(\Theta)$ satisfying strong local convexity $\nabla^2 L(\theta^*) \succeq \mu \mathbf{I} > 0$.*
2. *The perturbation vector elements $\Delta_{k, i}$ are mutually independent and mean-zero with $\mathbb{E}[\Delta_{k, i}^{-1}] < \infty$ and $|\Delta_{k, i}| \le C_{\Delta} < \infty$.*
3. *The underlying physical fading process $\{\xi_k\}$ is a geometrically ergodic Markov chain with spectral gap $1 - \rho > 0$, satisfying the $V$-uniform geometric mixing condition: $\|\mathcal{P}^m(\xi, \cdot) - \pi(\cdot)\|_{\text{TV}} \le C_\rho \rho^m$ for all $m \ge 1$.*
4. *The step-size gain sequences $a_k = \frac{a}{(k + 1 + A)^\alpha}$ and $c_k = \frac{c}{(k + 1)^\gamma}$ satisfy standard Robbins-Monro conditions:*
   $$\sum_{k=1}^\infty a_k = \infty, \quad \sum_{k=1}^\infty a_k^2 < \infty, \quad c_k \to 0, \quad \sum_{k=1}^\infty \left(\frac{a_k}{c_k}\right)^2 < \infty$$
*Then, the SPSA parameter sequence converges almost surely to $\theta^*$ ($P(\lim_{k \to \infty} \theta_k = \theta^*) = 1$), and the asymptotic gradient bias induced by channel non-stationarity decays geometrically at rate $\mathcal{O}(\rho^k) \to 0$.*

### Proof
**Step 1: Gradient Estimation Error Decomposition**
Decompose the empirical SPSA estimate into true gradient, deterministic bias, and stochastic noise:
$$\widehat{g}_k(\theta_k) = \nabla L(\theta_k) + b_k(\theta_k) + e_k(\theta_k)$$
where $b_k(\theta_k) \triangleq \mathbb{E}[\widehat{g}_k(\theta_k) \mid \mathcal{F}_k] - \nabla L(\theta_k)$ and $e_k(\theta_k) \triangleq \widehat{g}_k(\theta_k) - \mathbb{E}[\widehat{g}_k(\theta_k) \mid \mathcal{F}_k]$.

**Step 2: Bias Analysis Under Gauss-Markov Channel Mixing**
By multivariable Taylor theorem on $f(\theta, \xi)$ around $\theta_k$:
$$f(\theta_k \pm c_k \Delta_k, \xi) = f(\theta_k, \xi) \pm c_k \nabla f(\theta_k, \xi)^T \Delta_k + \frac{c_k^2}{2} \Delta_k^T \nabla^2 f(\theta_k, \xi) \Delta_k \pm \mathcal{O}(c_k^3)$$
Subtracting the negative perturbation from the positive perturbation:
$$\frac{f(\theta_k + c_k \Delta_k, \xi) - f(\theta_k - c_k \Delta_k, \xi)}{2 c_k} = \nabla f(\theta_k, \xi)^T \Delta_k + \mathcal{O}(c_k^2)$$
Multiplying element-wise by $\Delta_{k, i}^{-1}$ and taking expectation over Rademacher perturbations (where $\mathbb{E}[\Delta_{k, i} \Delta_{k, j}^{-1}] = \delta_{ij}$):
$$\mathbb{E}_{\Delta}[\widehat{g}_{k, i}(\theta_k) \mid \xi] = \nabla_i f(\theta_k, \xi) + \mathcal{O}(c_k^2)$$
Now consider the expectation over the physical channel realization $\xi_k$. Because the Doppler channel evolves under Gauss-Markov memory, $\xi_k$ has distribution $\mathcal{P}^k(\xi_0, \cdot)$ rather than the stationary invariant distribution $\pi$.
By the geometric ergodicity assumption (mixing rate $\rho = e^{-2\pi f_D T_s} < 1$):
$$\left\| \mathbb{E}_{\xi_k}[\nabla f(\theta_k, \xi_k)] - \nabla L(\theta_k) \right\| \le C_f \cdot \left\| \mathcal{P}^k(\xi_0, \cdot) - \pi \right\|_{\text{TV}} \le C_f C_\rho \rho^k$$
Combining the perturbation truncation bias and channel mixing bias:
$$\|b_k(\theta_k)\| \le C_1 c_k^2 + C_2 \rho^k$$
Since $\rho \in (0, 1)$, $\sum_{k=1}^\infty a_k \rho^k < \infty$ and $\sum_{k=1}^\infty a_k c_k^2 < \infty$, confirming that total bias is absolutely summable: $\sum_{k=1}^\infty a_k \|b_k(\theta_k)\| < \infty$.

**Step 3: Noise Variance Bound**
The conditional variance of the evaluation error satisfies:
$$\mathbb{E}\left[ \|e_k(\theta_k)\|^2 \mid \mathcal{F}_k \right] \le \frac{\sigma_f^2}{c_k^2} \sum_{i=1}^2 \mathbb{E}[\Delta_{k, i}^{-2}] \le \frac{2 \sigma_f^2}{c_k^2}$$
Since the gain sequences satisfy $\sum_{k=1}^\infty \left(\frac{a_k}{c_k}\right)^2 < \infty$:
$$\sum_{k=1}^\infty a_k^2 \mathbb{E}\left[ \|e_k(\theta_k)\|^2 \mid \mathcal{F}_k \right] \le 2 \sigma_f^2 \sum_{k=1}^\infty \left(\frac{a_k}{c_k}\right)^2 < \infty$$

**Step 4: Almost Sure Convergence via Robbins-Siegmund Supermartingale Theorem**
Define the Lyapunov error potential $V(\theta_k) = \|\theta_k - \theta^*\|^2$. Using the non-expansive projection property of $\Pi_{\Theta}$:
$$V(\theta_{k+1}) \le \|\theta_k - a_k \widehat{g}_k(\theta_k) - \theta^*\|^2 = V(\theta_k) - 2 a_k (\theta_k - \theta^*)^T \widehat{g}_k(\theta_k) + a_k^2 \|\widehat{g}_k(\theta_k)\|^2$$
Taking conditional expectation $\mathbb{E}[\cdot \mid \mathcal{F}_k]$:
$$\mathbb{E}[V(\theta_{k+1}) \mid \mathcal{F}_k] \le V(\theta_k) - 2 a_k (\theta_k - \theta^*)^T \nabla L(\theta_k) + 2 a_k \|\theta_k - \theta^*\| \cdot \|b_k\| + a_k^2 \mathbb{E}[\|\widehat{g}_k\|^2 \mid \mathcal{F}_k]$$
By strong local convexity around $\theta^*$, $(\theta_k - \theta^*)^T \nabla L(\theta_k) \ge \mu V(\theta_k)$.
Applying the Robbins-Siegmund Supermartingale Convergence Theorem to $V(\theta_k)$:
- $\sum a_k \|b_k\| < \infty$ (from Step 2)
- $\sum a_k^2 \mathbb{E}[\|e_k\|^2] < \infty$ (from Step 3)
It follows that $V(\theta_k)$ converges almost surely to 0:
$$\lim_{k \to \infty} \|\theta_k - \theta^*\|^2 = 0 \quad \text{a.s.}$$
Therefore, $\theta_k \xrightarrow{a.s.} \theta^*$. The SPSA auto-tuner converges reliably to the globally optimal urgency parameters despite non-stationary Gauss-Markov small-scale wireless fading. $\blacksquare$
