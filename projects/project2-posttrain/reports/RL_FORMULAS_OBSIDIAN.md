# RL 公式（Obsidian 版）

> 直接复制本文件内容到 Obsidian 的 `.md` 文件即可。
> Obsidian 使用 MathJax：行内公式写作 `$...$`，块级公式写作 `$$...$$`。
> 不要放进代码块，否则不会渲染。

## 1. RL 目标

$$
J(\theta)=\mathbb{E}_{y\sim \pi_\theta(\cdot\mid x)}\left[R(y)\right]
$$

## 2. Policy Gradient

$$
\nabla_\theta J(\theta)
=
\mathbb{E}_{y\sim \pi_\theta(\cdot\mid x)}
\left[
\nabla_\theta \log \pi_\theta(y\mid x)
\left(R(y)-b\right)
\right]
$$

## 3. Advantage

$$
A(y)=R(y)-b
$$

## 4. GRPO 组内 Advantage

$$
A_{i,g}
=
\frac{
R_{i,g}-\mathrm{mean}(R_{i,\cdot})
}{
\mathrm{std}(R_{i,\cdot})+\epsilon
}
$$

若组内方差为 0：

$$
A_{i,g}=0
$$

## 5. Probability Ratio

$$
r_t(\theta)
=
\frac{
\pi_\theta(a_t\mid s_t)
}{
\pi_{\mathrm{old}}(a_t\mid s_t)
}
=
\exp\left(
\log \pi_\theta(a_t\mid s_t)
-
\log \pi_{\mathrm{old}}(a_t\mid s_t)
\right)
$$

## 6. Clipped Surrogate

$$
\tilde{r}_t
=
\mathrm{clip}
\left(
r_t,
1-\epsilon,
1+\epsilon
\right)
$$

$$
\mathcal{L}_{\mathrm{clip}}
=
-
\mathbb{E}
\left[
\min
\left(
r_t A_t,
\tilde{r}_t A_t
\right)
\right]
$$

## 7. Token-level Policy Loss

$$
\mathcal{L}_{\mathrm{policy}}
=
-
\frac{
\sum_{t=1}^{T}
m_t
\min
\left(
r_t A_t,
\tilde{r}_t A_t
\right)
}{
\sum_{t=1}^{T} m_t
}
$$

$$
m_t=
\begin{cases}
1, & \text{response token}\\
0, & \text{prompt token}
\end{cases}
$$

## 8. PPO 总 Loss

$$
\mathcal{L}_{\mathrm{PPO}}
=
\mathcal{L}_{\mathrm{policy}}
+
c_v \mathcal{L}_{\mathrm{value}}
-
c_e \mathcal{L}_{\mathrm{entropy}}
+
c_{\mathrm{KL}} \mathcal{L}_{\mathrm{KL}}
$$

$$
\mathcal{L}_{\mathrm{value}}
=
\frac{1}{2}
\mathbb{E}
\left[
\left(
V_\phi(s_t)-R_t
\right)^2
\right]
$$

## 9. GAE

$$
\delta_t
=
r_t+\gamma V_\phi(s_{t+1})-V_\phi(s_t)
$$

$$
A_t
=
\sum_{l=0}^{T-t-1}
(\gamma\lambda)^l
\delta_{t+l}
$$

## 10. KL 惩罚

$$
D_{\mathrm{KL}}^{(3)}
\left(
\pi_\theta
\|
\pi_{\mathrm{ref}}
\right)
=
\mathbb{E}
\left[
\exp
\left(
\log \pi_{\mathrm{ref}}
-
\log \pi_\theta
\right)
-
\left(
\log \pi_{\mathrm{ref}}
-
\log \pi_\theta
\right)
-
1
\right]
$$

## 11. DPO Loss

$$
\mathcal{L}_{\mathrm{DPO}}
=
-
\log
\sigma
\left(
\beta
\left[
\log
\frac{
\pi_\theta(y_w\mid x)
}{
\pi_{\mathrm{ref}}(y_w\mid x)
}
-
\log
\frac{
\pi_\theta(y_l\mid x)
}{
\pi_{\mathrm{ref}}(y_l\mid x)
}
\right]
\right)
$$

## 12. 代码对应

| 公式 | 代码 |
|---|---|
| Advantage | `src/grpo.py::group_advantages` |
| Policy loss / clip | `src/grpo.py::grpo_loss` |
| GAE | `src/ppo.py::compute_gae` |
| PPO 总 loss | `src/ppo.py::ppo_loss` |
| DPO loss | `src/dpo_loss.py::dpo_loss` |
| 序列 logprob | `src/rl_utils.py::sequence_logps_from_ids` |
