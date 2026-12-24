---
aliases:
  - 行业 ETF 模型预测控制
tags:
  - 行业ETF
  - 控制论
  - MPC
status: 研究构想
---

# 行业 ETF 控制论研究 · MPC 手稿

用模型预测控制（Model Predictive Control，MPC）研究行业 ETF 的仓位管理。手稿将年化 6% 作为最低收益目标，用市场状态估计预测收益与风险，在仓位约束下权衡收益缺口、波动、回撤和换手。

## 1. 收益口径与仓位约束

设候选池有 $n$ 只 ETF，$w$ 为 ETF 权重向量，$\hat{\mu}$ 为各 ETF 的预期收益，$r_f$ 为闲置现金收益。组合预期收益为 ETF 预期收益与现金收益的加权和。

$$
\hat R_p(w)=w^\top\hat{\mu}+(1-\mathbf{1}^\top w)r_f.
$$

手稿先以年化口径写目标函数。组合最多同时持有 3 只 ETF，单只仓位上限 20%，总仓位上限 60%。

$$
0\leq w_i\leq 0.20,\qquad
\mathbf{1}^\top w\leq 0.60,\qquad
\lVert w\rVert_0\leq 3.
$$

以 ETF 仓位用满 60%、其余 40% 现金年化收益为 1.5% 的手稿示例计算，要使组合预期年化收益达到 6%，ETF 部分的加权平均预期年化收益需达到 $(6\%-40\%\times 1.5\%)/60\%=9\%$。该示例按收益加权计算，未计交易成本。

## 2. 目标函数的演变

**早期写法**将收益与 6% 的距离、组合方差和换手纳入同一个损失函数，收益高于或低于目标都会增加第一项。

$$
\min_w\quad
(\hat R_p(w)-0.06)^2
+\lambda w^\top\Sigma w
+\gamma\lVert w-w_{\mathrm{prev}}\rVert_1.
$$

**手稿框选版**把 6% 设为最低目标，用单边平方惩罚刻画收益缺口。收益达到目标后，第一项为零，其余项继续约束风险与换手。

$$
\min_w\quad
\alpha\big[\max(0,0.06-\hat R_p(w))\big]^2
+\lambda w^\top\Sigma w
+\gamma\lVert w-w_{\mathrm{prev}}\rVert_1.
$$

**最大回撤扩展**在框选版上增加预测最大回撤惩罚，并用收益奖励保留继续提高预期收益的动力。

$$
J(w)=
\alpha\big[\max(0,0.06-\hat R_p(w))\big]^2
+\lambda w^\top\Sigma w
+\beta\,\widehat{\mathrm{MDD}}^{\,2}
+\gamma\lVert w-w_{\mathrm{prev}}\rVert_1
-\eta\hat R_p(w).
$$

其中 $\Sigma$ 为 ETF 收益协方差矩阵，$w_{\mathrm{prev}}$ 为调仓前仓位。$\alpha$、$\lambda$、$\beta$、$\gamma$、$\eta$ 分别控制收益缺口、方差、最大回撤、换手及收益奖励的权重。

## 3. 状态空间与组合反馈

手稿用 $x_{t+1}=f(x_t,u_t,d_t)$ 表示状态更新，用 $y_t=h(x_t)$ 表示观测，其中 $d_t$ 代表外部扰动。

| 符号 | 含义 |
| --- | --- |
| $V_t$ | 当前账户净值 |
| $D_t$ | 当前回撤 |
| $w_t$ | 调仓前实际持仓权重 |
| $\hat{\mu}_t$ | ETF 预期收益向量 |
| $\hat{\Sigma}_t$ | ETF 收益协方差估计 |
| $u_t$ | 各 ETF 的权重调整量 $(\Delta w_{1,t},\ldots,\Delta w_{n,t})^\top$ |

将原稿的调仓后权重记为 $\tilde w_t=w_t+u_t$，以便和损失函数中的系数 $\alpha$ 区分。净值按每一步的实际组合收益更新。

$$
\begin{aligned}
V_{t+1} &= V_t(1+R_{p,t+1}),\\
R_{p,t+1} &=
\tilde w_t^\top r_{t+1}
+(1-\mathbf{1}^\top\tilde w_t)r_{f,t}
-C(u_t).
\end{aligned}
$$

$r_{t+1}$ 为下一步实际 ETF 收益，$r_{f,t}$ 为同一步长的现金收益，$C(u_t)$ 为以组合收益率表示的交易成本。调仓后观察净值、回撤和实际持仓，并用新行情更新下一轮估计。

## 4. 市场状态估计与时间尺度

手稿以决策时点的信息集 $\mathcal F_t$ 表示收益估计的输入，写作 $\hat{\mu}_t=\mathbb{E}[r_{t+1}\mid\mathcal F_t]$。估计器从价格、成交量、波动率及市场宽度中提取特征，向控制器输出预期收益、协方差和预测不确定性。

- **趋势特征**包括 MA5、MA20、MA60，以及 $\mathrm{close}/\mathrm{MA20}-1$。
- **波动与交易活跃度**取波动率和成交量。
- **市场宽度**取价格站上 MA60 的 ETF 比例，作为观察系统性风险的输入。

| 环节 | 手稿设定 |
| --- | --- |
| 数据采样与市场状态更新 | 每个交易日 |
| 常规调仓 | 每 5 个交易日 |
| 向前预测 | 20 个交易日 |

将年化 6% 的组合收益目标按每年 252 个交易日复利折算至 20 个交易日。

$$
R^\star_{20}=1.06^{20/252}-1\approx 0.4635\%.
$$

## 5. 补充手稿 · 首版单期优化与目标可达性

第三页将首版控制器写成单期优化（Single-Period Optimization，SPO）。每日采样和更新市场状态，每 5 个交易日调仓一次。每次调仓用未来 $H=20$ 个交易日的预测求一组目标权重 $w_t^\star$。后续 MPC 再考虑预测窗口内的多期仓位决策。

### 首版目标函数

记 $\Omega_t$ 为时点 $t$ 的可行仓位集合，沿用单只上限 20%、总仓位上限 60%、最多持有 3 只的约束。令 $[z]_+=\max(0,z)$。将补充页的符号统一到前文后，首版目标写作

$$
\begin{aligned}
w_t^\star=\operatorname*{arg\,min}_{w\in\Omega_t}\quad
&\alpha\big[R_H^\star-\hat R_{p,t,H}^{\mathrm{net}}(w)\big]_+^2
-\eta\hat R_{p,t,H}^{\mathrm{net}}(w)\\
&+\lambda w^\top\hat\Sigma_{t,H}w
+\gamma\lVert w-w_t\rVert_1
+\beta\,\widehat{\mathrm{MDD}}_{t,H}(w)^2.
\end{aligned}
$$

$R_H^\star$ 是预测窗口的收益目标，$\hat R_{p,t,H}^{\mathrm{net}}(w)$ 是组合预期净收益，$\hat\Sigma_{t,H}$ 是同窗口的 ETF 收益协方差估计，$w_t$ 是调仓前实际权重。各项依次对应收益不足惩罚、收益奖励、方差惩罚、换手惩罚和预测最大回撤惩罚。

### 将净值动力学代入首版 SPO

五类状态为 $x_t=(V_t,D_t,w_t,\hat\mu_t,\hat\Sigma_t)$。在给定 $x_t$ 后，本次调仓量 $u$ 是决策变量，调仓后的 ETF 权重为 $w_t+u$。首版假设在 20 日预测窗口里只模拟这一次调仓，随后持有调仓后的 ETF 份额，权重随价格变化。实际运行时仍每 5 个交易日更新持仓决策。

令 $\hat\mu_{t,k}$ 为各 ETF 从 $t$ 到 $t+k$ 的预期累计收益向量，其中 $\hat\mu_{t,1}=\hat\mu_t$。令 $B_{t,k}$ 为同窗口内现金的累计增长因子，首版把它视为决策时已知的预测输入。沿用第 3 节的记账方式，交易费用在第一步末从现金扣除。记其占调仓前净值的比例为 $C_t(u)$，则费用在第 $k$ 步对净值的影响为 $V_tC_t(u)B_{t,k}/B_{t,1}$。

期初 ETF 市值和现金余额分别滚动到第 $k$ 步。用调仓前净值作分母，记归一化的预测净值为 $q_{t,k}(u)=\hat V_{t+k}(u)/V_t$。

$$
\begin{aligned}
q_{t,k}(u)
={}&1+(w_t+u)^\top\hat\mu_{t,k}\\
&+\big[1-\mathbf{1}^\top(w_t+u)\big](B_{t,k}-1)
-C_t(u)\frac{B_{t,k}}{B_{t,1}},
\qquad k=1,\ldots,H.
\end{aligned}
$$

当 $k=1$ 时，费用因子 $B_{t,k}/B_{t,1}=1$，故上式还原为第 3 节的单步净值方程取条件期望。预测窗口末的组合预期净收益为 $q_{t,H}(u)-1$。

用当前回撤恢复历史净值峰值 $V_t/(1-D_t)$。预测窗口按日更新该峰值，再取未来各日回撤的最大值。峰值和预测净值均以调仓前净值为单位。

$$
\begin{aligned}
m_{t,k}(u)
&=\max\left\{\frac{1}{1-D_t},q_{t,1}(u),\ldots,q_{t,k}(u)\right\},\\
\widehat{\mathrm{MDD}}_{t,H}(u)
&=\max_{1\le k\le H}
\left[1-\frac{q_{t,k}(u)}{m_{t,k}(u)}\right].
\end{aligned}
$$

将 $q_{t,H}(u)-1$、预测最大回撤和新权重代回目标函数，得到首版 SPO 的最优调仓量。

$$
\begin{aligned}
u_t^\star
=\operatorname*{arg\,min}_{u:\,w_t+u\in\Omega_t}\quad
&\alpha\big[1+R_H^\star-q_{t,H}(u)\big]_+^2
-\eta\big[q_{t,H}(u)-1\big]\\
&+\lambda(w_t+u)^\top\hat\Sigma_{t,H}(w_t+u)
+\gamma\lVert u\rVert_1
+\beta\,\widehat{\mathrm{MDD}}_{t,H}(u)^2.
\end{aligned}
$$

求解后输出 $w_t^\star=w_t+u_t^\star$。$H=20$ 时，$R_H^\star=1.06^{20/252}-1$。五类状态中，$V_t$ 提供净值和费用归一化的基准，$D_t$ 给出历史峰值，$w_t$ 决定调仓量对应的目标仓位，收益与协方差估计分别进入路径预测与方差惩罚。估计器要在同一决策时点提供第 1 至第 20 日的预期累计收益和第 20 日的累计收益协方差。

### 收益目标可达性

手稿先在可行域里求组合预期收益的最大值，原式为 $R_{\max,t}=\max_{w\in\Omega_t}\hat R_p(w)$，并以年化 6% 为比较阈值。沿用首版控制器的窗口和净收益口径时，可写为

$$
R_{\max,t,H}^{\mathrm{net}}
=\max_{u:\,w_t+u\in\Omega_t}\big[q_{t,H}(u)-1\big].
$$

若 $R_{\max,t,H}^{\mathrm{net}}<R_H^\star$，则在当期预测和仓位约束下，所有可行组合的预期净收益都低于目标。按前文折算，20 个交易日的比较阈值为约 0.4635%。收益缺口继续以单边惩罚计入控制器。

## 6. 补充手稿 · 20 日情景估计与组合风险

第四页把第 5 节的估计器和控制器连起来。估计器从多只 ETF 的联合涨跌路径计算预期收益与协方差。控制器通过调整仓位，改变市场扰动对组合收益的影响。

### 从每日收益得到 20 日收益分布

在决策时点 $t$ 设定 $S$ 个市场情景。情景 $s$ 的概率为 $p_s$，其中 $p_s\ge 0$ 且 $\sum_{s=1}^S p_s=1$。记 $r_{i,k}^{(s)}$ 为该情景下第 $i$ 只 ETF 在未来第 $k$ 个交易日的收益率。先在每个情景内逐日复利，再按情景概率加权。

$$
R_{i,20}^{(s)}=\prod_{k=1}^{20}(1+r_{i,k}^{(s)})-1,\qquad
R_{20}^{(s)}=(R_{1,20}^{(s)},\ldots,R_{n,20}^{(s)})^\top.
$$

$$
\begin{aligned}
\hat\mu_{t,20}
&=\sum_{s=1}^{S}p_s R_{20}^{(s)},\\
\hat\Sigma_{t,20}
&=\sum_{s=1}^{S}p_s
\big(R_{20}^{(s)}-\hat\mu_{t,20}\big)
\big(R_{20}^{(s)}-\hat\mu_{t,20}\big)^\top.
\end{aligned}
$$

将每条路径截到第 $k$ 日，计算累计收益并求加权均值，就得到第 5 节预测净值 $q_{t,k}(u)$ 所需的 $\hat\mu_{t,k}$。20 日累计收益的协方差矩阵则用于方差惩罚。各只 ETF 要按**同一情景**配对，才能保留它们共同涨跌的信息。

### 两只 ETF 的均值相同，组合风险为何不同

手稿假设两只 ETF 只在第 1 日波动，此后 19 日收益率均为零。每只 ETF 上涨 1% 和下跌 1% 的概率各半，因此两只 ETF 的 20 日预期收益都为零，方差都为 $0.01^2=0.0001$。比较下面两种情景设定，每行中的两个情景各占一半概率。

| 涨跌关系 | 情景一（ETF 1，ETF 2） | 情景二（ETF 1，ETF 2） | 20 日协方差 |
| --- | --- | --- | --- |
| 同向 | $(+1\%,+1\%)$ | $(-1\%,-1\%)$ | $+0.0001$ |
| 反向 | $(+1\%,-1\%)$ | $(-1\%,+1\%)$ | $-0.0001$ |

**补充算例**　沿用第 1 节的单只仓位上限，两只 ETF 各占净值的 20%，其余 60% 持有现金，假设现金收益已知。同向时，组合收益比预期高或低 $2\times 20\%\times 1\%=0.4\%$，即 0.4 个百分点。反向时，两项波动恰好抵消。

### 把方差惩罚写成输出扰动的均方值

以下省略时间下标，用 $r$ 表示同一窗口的 ETF 收益向量，$\mu$ 和 $\Sigma$ 表示其均值与协方差，$w$ 为期初 ETF 权重。将收益分解为预期部分和随机扰动。

$$
r=\mu+\varepsilon,\qquad
\mathbb E[\varepsilon]=0,\qquad
\mathbb E[\varepsilon\varepsilon^\top]=\Sigma.
$$

给定调仓量，若现金收益与交易费用已知，它们只平移组合收益。单看 ETF 部分，$R_p=w^\top r=w^\top\mu+w^\top\varepsilon$。定义组合的输出扰动为 $e_p=R_p-\mathbb E[R_p]=w^\top\varepsilon$，则

$$
\begin{aligned}
\operatorname{Var}(R_p)
&=\mathbb E[e_p^2]
=w^\top\mathbb E[\varepsilon\varepsilon^\top]w
=w^\top\Sigma w,\\
J_{\mathrm{risk}}(w)
&=\lambda\,\mathbb E[e_p^2]
=\lambda w^\top\Sigma w.
\end{aligned}
$$

从控制论看，市场扰动 $\varepsilon$ 是外部输入，仓位 $w$ 决定扰动传到组合收益的幅度。放回第 5 节，用调仓后权重 $w=w_t+u$ 和情景估计 $\hat\Sigma_{t,20}$，就得到首版 SPO 的风险项。

### 调整一只 ETF 的权重会怎样改变风险

记 $\sigma_i^2=\Sigma_{ii}$，$\sigma_{ij}=\Sigma_{ij}$。风险项对权重的梯度为

$$
\begin{aligned}
\nabla_w J_{\mathrm{risk}}&=2\lambda\Sigma w,\\
\frac{\partial J_{\mathrm{risk}}}{\partial w_i}
&=2\lambda\sum_{j=1}^n\sigma_{ij}w_j
=2\lambda\left(\sigma_i^2 w_i+\sum_{j\ne i}\sigma_{ij}w_j\right).
\end{aligned}
$$

增加一只 ETF 的仓位时，风险的边际变化既取决于它自身的方差，也取决于它与已有持仓的协方差。这解释了为什么分散投资要看持仓之间怎样共同波动。

**方差能否代表风险？** 手稿另列了正态假设下的亏损概率。若单个收益率 $R\sim\mathcal N(\mu,\sigma^2)$ 且 $\sigma>0$，则 $P(R<0)=\Phi(-\mu/\sigma)$，其中 $\Phi$ 是标准正态分布函数。上面的方差推导只要求二阶矩存在。

方差对等幅的向上和向下偏离给出相同惩罚。手稿还指出预测误差可能有厚尾、分布不对称和波动率聚集等特征，列出下行方差（Downside Variance）、VaR、CVaR 和最大回撤（Maximum Drawdown）供后续比较。

## 7. 手稿留待定义的问题

- **情景生成与赋权**。第 6 节给出了从情景到各期限均值和 20 日协方差的计算方法。如何根据当日市场信息生成多只 ETF 的联合收益路径、确定并更新 $p_s$，仍待定义。
- **风险度量**。首版同时惩罚方差和预测净值路径的最大回撤。若更关注下行损失，需比较下行方差、VaR 和 CVaR 对仓位选择的影响。
- **多期控制**。后续 MPC 需要定义预测期内可调仓的时点、各期仓位的状态递推和损失汇总方式。
- **交易成本与换手**。$C(u_t)$ 是净值更新中的成本，$\gamma$ 项是目标函数中的换手惩罚。两者的取值和配合方式待定义。

相关笔记见 [ETF 轮动与 MACD 研究档案](../popper/research/topics/etf_rotation_macd/README.md)。

## 原始手稿

后续分析直接使用本文的整理稿。原图供核对手稿。

- [第 1 页 · 目标函数、仓位约束、回撤与状态空间](source/sector-etf-mpc/photo-1.jpg)
- [第 2 页 · 市场状态估计器、调仓节奏与收益换算](source/sector-etf-mpc/photo-2.jpg)
- [第 3 页 · 首版单期优化控制器与收益目标可达性](source/sector-etf-mpc/photo-3.jpg)
- [第 4 页 · 20 日情景估计、组合方差与风险梯度](source/sector-etf-mpc/photo-4.jpg)
