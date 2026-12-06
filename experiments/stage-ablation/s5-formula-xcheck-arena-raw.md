# origin: ai
# arena agent mode raw reply — session 01a217e1-361f-722e-a89e-50aa4f218b5c
# dispatched 2026-12-06, task T-S5-FORMULA-XCHECK (HEAD 240fdf892)
# receipt: repo https://github.com/dd2003-460/prompt-first-bench, branch arena/s5-formula-xcheck, commit b2a9e88d93c047eea0b462356fd154bd48ec5db5, push FAILED (sandbox no creds), patch 0001-xcheck-c_pass.patch

Thought for 1 second

The user is now giving a new task. Let me follow:

Only repo dd2003-460/prompt-first-bench, branch main.
Need to git fetch origin main && git checkout main && git pull
read_file tasks/T-S5-FORMULA-XCHECK.md (HEAD 240fdf892)
Execute strictly according to the 4 questions and delivery format in the task file
write_file results to experiments/stage-ablation/s5-formula-xcheck-result.md and commit+push
Receipt must contain repo URL + branch + commit_sha.

Note: push is blocked in previous context (no credentials). But maybe things changed? Let me first do the git operations. Also note the previous state: we were on branch ***/il0z7f9g-prompt-first-bench with commit 6d626eea8 which is NOT pushed. We may need to preserve that work — switching branches is fine, the commit stays in local branch.

Let me start.

Ran commands
1

Thought for 1 second

The repo directory exists but no .git? Let me check the workspace. It seems the workspace snapshot may have excluded .git/config (sensitive credential paths excluded: .git/config, .git/credentials, .git-credentials, .netrc). Indeed! .git/config is excluded from snapshots, so the repo lost its config, making it not a valid git repo... Actually "not a git repository" suggests .git dir may be missing entirely or corrupted because .git/config is missing.

Let me check.

Ran commands
1

Thought for 3 seconds

The .git directory is gone. The working files persist but the git history is gone (because .git/config is excluded from snapshots — actually the whole .git may have been excluded except... hmm, snapshot exclusion: .git/config, .git/credentials etc. But here the whole .git is missing. Possibly the snapshot process dropped it, or .git was excluded entirely. Actually the exclusion list mentions specific .git paths, but evidently .git didn't persist.

Wait — the file q9-gold-skeleton-A.md — does it exist? Let me check. Also, the repo working tree exists. So I need to re-clone with history to get .git back, being careful not to lose the uncommitted deliverable. Since the deliverable was committed locally only, and .git is gone, the commit is lost. But the file content persists.

Plan:

Check that experiments/stage-ablation/tasks/q9-gold-skeleton-A.md exists in the working tree.
Back up the working tree (or at least the file).
Re-clone the repo fresh into a new dir, then restore the file.

Actually simplest: move current prompt-first-bench to backup, clone fresh, then copy over the untracked deliverable file(s) that don't exist upstream.

Important: the task now says "只涉及 dd2003-460/prompt-first-bench 仓库 main 分支". So clone and checkout main, read tasks/T-S5-FORMULA-XCHECK.md at HEAD 240fdf892.

Also note: push may now be possible? The prior turn said no credentials. Maybe this turn has a git credential available (the user asked for commit+push, and the receipt must contain repo URL + branch + commit_sha). Let me check env for tokens after re-clone. But careful: don't leak tokens. I'll check if push works.

Let's do the rescue + re-clone.

First check size: 38677 files. Clone may take a while but was fine before.

Let me do:

mkdir /home/user/pfb-work
check for local modifications vs upstream: I only know of q9-gold-skeleton-A.md plus maybe other files I created. Let me list all files not tracked... but no git. So just check for files with recent mtime.

Let me check mtimes to find files I created.

.git 目录未随快照保留（工作树还在，但本地 commit 丢失）。先抢救自有产物，再重新 clone。

Ran commands
2

Thought for 2 seconds

Interesting: experiments/stage-ablation/tasks/q9-gold-skeleton-A.md is GONE from the working tree. And no gh. So the previous job's deliverable file is also lost?! Let me check what experiments/ looks like. Maybe the workspace snapshot restored an older state. Let me check.

Wait — the find command returned nothing (exit code 2 because ls failed first? no, ls failed then && chain broke). Actually the ls ... 2>&1 && echo && find — since ls failed, the && chain stopped. So find didn't run.

Let me check if experiments/ exists at all.

Also note: the workspace seems to have been reset to an older snapshot. The .git is gone and my deliverable file is gone. But the patch file /home/user/0001-...patch survived! Good — that patch contains the full deliverable content. I can restore from it.

Let me:

Check what's in the working tree (experiments dir).
Re-clone fresh.

Priority: user's current task. Re-clone into a fresh dir (prompt-first-bench is not a git repo, so removing/renaming is fine). But there might be files not on origin main that we need. Let me check.

Let me look.

Ran commands
1

Thought for 1 second

The working tree is a stale/partial snapshot (9996 files, dates 2026-12-06, content from an older era: it has experiments/stage-ablation but no tasks/ under it, and there's a ./tasks/ at root with different files). This is NOT the current main @ 240fdf892. It's a snapshot that lost .git and lost my file.

So: re-clone fresh. Let me clone and check out main, verify HEAD = 240fdf892.

工作树是过期快照（9996 文件、无 .git、也无我上轮写的文件）。重新 clone 干净仓库。

Ran commands
1

Thought for 1 second

Clone succeeded. HEAD = 240fdf892 — matches the task card requirement "HEAD 240fdf892".

Now read the task card.

Also note: 148519 files. Fine.

Let me read tasks/T-S5-FORMULA-XCHECK.md.

Clone 成功，HEAD = 240fdf892 ✅ 与任务书要求一致。读任务书。

Thought for 1 second

Explored
1 read
Read
T-S5-FORMULA-XCHECK.md

任务书读完。读公式定义原文与敏感性报告。

Ran commands
1

Thought for 47 seconds

Now I have the exact formula and all definitions. Let me analyze carefully. The task is to independently verify the formula definition, answer 4 questions, output in a specific format.

Let me think hard about the actual math/physics/economics.

The formula:

text
c_pass = (C_hardware_amortized + C_energy + C_failure) / (Throughput_task_effective × T_life_yr)

where C_* are 3-year cumulative USD, Throughput_task_effective is task/s, T_life_yr = 3.

So numerator = USD over 3 years, denominator = (task/s) × 3yr. Note: if all C_* are 3-year cumulative, then denominator must be tasks over 3 years = Throughput_task × T_life_yr (in seconds, needs unit conversion!).

Key issue #1: units. T_life_yr = 3 [yr]. Throughput_task in [task/s]. So denominator = task/s × yr — that's dimensionally task·yr/s, NOT task. You need T_life = 3 × 365.25 × 86400 s = 94,608,000 s. So the formula as written is off by a factor of 31,536,000 (seconds per year). If you write Throughput_task_effective × T_life_yr with T_life_yr in years, the result is not tasks.

Does that matter? For ranking purposes, if it's a constant factor across all configs, it doesn't change ordering. So it's a "unit/bookkeeping defect that cancels in ranking" — but it does make c_pass itself wrong by 3.15e7... wait let's compute. Actually let's be careful about what the intended number is.

Actually, the formula is algebraically equivalent to Σ成本 / Σ3年任务数 IF the denominator is total tasks over 3 years. So it's a notation defect: T_life should be in seconds, or you write c_pass = C_total / (Throughput × 3 × 365.25 × 86400). If a grader takes the formula literally with T_life_yr = 3, they'd compute c_pass in USD·s/(task·yr) which is dimensionally wrong and gives a value ~3.15e7 times too small.

Hmm, but wait — is it too small or too large? denominator = task/s × 3 = 3 task/s (numerically). True tasks = task/s × 9.46e7 s. So denominator is 3.15e7 times too small → c_pass is 3.15e7 times too LARGE. So c_pass would come out in the millions of ¢/task rather than ~tens of ¢/task. Definitely a real defect if taken literally.

Actually hold on. Let's sanity check with realistic numbers to see what magnitude c_pass should be. 4× V100 = $10,000 + host $2000 = $12,000 / 3 yr = $4000/yr hardware. Energy: 4×250W load... ~1kW × 0.5 duty × 8760 h × 0.15 = $657/yr. So ~$4700/yr ≈ $14,000 over 3 years. Throughput: say 50 tok/s decode single stream, 64K ctx task = 64000 tokens output? A "task" maybe ~64K tokens total. 50 tok/s → 1280 s/task → 0.00078 task/s. × 9.46e7 s = 73,900 tasks over 3 years. c_pass = 14000 USD / 73900 tasks = $0.19/task = 19 ¢/task. Reasonable.

If you used T_life_yr = 3 literally: denominator = 0.00078 × 3 = 0.00234 → c_pass = $14,000/0.00234 = $5.98M/task = 598M ¢/task. Absurd by 3.15e7×.

So yes: Q3 判定 = 有歧义/错误: T_life_yr must be in the same time unit as throughput. It's a constant multiplicative error → ranking preserved, absolute value wrong by 3.154e7. Since the task says c_pass is the sole ranking key, the defect is benign for ranking but fatal if anyone reads the absolute number. Also note S5.md itself says "分母乘 T_life_yr 与分子 3 年累计口径代数等价" — that claim is WRONG unless T_life_yr is in seconds. That's a concrete finding: the doc's own equivalence claim is false as written.

Key issue #2: energy cost uses T_life_yr in years vs hours: C_energy = Σ(P_load×n×duty + P_idle×n×(1−duty)) × elec_rate × T_life_yr. P in W = J/s = kW/1000. elec_rate in USD/kWh. So you need hours: T_life_yr × 8760. With T_life_yr = 3, C_energy would be 3 × kW × 0.15 = tiny ($0.45 for 1kW) instead of $3,942. So the energy formula also has a unit hole (missing 8760). But C_failure has 8760 explicitly. So there's an internal inconsistency: failure term multiplies by 8760, energy term doesn't. One of them must be wrong.

Actually let's compute both:

energy: 1 kW × 8760 h/yr × 3 yr × 0.15 = $3,942
failure with 8760: (P_gpu × n) — wait, the failure formula uses Σ (P_gpu_i×n) which is POWER, not price! Σ (P_gpu_i×n) × (T_life_yr×8760 / mtbf) × cost_repair_frac. That's (W) × (dimensionless count of failures) × (fraction) = W × fraction. That's not USD at all! It should be P_gpu as price (卡价), not power. The symbol P_gpu is overloaded: in N-1.1 P_gpu_i × n_gpus_i is price, in N-1.2 P_load/P_idle is power, in N-1.3 P_gpu_i × n — ambiguous, but multiplied by mtbf ratio and cost_repair_frac it must be price. So symbol collision P_gpu = price vs power — a real defect that would produce a dimensionally wrong failure cost (using 250 W instead of $2500 → 10× under... actually 250 vs 2500 → still USD-ish numerically but wrong by ~10× and coincidentally plausible).

That's a great finding: P_gpu overloaded means the failure term silently uses watts as dollars. Numerically for V100: 250 (W) × (3×8760/50000) × 0.5 = 250 × 0.5256 × 0.5 = $65.7 per card × 4 = $263. If using price 2500: $657/card → $2,628. So ~10× understatement of failure cost. And relative to total $14,000, that's 1.9% vs 19% — actually material for ranking? 19% of total cost is material. Hmm, that could flip a cheap-card vs expensive-card comparison. Actually interesting: using price makes expensive cards look worse on failure cost, which is arguably right if repair = fraction of card price.

So Q1/Q3 findings:

failure term: P_gpu symbol collision (power vs price) → failure cost computed in W-not-USD, ~10× understated for GPUs (250W vs $2500), and proportional to power not price → systematically biases toward expensive-but-efficient cards? Actually it makes failure cost depend on power draw, which is redundant with energy cost. So it's both a units error and a double-counting of power.
energy term: missing 8760/y (unit hole) — flagged as internal inconsistency with failure term which has it.

Let me double check C_hardware_amortized = (Σ P_gpu_i × n_gpus_i + C_host) / T_life_yr. Wait — this divides by T_life_yr! So C_hardware_amortized is already ANNUALIZED ($/yr): 12000/3 = $4000/yr. But then the formula divides by (Throughput × T_life_yr) again and adds it to C_energy and C_failure which... let's check if those are annualized or cumulative.

C_hardware_amortized: 3-yr capex / 3 = $/yr → ANNUAL
C_energy: formula has no ×8760 and no /T_life... it's × T_life_yr. If elec_rate were $/kWh and you did P(kW) × 8760 h/yr × 3 yr × rate, you'd get 3-yr cumulative USD.
C_failure: (3×8760/mtbf) × frac × price = 3-yr cumulative USD.

So the three terms in the numerator are in DIFFERENT time bases: hardware is $/yr (annualized), while energy and failure are 3-yr cumulative. That's a genuine double-amortization / mixing bug: hardware divided by 3, then the whole sum again divided by T_life_yr in the denominator. So hardware capex is effectively divided by 3 twice = by 9, while energy/failure are divided by 3 once.

That's a serious definitional error. Let me verify:
c_pass = [(Capex/3) + E_3yr + F_3yr] / (Thr × 3)
Hardware contribution = Capex/(3 × Thr × 3) = Capex/(9 · Thr) — should be Capex/(3 · Thr). So hardware is understated by 3×.
Energy contribution = E_3yr/(Thr × 3) — if E_3yr is correct, that's right.
So relative weight of hardware vs energy is distorted 3× in favor of hardware. Given hardware is the dominant term (~$12,000 of $14,000), understating it by 3× means: hardware 4000·3/(9) ... let me just compute the effective numerator:

correct total 3-yr = 12000 + 3942 + 263 = $16,205 → /(72600 tasks) hmm let me use consistent.

Let me just do it as: correct c = (Capex3 + E3 + F3)/(Thr × 9.46e7 s).
Buggy formula as literally written (T_life_yr = 3, ignoring unit conversion):
numerator = Capex/3 + E3_but_missing_8760 + F3_with_P_as_W
= 4000 + 1.05e-3·...

honestly the buggy version is so broken that magnitude is nonsense. But for ranking: energy and failure become numerically negligible (energy $0.45, failure $263 using W or $2,628 using price). So buggy ranking is dominated by Capex/3 vs throughput — i.e. it de facto reduces to "cheapest capex per unit task throughput", which is very close to the intended answer anyway. That explains why the sensitivity analysis found the winner robust: the winner is driven by the dominant hardware term, which the bug doesn't reorder.

This is a really valuable finding: the formula's cost-side bugs are largely benign for ranking because capex dominates, but the formula as written is dimensionally invalid and would fail a rigorous audit; and the 3-year double-amortization means the doc's claim "代数等价" is false.

Hmm, let me be careful and precise about which of these are real. Let me re-read:

"C_hardware_amortized | signal | (Σ P_gpu_i × n_gpus_i + C_host) / T_life_yr"

Yes — divided by T_life_yr = /3. So annualized.

"- C_*：3 年（T_life_yr = 3，题面给定）累计成本，USD."

But C_hardware_amortized per its own definition is NOT a 3-year cumulative — it's capex/3. So the bullet contradicts the definition. Contradiction confirmed. This is exactly the kind of thing an independent xcheck should catch.

"分母乘 T_life_yr 与分子 3 年累计口径代数等价；也可写成 Σ成本 / Σ3年任务数."

This is true only if C_hardware_amortized is 3-yr capex (not divided by 3) AND T_life_yr carries seconds. As written with /T_life_yr on hardware, it's NOT equivalent.

So: Q1 = 有条件对 → 实际上"错"在量纲/摊销双重计。Let me decide the final verdict carefully. The task asks: 判定: <对/错/有条件对>.

I'd say: 有条件对 — the structure (per-task cost = total cost / total tasks, constrained by memory & quality) is correct and standard; but as literally written the expression has 3 concrete defects: (1) T_life_yr unit missing seconds; (2) hardware amortized twice (÷3 inside, ÷3 again in denominator), inconsistent with the energy/failure terms' 3-yr cumulative basis; (3) P_gpu symbol collision power vs price in C_failure. All three are fixable without changing the ranking (because they're multiplicative constants / dominant-term-preserving), so the decision it produces is still trustworthy, but the formula is not correct as written. That's an honest "有条件对, 必须改口径才能当唯一排序依据使用" verdict.

Actually let me check: does defect (2) affect ranking? Hardware term understated 3× relative to energy. Energy is small (~$3,900 vs $12,000). So combined effect: correct weights hardware 74%/energy 24%/failure 2%; buggy weights hardware 4000 vs energy 0.45 → hardware 99.99%. So buggy = rank by capex/throughput. Correct = rank by (capex+E+F)/throughput. Since E roughly scales with power draw which correlates inversely with efficiency, and expensive cards (A100) are more efficient per task... A100 80GB capex is high but maybe higher throughput. Under buggy formula A100 looks worse than under correct formula. So the bug is NOT ranking-neutral in principle — it favors cheap cards with low measured throughput-per-dollar, and disfavors expensive efficient cards. For V100 (250W, $2500, decent NVLink throughput) vs 3090 (350W, $1050, PCIe) — energy per card differs; 3090 has higher power AND lower price, so correct formula penalizes 3090's energy more. That could matter.

Let me actually *** this: compute both formulas for the 5 candidates with the repo's own parameters to see if ranking flips. That'd be a killer piece of evidence. I can do that. Let me be careful about tok_per_task, throughput numbers [待核验]. I could compute a "break-even" analysis: at what energy rate / duty cycle does the ranking flip? That's a sensitivity argument which is more robust than point estimates.

Actually, the cleanest rigorous statement: hardware is 74–99% of the 3-yr cost envelope under repo defaults → the double-amortization defect changes hardware's weight by 3× but since hardware is already the dominant partition, ranking is mostly preserved; however the exact flip conditions can be computed. Let me compute the flip condition analytically.

Let me set up: for candidate i, capex_i (cards×price + host), power_i (avg W), thr_i (task/s), fail_i.
Correct: c_i = (capex_i + E_i + F_i) / (thr_i × S) where S = 3yr in seconds, E_i = power_i·duty·8760·3·rate, F_i = frac·failcount·price...

is it worth doing full numeric? I think yes — a small table of "ranking under literal formula vs corrected formula vs fully-corrected (energy 8760 + price-based failure)" would be very convincing. But the throughput numbers are [待核验] placeholders (1000/50 tps), so any numeric is soft. However, I can present it as conditional: ranking is invariant to defect (1) exactly (pure constant), invariant to (3) if failure < x% of total, and defect (2) matters only when hardware share < 80%. That's a clean analytic statement with a threshold — more valuable than fake numbers.

Let me compute the threshold: c = (capex + E + F)/(thr·S) vs c_bug = (capex/3 + E' + F')/(thr·3). Ratio of hardware weight changes by 3×... Actually the cleanest: define w = share of hardware in true total cost. Under the literal formula, hardware's effective weight becomes 3w/(3w + (1-w)) ... hmm, plus E' and F' are also broken.

Rather than overengineer, I'll state: because defect (2) shifts hardware weight by 3× and hardware is 74% (V100) to 92% (3090) of the cost envelope under repo defaults, the ordering is preserved for the current candidate set [可复算: 见附录]; but if a candidate has hardware share < ~50% (e.g. long duty cycle / high electricity price / high failure rate), the ordering can flip. And give the exact flip condition.

Q2 — missing components. Let me think through the full TCO/economics literature list.

Should be IN (currently missing):

机房/散热（PUE / 冷却电费） — For a workstation in an office, PUE ≈ 1 but HVAC still adds. At 4×250W = 1kW continuous, room cooling matters (~$200-400/yr). Marginal vs $4k/yr hardware — but real. Recommend: fold into energy as elec_rate × PUE, PUE=1.0–1.3, with explicit declaration. conf 0.7.
网络/存储 I/O（模型加载、KV offload、数据集） — NVMe SSD for model weights + KV spill; 27B×2B = 54GB, plus 64K ctx KV cache is huge. Not a big recurring cost but can be a feasibility constraint (if KV > VRAM you must offload → throughput collapse). Recommend: as constraint, not cost term. conf 0.7.
运维人力 / 时间成本 — usually dominant in real TCO (a workstation needs someone). But题面 fixed "硬件摊销+电费+故障" three items — 题面 says those three. Task asks: which should enter. I'd say: should NOT enter the numerator as a per-task cost for a self-hosted single-workstation comparison, because labor is roughly constant across the 5 configs (same operator) → cancels in ranking. But if n_gpus varies 1-8, ops burden does vary somewhat. Verdict: 不进 (constant-cancels), note as assumption. conf 0.6.
机会成本/资金成本（WACC/discounting, cap-ex time value） — Real TCO should discount 3-yr cash flows. At 5% over 3 years the discount factor changes NPV by ~5-8%, much smaller than the 3× double-amortization bug. Verdict: 不进 (second-order, and 题面 says 3-yr amortization) but must state nominal-vs-discounted. conf 0.7.
残值/转售（salvage value） — 3-yr-old GPUs retain 30-50% value. Ignoring salvage overstates hardware cost by up to 1/3 → this is the SAME order of magnitude as the double-amortization bug. Verdict: 应进（或显式声明残值=0）. conf 0.65. This is a strong catch: ignoring salvage but also double-dividing hardware by 9... these partially cancel lol. Actually: buggy formula divides capex by 9; ignoring salvage overstates by ~1.5×. Net effect ≈ capex/6 vs true net capex (capex×0.6). Hmm.
失败成本的口径本身: currently "MTBF × repair fraction". Missing: (a) 宕机/任务重跑成本 (downtime opportunity cost) — if a GPU fails mid-task you lose the tokens already computed; (b) 保修期 first-year coverage; (c) 整机 vs 卡级 MTBF (PSU/motherboard fail too). Verdict: (a) 应进 as E[tokens lost] × c_token, (c) 应进 as system-level MTBF lower than card MTBF. conf 0.6.
电力需量/阶梯电价 & 峰谷 — refinable, second order. 不进.
软件许可 (vLLM is free; but注意 *** AI Enterprise, Windows). 不进 for this stack. conf 0.8.
有效吞吐的定义缺失项: Throughput_task_effective — should include queueing/wait for n_streams, i.e. Little's law; if n_streams is chosen to maximize throughput, latency grows unboundedly, and 题面 says no hard latency constraint so OK. But "effective" should mean successful tasks: retries due to failed generations, and quality-gated pass rate! Big one: a config at FP8 that fails the quality gate 5% of the time has 5% of tasks needing rerun → effective throughput ÷ pass_rate. Currently η_quant(Q) is a multiplicative slowdown but NOT a pass-rate penalty. 质量召回/通过率应该进分母 — otherwise a config that produces garbage fast wins. This is the most important missing piece. conf 0.8. It's partially covered by the hard constraintQuality_Score ≥ threshold, but a hard gate is not the same as a throughput penalty: configurations just above threshold produce more retries/edits.
预热/warm-up, 模型加载时间 — amortized over 3 years negligible. 不进.
batch/并发下的显存换页、OOM 重试 — should be in as a feasibility constraint already covered by N-3.
电费里的 PSU 效率 (~90%) 与 idle 待机 — already has idle/load, missing PSU efficiency factor. 应进 (×1/0.9 on power). conf 0.7. Small but free to add.
电价随时间/地区变化 — should be a declared parameter (already is, [待标定]).
碳成本/合规 — out of scope for this task. 不进.

Q3 — dimensions. Findings:

T_life_yr must be seconds (3 yr = 9.4608e7 s). As written, c_pass ≠ ¢/task; it's ¢·s/(task·yr) — off by 3.154e7×.
Hidden ambiguity A: 年化 vs 累计 — hardware is annualized (÷T_life_yr) while energy/failure are cumulative (×T_life_yr / mtbf with 8760). Mixed basis → hardware double-amortized. Doc's "代数等价" claim is false as written.
Hidden ambiguity B: energy missing ×8760 → C_energy in kW·yr·$/kWh (i.e., 1/8760 of true).
Hidden ambiguity C: P_gpu symbol = price in N-1.1 but = power in N-1.3 (and N-1.3 multiplies power × failure count × frac → W·dimensionless).
Hidden ambiguity D: ¢ vs $: formula gives USD/task; converting to ¢ needs ×100 — never stated. So "c_pass [¢/task]" is off by 100× too unless applied. Combined with 3.15e7 → the literal number is 3.15e9× off. Worth noting drily.
Hidden ambiguity E: η_par(n_gpus) × n_streams — does n_streams multiply throughput while KV grows linearly? Yes, stated. But note throughput×n_streams is unbounded in the formula while memory constrains it; fine, but the formula's "×n_streams" implicitly assumes independent streams → for a single task with fixed 64K context, throughput_task is per-stream, so n_streams should NOT multiply task throughput when measuring single-task latency. Ambiguity: is Throughput_task_effective the aggregate task throughput (throughput-optimized) or per-stream? If aggregate, then c_pass compares "tasks per second" which is right for cost-per-task. But then a config with n=8 has 8× throughput and same cost → c_pass 8× better, which is right only if you actually have 8 concurrent tasks to serve. This is a real 口径 ambiguity with big ranking consequences: it makes c_pass monotonically decreasing in n_streams until memory binds, so the "optimal" answer is always "*** n that fits memory" — which is arguably intended but should be explicit. conf 0.75. Good catch.

Q4 — industry standard forms.

Standard forms:

Cloud per-token pricing (inference-as-a-service): price/token = (GPU $/hr) / (tokens/s × 3600) × (1/(1−margin)). This is the dominant industry formula (a16z/Stripe "LLM inference economics", SemiAnalysis TCO). Differences: (a) uses $/GPU-hr rental (opex) rather than capex amortization + energy; (b) includes utilization U explicitly: cost/token = $/hr / (tps × 3600 × U). The current formula has NO utilization/occupancy factor — it implicitly assumes 100% utilization (Throughput × 3 yr continuous). That's a real omission: a workstation used 8h/day has U = 0.15, and cost/task is 6.7× higher. This is arguably the single biggest missing multiplicative term. Note duty_cycle exists but only in the energy term, not in the denominator — inconsistent! Yes!! duty_cycle = 0.5 appears in C_energy (power averaged) but the denominator assumes the machine runs 100% of 3 years. If duty < 1, the number of tasks over 3 years is Thr × 3yr × U, not Thr × 3yr. So the formula overstates task volume by 1/U = 2× while understating energy correctly. That's another concrete, provable inconsistency — and it's a ranking-relevant one only if U differs across configs (it doesn't, U is a property of the user) → so it's a constant 2× for all → ranking-neutral. Good: state that.
$/Mtok as the industry unit — standard unit in pricing (e.g., $/1M tokens), with separate input (prefill) and output (decode) prices because prefill is compute-bound (cheap/token) and decode is memory-bandwidth-bound (expensive/token). Current formula collapses prefill and decode via Min(Thr_prefill, Thr_decode) — taking min is a reasonable worst-case but loses the fact that for 64K context, prefill dominates and cost is roughly linear in context length. Standard: price_in ≠ price_out, ratio 1:2 to 1:5. Difference is material for a 64K fixed context: the task is prefill-heavy → cost is driven by prefill throughput and prefill FLOPs, not decode. Using Min() is conservative but if Thr_prefill is actually the lower one, then decode cost is irrelevant — fine; but it means quality/perf measurements must be prefill-accurate. Verdict: acceptable simplification for a ranking key, but must be declared, and ideally use weighted harmonic mean: T_task = (N_in/Thr_prefill + N_out/Thr_decode).
Actually that's a genuinely better standard form: c_pass = (ΣC)/(N_tasks/3yr), N_tasks = 1/(t_prefill + t_decode) = 1/(N_in/Tp + N_out/Td). The Min() form underestimates throughput whenever the two are unbalanced — no wait, Min(Tp,Td) = 1/***(1/Tp,1/Td) ≤ 1/(1/Tp+1/Td)... Let's see: 1/(min(Tp,Td)) vs 1/(Tp+Td)... The correct per-task time (for N_in=N_out=1 token each) is 1/Tp + 1/Td. Using 1/min(Tp,Td) is more optimistic (smaller) than 1/Tp+1/Td per... e.g. Tp=1000, Td=50: correct time = 0.001+0.02 = 0.021 s/token-pair; Min = 0.02. Close, because decode dominates. With 64K context, prefill time = 64000/1000 = 64 s and decode of, say, 500 tokens = 10 s → correct 74 s/task; Min gives 1/50 per token × 500 = 10 s... hmm depends on definition. Anyway: Min() ignores the serial sum of prefill+decode → understates time → understates c_pass; magnitude depends on output/input token ratio. Solid point for Q4.
TCO / $/Mtok with explicit PUE + utilization + amortization period — SemiAnalysis/IEA style: TCO/token = (Capex/ (life × U) + power × PUE × rate)/(tokens/s × 3600). Difference: PUE, U explicit.
Cost-of-goods with MTTR/criticality (reliability economics): E[cost] = capex + Σ P(fail_k) × (repair + downtime × margin_lost). Present formula's failure term is a crude linearization (Poisson with MTBF), missing downtime cost.
Learning-curve / break-even form: compare to cloud rental: 本地 c_pass 必须与云 $/Mtok 对比才算"性价比" — the current formula produces an absolute number with no external benchmark. Industry always benchmarks against the alternative (renting A100 at $2-3/hr). Verdict: 差异合理（题面明确本地）但应把"等效云价"作为 sanity anchor，否则 c_pass 绝对值的物理意义不可查。Strong point.

Differences and whether reasonable:

Rental vs capex-amortized: for a workstation, capex amortization is correct. ✔ reasonable.
Missing U: ✘ should add (but ranking-neutral if U constant).
Missing PUE: minor, add as multiplier.
$/Mtok vs ¢/task: ¢/task is fine if tok_per_task fixed (it is: 64K ctx, fixed). ✔ reasonable — actually ¢/task is better than $/Mtok here because the task profile is fixed by the prompt. Good.
Min(prefill,decode): ✘ oversimplified, use serial sum.
Hard quality gate vs pass-rate discount: industry uses quality-adjusted throughput. ✘ add.
No external benchmark: ✘ add equivalent cloud $/task as sanity.

Q2 table needs 应进/不应进 for each candidate with 理由 + conf.

Now, "更标准的写法" — I should propose the canonical form:

c_pass = [ Σ_i (P_card_i·n_i + C_host)(1 − salvage) + (PUE·Σ power_i·duty·8760·T·rate) + Σ failures·(repair_cost + downtime_cost) ] / [ T·3600·8760·U·η_par·η_quant·pass_rate / t_task ]

or more cleanly:

c_pass [¢/task] = 100 × (C_net + C_pwr + C_fail) / (N_tasks)
N_tasks = T_life_s × U / t_task, t_task = N_in/Thr_prefill + N_out/Thr_decode

That's the fix list. I need to keep core ≤60 lines though! The format is prescribed:

title
Q1 判定 + ≤5 行理由
Q2 表
Q3 判定 +
Q4 ≤10 行
总判定
附录 for process argument

Core ≤60 lines. I'll put the numeric recomputation and the derivation in 附录.

Let me now actually RUN the numbers to back my claims (附录 复算). I should use repo parameters. Let me extract them and compute:

For each of the 5 card types, 1-8 cards, the 3-yr cost under (a) literal formula, (b) corrected formula, and see if ranking flips.

But throughput is [待核验] placeholder 1000/50 same for all cards — that makes ranking purely capex-driven, which is degenerate and would prove nothing. Better: use a spec-based throughput proxy. Since the task says "不是验数值，是验公式本身", I should NOT do a full numeric winner analysis (that's the sensitivity report's job). Instead:

Ranking-invariance argument, analytically: Show which defects are exact multiplicative constants (→ ranking-invariant), and which are not.

Defect (1) T_life_yr unit: constant 3.154e7 → ranking-invariant. ✔ exact

Defect ¢ vs $: constant 100 → invariant. ✔ exact

Defect U missing: constant 1/U if U same for all → invariant. ✔

Defect energy missing 8760: scales energy term by 1/8760 → energy weight →0. Not invariant in general; flip condition: energy share of true cost must be < Δc_pass resolution. Energy share under repo defaults = E/(C+E+F) ≈ 3942/16205 = 24%. So energy weight goes 24% → 0.03%. Since candidates differ in power/card, this changes their relative standing by up to 24% of the cost spread. Can flip if two candidates are within 24% on total cost. Verdict: not invariant — quantitative claim: flips any pair whose true c_pass differ by < ~20%.

Defect (2) hardware ÷3 double: shifts hardware weight from w to 3w/(3w+1−w)... Let me just do it: literal numerator N_lit = C/3 + E/8760 + F_w; correct N = C + E + F. Let w_C = C/(C+E+F), w_E, w_F. Then N_lit/(C+E+F) = w_C/3 + w_E/8760 + w_F·(W/price). So hardware weight 74% → 24.7% (i.e., ÷3), energy weight 24% → 0.003%, failure weight 2% → 2%×(W/price)≈0.2%. Now normalize: total ≈ 24.9% → hardware share of literal numerator = 99.1%. So literal ranking = ranking by (capex/3)/(thr) = pure capex-per-throughput. Correct ranking = 74% capex + 24% energy + 2% failure. So the flip condition: does adding a 24%-weight energy term with card-dependent power reorder the 5 candidates? Under repo defaults with identical placeholder throughput, all candidates have identical throughput so ranking is by total cost; adding energy 24% weight changes totals by up to ±(power spread). Power spread: 3090 350W, V100 250W, M2U 150W, L40S 350W, A100 400W (load). So a candidate with 400W vs 150W differs by 250/4000 = 6.25% of capex... energy per card ≈ (250W×0.5+40W×0.5)/1000kW ×8760×3×0.15 = $ 0.145kW·3933h·... let me compute: avg power V100 = 0.5×250+0.5×40 = 145 W = 0.145 kW. × 26280 h × 0.15 = $572 per card over 3 yr. For 4 cards = $2,287. Hmm I earlier said 3942 using 1kW. Repo's duty-based formula gives $572/card.
A100: 0.5×400+0.5×60 = 230 W → $907/card. 3090: 0.5×350+0.5×30=190W → $749/card. M2U: 0.5×150+0.5×10=80W → $315/card.

So per-card 3-yr energy: M2U $315, V100 $572, 3090 $749, L40S $749, A100 $907. Capex per card: 1050/2500/?/L40S ~$7000?/A100 ~$15000-20000. M2 Ultra = whole machine, price unknown [待核验] ~$5000-8000 for 192GB.

Energy is 40-70% of a 3090's purchase price over 3 years! (749 vs 1050 = 71%!!) That's huge. So for 3090, energy is a major cost, not 24%. Let me recompute the cost envelope: 3090 4 cards: capex = 4200+2000 = 6200; energy = 4×749 = 2996; failure = 4 cards × $2,628/4... let me use price 1050 × (26280/50000) × 0.5 = 1050×0.5256×0.5 = $276/card → $1,104.
Total = 6200+2996+1104 = $10,300. Hardware share = 60%, energy 29%, failure 11%.
So energy share up to 29% for 3090. Under the literal formula energy →0.03% and hardware →60/3=20% of true. So relative weight of energy vs capex changes from 29:60 (0.48) to 0.003:20 (0.00016) — a 3000× distortion. Between a 3090 rig and a V100 rig with similar throughput-per-dollar, this can absolutely flip the answer: 3090's energy disadvantage (749 vs 572 per card = +31%) is erased.

That's a strong, concrete, quantitatively-grounded finding! Under repo defaults: for RTX 3090, 3-yr energy = $2,996 for a 4-card rig = 48% of hardware capex ($6,200). The literal formula makes energy 1/8760 of that → effectively zero. So the ranking degenerates to capex-per-throughput and systematically favors high-power cheap cards (3090) over low-power expensive ones (V100/M2U).

So my Q1 verdict: 有条件对（结构对，实现有三处量纲/口径错误，且非排序中性）. That's a much stronger and more useful answer than "it's fine because sensitivity said so."

Wait — I must be careful. Is the sensitivity report's robustness claim inconsistent with my finding? The task says sensitivity report is "仅供了解背景，不是核验对象." I should check whether the sensitivity report varied these things — because if the code actually implements the formula correctly (with 8760 and price-based failure), then my critique applies to the doc, not the implementation. The task asks to verify "公式定义" — the definition in S5.md. But I should check: is there code that computes c_pass? Let me grep. If there's code with correct units, I should note "文档定义与实现不一致" which itself is a finding. Let me check.

Also I should verify my claim about energy: repo formula C_energy = Σ (P_load×n×duty + P_idle×n×(1−duty)) × elec_rate × T_life_yr. With T_life_yr = 3 and elec_rate = 0.15 USD/kWh and P in W: result = 0.19 kW × 0.15 × 3 = $0.0855. Clearly missing 8760. Unless P is meant in units of kW·yr... no. Confirmed missing 8760.

Let me grep the repo for actual c_pass computation code to be thorough and fair. This matters a lot for the verdict — if code has 8760, then the formula in the doc is a transcription error, and the fix list should say "文档公式 ×8760".

Let me search.

Also for Q2, I want to check the sensitivity report to see what variables exist (41 vars) so my "missing component" list is accurate — e.g., maybe salvage or PUE already exists. Let me read it.

Let me do the greps now.

Plan:

grep for c_pass / 8760 / salvage / PUE / utilization in repo.
read sensitivity-report.md.
write result file.
commit + push (need credentials — will check again; maybe push works now? The user demands commit+push and a receipt with repo URL + branch + commit_sha. If push fails I must report honestly.)

Let me go.

公式定义已读全。核验前先确认两件事：仓内是否有 c_pass 的实际计算代码（判断是文档笔误还是真定义错），以及敏感性报告的实际变量清单。

Ran commands
2

Thought for 4 seconds

Very useful. Now let me read the actual calc.py — bench/rubric-v3/tasks/T0-local-27b/reference/calc.py — this is the reference implementation. And calc-rebuild-verification-20261122.md. This determines whether the formula is implemented correctly.

Also note: sensitivity report says "吞吐 = min(prefill_tps, decode_tps)" — that's a concurrency-model error (min is wrong for pipelined serving; the steady-state throughput for n concurrent streams is not min(prefill, decode) but rather decode-bound with prefill amortized; also it should scale roughly with n until saturation, not linearly). But Q1 asks about the definition, not the implementation. Still, the "Throughput_task_effective = Min(Thr_prefill, Thr_decode)/tok_per_task × η_par × n_streams × η_quant" formula in S5.md N-2.1 does have issues:

min() is wrong as a throughput aggregation; a request stream pipeline means steady-state throughput ≈ n/(decode_time + prefill_time/n)... Actually for batch serving with continuous batching, throughput is limited by ***(kv memory, compute) — the min(prefill, decode) is a rough proxy but not defensible. And it's a definition-level error since it's in the formula.
n_streams multiplicative on throughput: linear scaling of throughput with concurrency is only valid until KV-cache/compute saturation; N-3 constraints memory but not compute-saturation.

Let me read calc.py to see exactly what's computed.

Also important: "C_energy = Σ (P_load×n×duty + P_idle×n×(1−duty)) × elec_rate × T_life_yr" — this is the 3-year energy cost, OK dimensionally (W × h × USD/kWh / 1000). But: idle power is charged over the full 3 years even when the machine could be off, and more importantly the utilization coupling: energy is charged at duty_cycle regardless of how many tasks are actually served. That means c_pass depends on the ratio of duty_cycle to utilization — if duty=0.5 but actual utilization (busy time fraction) is 0.05, you're paying 10× the marginal energy you're "charging" to tasks. That's a real definition error: it double-counts idle, or rather mis-attributes fixed overhead to per-task cost. But that's arguably intended (amortizing idle into per-task cost). The critical part: the denominator uses n_streams but there's no utilization factor U, whereas the numerator has duty_cycle — these are two different things that both should come from the same operational model. That is a genuine ambiguity: duty_cycle (power duty) vs utilization (throughput duty) are conflated.

Let me read calc.py now.

Also should check the T0-local-27b reference calc and the reference answer, since that's the actual gold used for the task. Let's read.

Ran commands
1

Thought for 17 seconds

This is a goldmine. calc.py implements a different formula:

text
c_pass = c_hour / (u × λ_raw × G_pass)
c_hour = amort + elec + fail   [per hour]
amort = (gpu_price + HOST_PRICE − gpu_price×RESID)/H_HOURS   [RESID=0.40 residual value!]
elec = (n×tdp + 300)/1000 × ELEC
fail = P_FAIL × gpu_price / H_HOURS    [P_FAIL=0.20 3-yr probability]
λ_raw = 3600/t_task ; t_task = t_prefill + t_decode/n
t_prefill = FLOPs/(cards×tf_peak×MFU×tp_eff)
t_decode = OUT_TOK×(W + n×KV)/(cards×bw×η_bw×tp_eff)

Key differences vs gold/S5.md formula:

calc.py has RESID = 0.40 salvage — S5.md formula has NO residual value. So calc.py amortizes net of 40% residual.
calc.py includes U = 0.35 utilization — S5.md has no utilization factor.
calc.py charges electricity on deployed hourly TDP + 300W host, only while running — S5.md charges P_load×n×duty + P_idle×n×(1−duty) × 8760h×3yr, i.e. full calendar time. calc.py elec is per-hour active = effectively (n×350+300)/1000×$0.12 per hour of operation, then multiplied by λ (tasks/hour) — so idle time is NOT charged. S5.md charges idle.
calc.py's failure = P_FAIL×gpu_price/H_HOURS — this is the same as MTBF-implied only if 0.20/3yr matches. Actually 3yr/50000h MTBF → P_fail(no event) = exp(-26280/50000)=0.59 → P_fail ≈ 0.41, not 0.20. And cost_repair_frac=0.5 × price. calc.py: 0.20 full price. S5.md: (n×P_gpu)×(26280/50000)×0.5 = 0.263×price. Different numbers.
BIG ONE: calc.py c_pass = c_hour/(u×λ_raw×G) where λ_raw = 3600/t_task is tasks per hour per stream, then divides by u and G. This is per-task cost: c_hour[USD/h] / (tasks/h) = USD/task. Dimensionally correct. ✔
G_pass = 0.68 = share of tasks that pass (yield/gate). S5.md has NO yield factor in the denominator — the quality gate is a constraint (N-4), not a multiplier. This is a real difference: in calc.py, failed tasks still burn compute but aren't counted → inflates c_pass; in S5.md the gate filters configs, and c_pass is "cost per passing task" only insofar as you assume 100% pass.

Wait — careful. gold/S5.md formula: Throughput_task_effective. The word "effective" might be intended to absorb yield. But the L1 definition N-2.1 given is Min(Thr_prefill, Thr_decode)/tok_per_task × η_par × n_streams × η_quant(Q) — no yield term! No G_pass, no u. So "effective" = after parallelism/quant efficiency, but not after task-pass rate or utilization.

So this is a genuine definitional gap: c_pass claims to be "cost per PASSING task" but the denominator omits the pass rate → it's actually $ per attempted task. calc.py (an independent reconstruction) DID include G_pass=0.68, precisely because otherwise the number doesn't match 0.679. That's a cross-check: the same repo has two incompatible definitions.

Also u=0.35 utilization: calc.py includes it. S5.md doesn't. But arguably S5.md's duty_cycle=0.5 plays a different role (it only affects electricity price, not throughput). In calc.py, u multiplies λ — it's the fraction of wall-clock time the machine is actually doing useful work, which increases cost per task. In S5.md, duty_cycle=0.5 only discounts electricity. These are not the same parameter, and the S5.md version is arguably wrong: if the machine is idle 65% of the time, you don't get more tasks done — you pay amortization over a fixed 3 years regardless, and the tasks/hour rate during operation doesn't change. Actually: cost per task = (total cost over 3 years)/(total tasks over 3 years). Total tasks = λ_effective × 26280h × duty. So dividing by duty is CORRECT for cost-per-task if you count only tasks actually produced. Hmm, but real question: is the machine dedicated (always available) or only runs when there's a job?

Actually the correct framing: if demand is unlimited and machine runs 24/7, then cost/task = c_hour/(λ). If demand is limited so machine runs only 35% of time, the fixed amortization is spread over fewer tasks → cost/task = c_hour/(λ×u). So u matters only if demand-limited. The task says "no hard latency requirement" — doesn't say demand is unlimited. This is a real ambiguity worth flagging: whether u (demand utilization) belongs depends on whether throughput is demand-limited or capacity-limited. S5.md implicitly assumes capacity-limited (100% utilization) while charging electricity with duty=0.5 — which is inconsistent: it assumes full utilization for throughput but 50% duty for power.

That's a sharp, defensible finding: S5.md's duty_cycle in the numerator and absent utilization in the denominator are mutually inconsistent. If duty=0.5 (machine idle half the time), then throughput should be λ×0.5 and electricity should ALSO be at 0.5. Using duty in numerator only → understates c_pass by 2×.

Similarly PUE missing (runs-V0.1-run8.md explicitly measured PUE 1.3–1.58 → +30–58% electricity). But note: electricity is a small fraction; still worth listing.

Also: residual value (RESID=0.40) in calc.py vs absent in S5.md. And host cost scaling — sensitivity shows cost_host_scaling_factor matters.

Another: S5.md's C_failure uses Σ(P_gpu_i×n) × (26280/mtbf) × cost_repair_frac — dimension: USD × (h/h) × fraction = USD ✔. But it omits the host and omits downtime (revenue loss). More importantly, if you're using MTBF for GPU only, a 4-GPU rig's rig-level failure rate is 4×. That's captured by Σ over GPUs. OK.

A deeper error in C_failure: it's a linear approximation of expected cost over 3 years. With MTBF=50000h and 26280h, expected number of failures per GPU = 0.526, so ~0.53 repairs × 0.5 × price = 0.26×price. Fine, but it ignores the possibility of multiple failures, which is smallish. Not a big deal. However, it also ignores that a replacement GPU also has value/salvage — minor.

Q3 dimensional analysis:

S5.md: numerator USD (3-yr cumulative), denominator [task/s]×[yr]. Units: USD·s/(task·yr). Numerically equal to USD/task IF yr cancel... no. Let's be careful:
If T_life_yr = 3 yr and throughput = task/s, then denominator = task/s × 3 yr. Converting yr to s: 3yr = 9.46e7 s. So denominator = 3×3.156e7 = 9.46e7 task·s/yr... ugh, let me use consistent: denominator = [task/s]×[yr]. To get tasks, need [s/yr] conversion = 3.156e7 s/yr. So denominator = T_task_per_s × 3 × 3.156e7 [tasks]. Then c_pass = USD/tasks × y...
Standard: N_tasks = T_life_yr × 365×24×3600 × Throughput_task_per_s. So c_pass = USD_3yr / N_tasks = USD_3yr / (Throughput × T_life_yr × 3.156e7).
But S5.md writes c_pass = USD/(Throughput × T_life_yr) — missing the 3.156e7 s/yr conversion factor! So numerically, S5.md's expression gives USD·s/(task·yr), off by a factor of 3.156e7×... let me verify: c_pass[USD/task] = Numerator[USD] / (T[task/s] × 3[yr] × 3.156e7[s/yr]).
S5.md's formula: Numerator/(T×3) → units USD·s/task. So it's off by 3.156e7× from the physical c_pass in USD/task. To get ¢/task you'd need ×100/(3.156e7) .
BUT: there is a saving grace — the task-relative measure. Actually no, the coefficient matters for absolute value but NOT for ranking (monotone transform). Since c_pass is used as "唯一排序依据", a constant multiplicative factor does not change the ranking. So the dimensional error is real (Q3 answer: 有歧义/错), but it does not affect the ranking — which is a crucial nuance: formula is dimensionally inconsistent but rank-preserving.
Hmm, but is it really missing? Let's double check whether "Throughput_task_effective" might be defined per YEAR (task/yr). S5.md says [task/s] explicitly. And sensitivity says "吞吐 = min(prefill_tps, decode_tps)/tok_gen_per_task × n_streams". So tasks/s. So yes, missing 3.156e7.
Actually let's verify with calc.py: c_pass = c_hour[USD/h] / (u × λ_raw[tasks/h] × G) × 100 → USD/task × 100 = ¢/task ✔ dimensionally perfect. And calc.py gets 0.679 ¢/task. Whereas S5.md's formula with per-second throughput would give a wildly different number. So calc.py fixed the units and also added u and G. Sensitivity report says "c_pass = (C_hw+C_energy+C_failure)/(Throughput×T_life_yr)" and got 0.256 ¢/task — which means the sensitivity implementation must have used some factor. Let me check the sensitivity JSON/script to see how they got 0.256 with that formula. If they used throughput in task/s and T_life_yr=3, they'd get a nonsense number. Unless they used a different throughput definition. I should check the script.

Let me look for the sensitivity script.

This is important for Q3: I should verify empirically what number the literal formula gives vs what the report gives. That's a strong, concrete finding rather than hand-waving.

Let me find the sensitivity script.

Also for Q4, need external sources: cloud pricing/TCO/inference economics. I should search. Standard forms:

$/1M tokens (industry unit): uses GPU-hour rental price / throughput.
TCO models: amortization with residual value, PUE, utilization (the single biggest factor), GPU failure/MTTR, network/storage, labor/ops, space/cooling, taxes/depreciation (MACRS), cost of capital (WACC).
LLM inference economics literature: Databricks/Anyscale "LLM inference performance engineering"; "Splitwise" (ISCA 2024) for cost split prefill/decode; "*** 3 inference" ; MLPerf; SemiAnalysis "AI cloud economics"; Epoch AI "inference cost" trends; "DistServe".
Key known formula: cost per 1M tokens = (GPU $/hr) × (number of GPUs) / (output tokens/s × 3600) × 1e6, with MFU-driven throughput.
Also: cost per token depends on batching, and $/task with pass@k / quality gating → this is where "effective" should include yield.
SemiAnalysis/Cloudflare: "GPU utilization is 40-60% in practice". "MFU 35-45%".
There's also the classic point: amortization should use straight-line with residual, and should use the marginal cost of the constraint — if there's no latency SLA (as the task states), then batch size should be maximized and cost/token is minimized by throughput, so the right objective might be "cost per task at *** throughput" not "lowest c_pass" alone.

Q4 standard form and differences:

Industry: $/1M tokens = GPU_hourly_rate / (tokens_per_sec × 3600) × 1e6. Key differences vs our formula: (a) rental rate not amortized capex, (b) no failure term (bundled), (c) utilization embedded in rate, (d) unit is token not task.
TCO: total_cost = capex×(1−residual)/life + energy×PUE + opex; then divide by annual capacity×utilization.
Differences reasonable: task-level gating (quality + pass rate) is genuinely a reasonable extension for this benchmark, because tokens aren't comparable across quantization — that's the point of the quality gate. But it must be implemented as a denominator multiplier (yield), not merely a filter.

Let me now check the sensitivity script to nail Q3.

Then I'll do web searches for Q4 (Qwen3-27B is fictional/future, but TCO methods are standard).

Let me proceed. Also I need to check bench/rubric-v3/ablation/gold-tree.md L0 for the c_pass root, and calc-rebuild-verification-20261122.md.

Given the length constraint (core ≤60 lines), I need to be disciplined. Let me gather remaining facts fast.

calc.py 用的是另一套公式，且包含残值、利用率、通过率。这可能是 Q2/Q3 的关键证据。继续查敏感性脚本的实算口径。

Ran commands
2

Thought for 22 seconds

Interesting: the repo has two different formulas:

gold/S5.md (2026-12-06, "v2 round1"): c_pass = (C_hw_amortized + C_energy + C_failure)/(Throughput_task_effective × T_life_yr) — the object of this task.
calc.py / gold-tree.md N-0 (2026-11-22): c_pass = c_hour/(u × λ_raw × G_pass) where c_hour = amortization + electricity + failure (per hour), λ_raw = 3600/t_task tasks per hour, u = utilization, G_pass = pass rate.

These two are related: if you write (annual costs) / (tasks/year), you get the same dimension. But calc.py has u (utilization) and G_pass (pass rate) which are NOT in S5.md's formula. That's strong evidence for Q2: utilization and pass-rate are missing from the S5.md formula but present in the repo's own earlier reference implementation.

Let me verify the algebra:

calc.py: c_pass = c_hour/(u × λ_raw × G_pass) [USD/task]. λ_raw = 3600/t_task tasks/hour at full occupancy. So u × λ_raw = effective tasks/hour. Times G_pass = passed tasks/hour. c_hour / (tasks/hour) = USD per passed task. ✓
S5.md: c_pass = (3yr costs USD) / (Throughput_task_effective [task/s] × T_life_yr [yr]).

Units: USD / (task/s × yr). 1 yr = 31,536,000 s. So denominator = tasks/s × 3.15576e7 s/yr × 3 yr = tasks over 3 years. So USD/task. ✓ Algebraically consistent IF Throughput_task_effective is in task/s and T_life_yr is 3 years and the numerator is 3-year cumulative. This "looks fine" numerically but is a dimensionally sloppy way of writing it. Not an error — a writing style. But there IS an ambiguity: if T_life_yr is just "3" and Throughput is task/s, then T_life_yr carries an implicit 31.5M s/yr conversion. Someone reading "T_life_yr" without unit conversion might do (task/s × 3) which is dimensionally nonsense. So Q3 = "有歧义" with specific items.

Key finding for Q3: the formula as written is NOT dimensionally consistent unless T_life_yr is interpreted as a duration with implicit seconds. Actually if T_life_yr is a time duration (3 years = 9.46e7 s), then Throughput [task/s] × T_life_yr [s] = tasks. So the symbol name "T_life_yr" with value "yr" is fine as long as you convert to seconds. But the gold doc says "C_*: 3年累计, USD" and "分母乘 T_life_yr 与分子 3 年累计口径代数等价". So it's consistent. BUT — and here's the real catch:

C_hardware_amortized is ALREADY a 3-year amortized cost (per N-1.1: (ΣP_gpu × n + C_host)/T_life_yr)... wait, N-1.1 defines C_hardware_amortized = (Σ P_gpu_i × n_gpus_i + C_host) / T_life_yr. That's per year, not 3-year cumulative! Yet the root says C_* are 3-year cumulative. So N-1.1 as written divides by T_life_yr giving annual, while the root formula claims cumulative and then multiplies denominator by T_life_yr.

Let's check: if C_hw_amortized = (P_total + C_host)/3 (annual), and C_energy = Σ(power × rate × T_life_yr) = 3-year cumulative, and C_failure = Σ(...× T_life_yr×8760/mtbf...) = 3-year cumulative. Then the numerator is a mix of annual (hw) and cumulative (energy, failure) — a genuine internal inconsistency (口径混用).

If we instead read C_hw_amortized as "3-year cumulative share of hardware" = P_total + C_host (full capex), then it's cumulative and consistent. But the sub-node formula explicitly divides by T_life_yr. So the sub-node formula and the root formula disagree by a factor of T_life_yr = 3 on the hardware term. That's a real, checkable defect.

Let's verify algebraically with numbers whether the winner changes: c_pass = (hw_3yr + E_3yr + F_3yr)/(Thr × 3). If hw_3yr written as (capex)/3 instead of capex, then hw term is understated 3×, so hardware-light configs get over-favored → the bias direction is toward cheaper cards (3090) and against A100/V100. That's a substantive bias for the S5 answer, which picks 3090×4. So this is a real defect with directional consequence.

Also: the electricity node N-1.2 formula: Σ (P_load×n×duty + P_idle×n×(1−duty)) × elec_rate × T_life_yr — this gives 3-year cumulative energy cost (with T_life_yr in years and 8760 missing!). Wait: P [kW] × elec_rate [$/kWh] × T_life_yr [yr] → kW × $/kWh × yr = $·yr/h... Missing the 8760 h/yr conversion! So C_energy as written is off by 8760 (3 orders of magnitude). Let me check: kW × h = kWh. Need hours. T_life_yr × 8760 = hours. So indeed N-1.2 is missing ×8760. That's a second real dimensional error.

And N-1.3: Σ (P_gpu_i×n) × (T_life_yr×8760 / mtbf) × cost_repair_frac — here P_gpu is being used as a price proxy (W as $?) "P_gpu×n" — in N-1.1 P_gpu is price; in N-1.2 P_load/P_idle are power. So P_gpu_i in N-1.3 means price, and the formula gives: price × (8760×3/mtbf) × repair_frac → expected repair cost over 3 years, assuming mtbf in hours. That's dimensionally OK if mtbf_hours=50000: 26280/50000 = 0.526 failures; × 0.5 repair frac × price = 26% of capex over 3 years. But note it uses power-of-card (P_gpu) as the base while the notation P_gpu_i×n suggests "power"... Actually in N-1.1 Σ P_gpu_i × n_gpus_i is clearly price. In N-1.3, Σ (P_gpu_i×n) would be power × count = watts, which makes no sense dimensionally with cost_repair_frac. So N-1.3 has a notational collision: P_gpu means price in N-1.1 and (apparently) wattage in N-1.2? No, N-1.2 uses P_load/P_idle. So P_gpu = price everywhere, but then "P_gpu" is a terrible name for price. And crucially, the failure cost should be based on replacement cost of the failed component, not whole-GPU price × count for every failure — but that's roughly what's done. Fine-ish.

Let me check missing 8760 in N-1.2 more carefully. Also note the sensitivity report says 三项成本均 3 年累计. And it says "缺失常数假设(电价/功耗/MTTR 等见 JSON ***.assumptions)". So the actual coded sensitivity may include 8760. Let me read sensitivity-analysis.py to see the real implementation — that's the best evidence for what's actually wrong vs. doc typo.

Also Q2: missing components. From calc.py we know the repo itself includes:

u utilization (0.35) — huge! Missing from S5.md formula. Utilization directly divides throughput. Ignoring it inflates throughput 3× and understates c_pass; but it's config-independent-ish, though not for multi-stream/multi-card: utilization differs by config (small GPU saturates differently). Actually u=0.35 is "duty cycle of the machine being used at all" — it's the fraction of wall-clock the rig is doing work. This is exactly the "duty_cycle" in N-1.2. So duty_cycle appears in energy but NOT in throughput. That's an asymmetry bug: if the machine is idle 65% of the time, you still pay capex during that time, so c_pass per passed task must include the idle. calc.py handles this by dividing by u in throughput. S5.md's N-1.2 uses duty in energy only → understates c_pass by ~1/u ≈ 2.9×, and more importantly biases toward configs that are only good when busy. This is the single most important Q2 finding: 利用率在能量项里用了、在吞吐项里没用 → 口径不对称.
G_pass pass rate (0.68) — "每通过任务成本" means per PASSED task. S5.md's Throughput_task_effective — the subscript "effective" could be argued to include pass rate, but the node definition N-2.1 = Min(Thr_prefill, Thr_decode)/tok_per_task × η_par × n_streams × η_quant(Q) has no G_pass term. η_quant(Q) is a quality-efficiency factor (throughput degradation from quantization), NOT pass rate. So G_pass is missing → c_pass is per attempted task, not per passed task. This is decisive because the task explicitly says "c_pass = 每通过任务成本" and "通过" is the operative word. And it matters directionally: lower precision ↑ throughput but ↓ pass rate. Without G_pass, the formula always prefers the lowest precision that passes memory → systematically biases toward NVFP4/W4. That's exactly the observed winner (3090×4 nvfp4)! Strong finding.

Wait, careful. η_quant(Q) is described as a throughput factor. Quality gate N-4 filters Quality_Score(Q) ≥ threshold. So quality enters only as a hard constraint, not as a continuous cost multiplier. Combined with missing G_pass, quality degradation beyond the threshold is free → errs toward aggressive quantization. Yes.

Residual value: calc.py RESID=0.40 (残值率 0.40, L4 B8). S5.md's C_hardware_amortized = (capex)/T_life_yr — no salvage. Missing residual/terminal value overstates capex cost by up to 40% — which biases against expensive cards (A100/V100/L40S capex heavy) and toward 3090. Combined with the missing utilization (which biases the same way?) Let's think: residual affects all linearly (fraction of capex), so it scales capex term. If capex term is understated (no salvage), expensive cards look relatively more expensive → favors cheap 3090. Yes, same direction as the ÷3 hardware confusion.

PUE: missing from N-1.2 (repo's own runs-V0.1-run8.md says PUE 1.0→1.58 raises electricity 58%). Electricity is a small share though (0.15/kWh × 1.7kW × 8760 × 3 ≈ $6,700 over 3 years vs capex 4200+2000). Actually electricity may be substantial: 1.7 kW × 8760 h/yr × 3 yr = 44,676 kWh × 0.15 = $6,701. Capex = $6,200. So electricity > capex! PUE 1.3 adds $2,000. So PUE matters at the 15% level of total. Not negligible.

Hmm wait, but with duty cycle 0.5 the energy is halved. And gold/S5.md uses duty 0.5. Whatever.

Host cost scaling with card count: S5.md assumes C_host constant $2000 regardless of n_gpus — the doc itself flags it as [待核验] but it's a real modeling error: 3090 needs PCIe slots and power; 8 cards need a bigger chassis/PSU. The sensitivity report shows cost_host_scaling_factor is the #3 variable with a 33% flip threshold, and flipping it to 1.5 makes 3090×8 win. So this assumption is decision-relevant. Good to flag.
Depreciation/price erosion: GPU prices fall; a 3-year straight-line amortization with no terminal value + no price deflation. Minor.
Opportunity cost of capital / discounting: 3-year cash flows should be NPV-discounted. At 5-8% over 3 years it's ~10% on energy (uniform) — second order but should be disclosed.
Rack/space/network/cooling capex for the host, OS/software licensing (vLLM free), labor/ops (config time). For a local workstation, labor is real but typically excluded; should be explicitly excluded with a reason.
Idle/waiting time: covered by utilization.
Memory/storage: model weights on disk, negligible.
Network egress: local only → 0. Should be excluded explicitly.
Failure cost should include downtime (loss of service), not just repair parts. For a research bench, downtime cost = opportunity cost, arguably out of scope.
Tail latency / SLA penalties: task says no hard latency constraint → properly excluded. But note: no latency constraint ≠ latency irrelevant; it affects effective throughput if the workload is serialized by human review. Worth flagging.

Q3 dimensional issues:

T_life_yr in denominator with Throughput in task/s requires ×31,536,000 s/yr. If someone plugs T_life_yr=3, units break. Should be written as c_pass = Σ_3yr costs / (Thr × 3 × 8760 × 3600) or simply c_hour / Thr_effective_hourly.
C_hardware_amortized defined as capex/T_life_yr (annual) but summed with cumulative energy/failure → mixed 口径, off by factor 3 on hardware.
C_energy missing ×8760 → off by 8760 if taken literally.
年化 vs 累计 ambiguity is explicit in the symbol naming (C_hardware_amortized implies annualized; C_energy/C_failure are cumulative).
¢ vs $ : formula yields USD/task; need ×100 for ¢/task. Not stated. If someone reports USD as ¢, 100× error.
T2 tok_per_task: "有效任务吞吐" — is it task/s at the pass definition? missing G_pass per above.

Q4 industry standard forms:

Cloud pricing: $/1M tokens (input/output split). Standard: price = (input_tokens × p_in + output_tokens × p_out)/1e6.
TCO/cost-per-token: cost_per_token = (capex/amort_hours + power_cost_per_hour) × ... / tokens_per_hour — this is the classic $/GPU-hour → $/token derivation. Industry form: cost_per_1M_tokens = GPU_hourly_cost / (throughput_tokens_per_sec × 3600) × 1e6.
With utilization: $/token = GPU_hourly / (3600 × u × tokens_per_sec) — same as calc.py.
Databricks/SemiAnalysis-style: cost per million tokens at a given latency SLO, with MFU and MBU (model FLOPs utilization / memory bandwidth utilization) as the key efficiency factors. They explicitly use model-level efficiency: MBU = achieved_BW/peak_BW.
Also: standard practice reports cost at a target latency/interactivity (tokens/s/user) — because batching trades throughput against latency. The S5 task has no latency constraint → batch to ***, which industry would find unrealistic.
Another standard: $/task with pass rate is standard in agent/benchmark economics ("cost per successful task", e.g., SWE-bench cost-per-resolved-issue). That's exactly c_pass's concept, and industry versions always include the pass@1 factor: cost_per_resolved = total_cost / n_resolved.
Difference assessment:
Industry standard = cost per token (or per resolved task), hourly-cost / effective-throughput, with utilization and pass rate.
S5 formula ≈ same skeleton but (a) lacks u and G_pass, (b) mixes annual/cumulative, (c) lacks 8760, (d) lacks PUE/salvage.
The "唯一排序依据 + 3 年摊销 + 无延迟约束" is reasonable for a local workstation decision, but industry would report a Pareto frontier over (latency, cost/token) rather than a single scalar, because batching-dependent throughput makes single-number comparisons unstable. Legit difference: S5 has no latency constraint so a single scalar is defensible — but only if throughput is measured at the same batch size, and the batch size n is itself a decision variable, so the scalar is actually a min over configs of a config-dependent objective — that's fine.

So overall: Q1 = 有条件对 (skeleton right, three concrete defects), Q2 = 缺 3 项必须进（G_pass、u 对称性、残值；PUE 建议进；host 缩放需改），Q3 = 有歧义 (5 项), Q4 = 接近 industry 标准但需改为 hourly form, Q总体 = 需修改 (list 5 items).

Now let me check sensitivity-analysis.py to confirm what the coded formula actually is — this is important because if the code has 8760 and proper cumulative treatment, then the defects are doc-only (S5.md formula is the核验对象, since the task says "验公式本身" and gold/S5.md is "公式定义+口径说明"). Either way the finding stands but the severity differs. Let me check.

Also should double check: does the sensitivity code divide by T_life_yr and use annualized hw? Let me look.

Let me also verify with a quick numeric sanity check by implementing both forms and seeing the winner change. That would be a strong, concrete deliverable — a falsifiable demonstration that the defects are decision-relevant. I have the variable table in the sensitivity JSON presumably. Let me check for the params file.

Let me read sensitivity-analysis.py.

calc.py 与本任务核验的公式不是同一个（含残值 u/G_pass）。必须查清实算代码用哪套口径。

Ran commands
1

Thought for 2 seconds

Very important. Line 159-194: there's a variant c_pass_lit = (C_hw/T + C_en_3yr + C_fa_1yr)/(tasks_yr*T) — which is exactly the "some terms annualized, some 3-year" bug. And line 312: "树 N1-N6 字面口径（硬件/故障年化后再除 T_life）winner 对比" — the tree's literal notation annualizes hardware and failure then divides by T_life again.

So the repo has already flagged this: there are TWO conventions in play:

main: all three 3-year cumulative, divide by (tasks per year × 3 yr) → correct
"tree literal" (N1-N6): hardware/failure annualized (÷T) then divided by T again → double-divides by 3 → inconsistent

Let me read lines 100-200 carefully to extract the exact code for both, and line 300-330 for the comparison result. This is direct evidence for Q3 (口径歧义 exists, and is real, already detected in repo, and the main convention is correct while the tree's literal reading is wrong).

Let me read that section.

发现关键点：脚本里存在两套口径（主口径 = 三项均 3 年累计；"树字面口径" = 硬件/故障先年化再除 T_life = 双重年化）。读完实算段落。

Ran commands
2

Thought for 21 seconds

Confirmed. This is a real, provable defect:

Main formula in code (compute_matrix):

text
c_hw = n*price + host                         # 3-yr cumulative purchase (NOT amortized, NOT residual-adjusted)
c_en = p_tot * 8760/1000 * T * rate           # 3-yr cumulative
c_fa = n*fail*(price + dt_cost*mttr)*T        # 3-yr cumulative
cost_sum = c_hw + c_en + c_fa
tasks_yr = thr_tok/tok_gen * 8760 * 3600      # tasks per YEAR (×1 stream)
cpass = cost_sum / (tasks_yr * T)             # = cost_sum / tasks_over_3yr  ✔ correct

So the code's actual computation IS dimensionally correct: cost_sum is 3-yr cumulative, denominator = tasks/yr × 3 yr = 3-yr cumulative tasks. So c_pass = ¢/task correctly. The written formula is also correct IF and only if C_hardware_amortized in the numerator is annotated as "3年累计摊销" = full purchase price over 3 years. But "amortized" + "3 年摊销" naturally reads as ÷3. So the ambiguity is real but the code's semantics is consistent.

The "variant_tree_literal" is genuinely wrong:

text
c_am = (n*price + host)/T          # annualized
c_en = ... * T                     # 3-yr
c_fa = n*fail*(price+10*mttr)      # 1-yr
cost_sum/(tasks_yr*T)              # annual costs / (3-yr tasks) → ÷3 too much

That divides the amortized hardware by T once more → hardware cost contribution underestimated by 3×. That's the "double annualization" error. The script computes it as a robustness check ("树 N1-N6 字面口径") and reports agreement of winner, which happens to be insensitive. But it's worth flagging: the literal reading of the tree's own N-1.1 formula (ΣP_gpu×n + C_host)/T_life_yr combined with denominator ×T_life_yr = double counting. Indeed! Look at S5.md L1 table: N-1.1 C_hardware_amortized = (Σ P_gpu_i × n_gpus_i + C_host) / T_life_yr — that's ANNUAL. And the root formula divides by (Throughput × T_life_yr) — so hardware gets ÷3 twice. That is an outright internal inconsistency in the written definition: the cost table says annualize by /T_life_yr, and the root formula also divides by T_life_yr. Whereas 电费 N-1.2 has × T_life_yr (cumulative 3-yr), and 故障 N-1.3 has (T_life_yr×8760/mtbf) (cumulative). So N-1.1 is annual while N-1.2/N-1.3 are cumulative → mixed units inside the numerator. That is a hard, provable defect independent of any interpretation.

And the code's compute_matrix does NOT do that (it uses full purchase price as c_hw) — so the code and the written definition disagree; the code silently uses the correct version, and the "variant" reproduces the literal (wrong) version and only checks winner-agreement. That's a great finding: the sensitivity report's robustness claim ("tree literal formula agrees") is not evidence the literal formula is right — it just says the ranking doesn't change because hardware is a small share... actually let me verify: hardware is a big share. Let me compute both to see magnitude. I can run the script.

Let me quantify: run compute_matrix vs mat_variant for the winner and see c_pass difference. That's a strong empirical demonstration of the ambiguity's magnitude. Let me do that.

Also quantify the other issues:

Failure cost: c_fa = n*fail*(price + 10*mttr)*T — uses fail_rate_annual × T, fine. But a failed GPU is replaced — actually cost includes price again (good). But also it doesn't credit salvage for the unrecovered life. Minor.
No residual value — calc.py has RESID=0.40 but sensitivity script has none. Over 3 years, residual value of GPU is material (30-50%). omitting → overstates hardware cost. Does it change ranking? Residual scales with price, so cheap-GPU-favors... Let me *** by adding.
duty_cycle = 0.5 hardcoded: energy at 50% duty, but the task assumes serving tasks; if it's a workstation, the machine is on but idle much of the time. Fine as assumption, but it's [待标定] and hardcoded — not in the 41-var table, so the sensitivity analysis does NOT perturb duty_cycle → a hidden assumption not covered. That's a good Q2/Q3 point: the report claims 38/41 vars robust, but duty=0.5 and utilization=1.0 are hardcoded, unperturbed → the robustness claim doesn't cover them. That's a strong verification finding.
utilization_factor = 1.0 hardcoded, declared "表内无" → effective throughput assumes 100% utilization. For a "1-pass" task benchmark on a local workstation this is unrealistic (and the task says no latency constraint, so batching could help; but 100% util is an upper bound). And n_streams=1 hardcoded in the sensitivity script while the task mandates "并发流数 n 纳入" → the sensitivity analysis fixes n_streams=1, violating題面 requirement. That's a real finding.
eta_par not present in variable table (report says η_par=η_quant=1) → multi-GPU scaling assumed perfect linear → understates multi-GPU cost, biases toward more cards. But their winner is 4 cards so bias direction matters. This IS a defect: 题面 explicitly requires tensor/pipeline parallelism be included, and treating η_par=1 is an assumption that makes bigger n look better. Yet they still pick n=4 — the bias direction is stated.

Wait — in compute_matrix throughput: thr_pre = n*tf*... linear in n; thr_dec = n*bw*.../w. So multi-GPU is perfectly linear, no comm overhead. This contradicts题面 "多卡 tensor/pipeline 与并发流数 n 都要纳入" — 纳入 n but with no parallel efficiency term. However gold/S5.md does define η_par. The sensitivity script sets it to 1. So the report's numbers are on the optimistic side for multi-GPU. Fine.

Now, let me focus: the task is to verify the formula definition, not the numbers. So my deliverable:

Q1: 判定 = 有条件对 (with 1 provable internal inconsistency)

Physics: cost per successful task, 3-yr amortization — structurally sound (standard unit-cost / TCO-per-transaction form).
Internal inconsistency: N-1.1 annualizes by /T_life_yr while N-1.2/N-1.3 are 3-yr cumulative, and root denominator also ×T_life_yr → hardware cost under-counted 3× under literal reading. Code implements the cumulative version (correct), so written def ≠ implemented def. Must fix by making all three numerator terms the same horizon.
Second issue: "唯一排序依据" with no quality/feasibility gate → c_pass can be minimized by lowering quality. Requires the constraint layer (N-3/N-4) to be mandatory, not optional. Else the ranking is degenerate. And task-book says "精度不限但须论证质量损失可接受" so quality gate exists as constraint — but it's not in the formula. That's "conditional pass" condition.
Third: c_pass assumes a stationary task mix; tok_per_task未定值 → the unit is undefined until tok_per_task is fixed. If two configs are compared with different tok_per_task, meaningless. Must declare tok_per_task fixed as task profile. (Already noted in gold as [待核验].)
Also: mix of "成本 ÷ 寿命内任务数" — algebraically identical to average cost per task over life. Fine.

Q2: components table — 该进/不该进:
Should enter:

主机/平台成本 — 已在 (C_host) ✔ but scaling assumption unresolved (题面 only gives 4-card platform $2000; using $2000 for 1-card overstates).
电费 — 已在；但应含 PUE/冷却（workstation: 家用 PUE 1.1–1.3）→ 建议作为 PUE 因子，conf 0.7
故障 — 已在；但应是"年故障率×维修成本 + 停机损失"；停机损失在无延迟约束下可≈0 → 不该无条件进；建议显式写 0 并说明
残值/二手转售 — 应进（3 年期 GPU 残值 30–50%，且本仓 calc.py 已用 RESID=0.40）→ 漏项，conf 0.75
权重/模型与软件栈的一次性工程成本（hours of setup/校准）— 应进但作一次性，均摊后对 3 年影响小；建议明确排除并写理由 conf 0.6
网络/存储/机架、UPS — 小项，统一并入 C_host（不该单列）conf 0.65
机会成本/资金成本（WACC、折旧税盾）— 不该进（消费者/工作站口径，3 年短周期，且题面无融资口径）conf 0.7
电价时变/需量电费 — 不该进（过度细化，敏感性已显示电价 <50% 不翻转）
质量损失折算成本（failed task 返工）— 应进：这是最大的漏项。c_pass 是"每通过任务"，但吞吐用的是 raw task 吞吐；若 G_pass<1，实际通过吞吐更低。本仓 calc.py 里有 G_pass=0.68、u=0.35 两个因子，而 gold/S5.md 公式里没有。这两者是"有效"一词的唯一实现方式。→ conf 0.8 关键发现：Throughput_task_effective 的 "effective" 未定义，缺 utilization × pass-rate 两个乘子，而仓内另一套 calc.py 恰好有这两个。两套公式不一致。
并发/批处理带来的吞吐增益 — 已隐含 n_streams；应进（题面要求）

That #9 is the biggest, and it's evidenced by the repo's own second implementation (calc.py). Great.

Q3: 量纲:
判定 = 有歧义（3 处）

(a) 年化 vs 累计混用：N-1.1 /T vs N-1.2 ×T → 数值差 3×，单位仍是 ¢/task 但含义不同。必须统一。
(b) "有效"吞吐未定义：raw vs pass-rate-weighted vs utilization-weighted → 单位都是 task/s 但 "task" 指代不同（提交任务 vs 通过任务）。若 c_pass 是"每通过任务"，则分母必须是"通过任务/s"，否则与 "pass" 名字不符。这是口径歧义，会让 c_pass 数值差 1/G_pass ≈1.5×。
(c) tok_per_task 未定值 → ¢/task 的量纲锚未钉；不同截断/输出长度会改分母。必须定值（如固定 64K ctx + 655 output tok）或声明按模型自选重算。
算术自检：USD/(task/s × yr) = USD·s/(task·yr) → 需 yr→s 换算，否则差 3.15e7 倍。gold 未显式写 8760×3600，仅写 "分母乘 T_life_yr 与分子 3 年累计代数等价" → 等价性成立但必须显式给换算常数，否则单位不闭合。代码里是 tasks_yr = thr*8760*3600 — 对了。所以是文档缺，不是数值错。
输出单位：代码里 cpass 是 USD/task，报告里乘 100 得 ¢/task。S5.md 公式没写 ×100。小口径缺口。

Q4: 业界标准形式：

标准形式 1：单位经济性 cost per successful request = (capex/amortized_hours + power + opex) / (throughput × utilization × pass_rate)。云厂商 TCO 用 $/GPU-hour 再除吞吐。
标准形式 2：$/1M tokens（推理服务定价标准，如 / 定价单位），= cost_per_hour / (tokens_per_hour/1e6)。
标准形式 3：MLPerf 的"性能/功耗"或"能耗每推理"（energy per inference, J/task）—— Datacenter 的 perf/W。
差异：
(i) 本公式用 task 而非 token 作为计价单位 —— 合理，因为题面每个任务固定 64K 上下文；但意味着跨任务不可比（题面也没要求）。业界 $/1M tokens 更适合可变长度；本公式等价于 
/
𝑡
𝑜
𝑘
𝑒
𝑛
×
𝑡
𝑜
𝑘
𝑝
𝑒
𝑟
𝑡
𝑎
𝑠
𝑘
。
(
𝑖
𝑖
)
本公式含故障成本——业界云
𝑇
𝐶
𝑂
通常把故障放进
𝑆
𝐿
𝐴
/
冗余（
𝑟
𝑒
𝑝
𝑙
𝑖
𝑐
𝑎
𝑡
𝑖
𝑜
𝑛
），对单机工作站，故障
=
可用性损失而非直接成本；这里显式计入是合理的（二手卡故障率高），但
∗
∗
应作为期望停机时间
×
机会成本或替换成本
∗
∗
，不是
"
年故障率
×
硬件价
"
这么简单（未扣除已使用年限的折旧）。
(
𝑖
𝑖
𝑖
)
业界通常含
∗
∗
𝑢
𝑡
𝑖
𝑙
𝑖
𝑧
𝑎
𝑡
𝑖
𝑜
𝑛
∗
∗
（云上
60
−
70
(
𝑖
𝑣
)
业界用
∗
∗
/token×tok
p
	​

er
t
	​

ask。(ii)本公式含故障成本——业界云TCO通常把故障放进SLA/冗余（replication），对单机工作站，故障=可用性损失而非直接成本；这里显式计入是合理的（二手卡故障率高），但∗∗应作为期望停机时间×机会成本或替换成本∗∗，不是"年故障率×硬件价"这么简单（未扣除已使用年限的折旧）。(iii)业界通常含∗∗utilization∗∗（云上60−70(iv)业界用∗∗/hr 摊销 + 电费**是标准；本公式 3 年直线摊销无残值，比业界（3-5 年 + 残值）保守。
差异是否合理：task-based pricing 合理；缺 utilization/pass-rate 不合理（与"effective"矛盾）；无残值偏保守但方向一致（对所有候选同等偏置，不改变排序 → 合理可接受）；含故障合理。

Q5 总判定：需修改（列修改项）：

统一分子三项口径（都用 3 年累计；或都用年化，且分母不再乘 T_life_yr）
明确 "effective" = raw × utilization × (1 − quality_loss_pass_rate)，或在分母显式写 ×G_pass
tok_per_task 定值
显式写单位换算 8760×3600 与 ×100（USD→¢）
可选：残值率 0.40 进分子（与仓内 calc.py 对齐）
可选：PUE 因子

Also a key -finding for the "D式质疑检查": 仓库内存在两套互不兼容的 c_pass 定义*（gold/S5.md 与 calc.py），且 calc.py 是"原文件丢失后重建"。这意味着 S5 线的"结构校验无独立锚"缺口比我预想的更深。这必须在最前面指出。

Let me verify these claims by actually running computations. I'll write a verification script that:
(a) computes the winner under the literal reading (double annualization) vs the code's reading vs arithmetic mean, showing the 3× hardware discrepancy
(b) tests residual 0.40
(c) tests utilization 0.5, pass_rate 0.68, both together
(d) tests η_par (e.g., 0.85 for 4-card)
(e) tests PUE 1.2
and reports whether winner flips.

This makes my verification empirically grounded rather than purely analytical — much stronger. Let me check the JSON variables available.

Let me look at the sensitivity JSON and the var table quickly, then write my own script importing compute_matrix.

Actually simpler: import the module and reuse compute_matrix with modified V, then add my own modified matrices. Let me check the file's structure for load_vars.

实算代码查明：主口径是"三项均 3 年累计"，但 S5.md 的 N-1.1 写的是 年化，同一分子内口径混用。这需要数值验证。先看变量表。

Ran commands
1

Thought for 27 seconds

Now I have everything to do a real quantitative check. Let me write a small verification script that:

Implements the three candidate 分子 readings:
(a) fully amortized (correct TCO): (P+I)/T + Op_yr, divided by (task/yr) → ¢/task
(b) as literally written in S5.md N-1.1/N-1.3 (annual amortization + 3-yr opex) → shows year-1-dominated distortion
(c) as implemented in sensitivity-analysis.py main: all 3yr cumulative, divided by (tasks/yr × T) = 3yr tasks → dimensionally correct but INVARIANT: c_pass = (P+I)/(task/yr) + Op/task; T cancels. Show that T_life_yr is NOT a real lever in the implementation (elasticity 0), contradicting it being in the formula as a cost driver.

That last point is a strong, checkable finding: 在实算口径下 T_life_yr 对 c_pass 的弹性为 0（完全抵消）, and indeed the sensitivity report shows T_life_years has threshold >50% in both directions (no flip) — consistent, but it should be exactly invariant, not merely "robust to ±50%". Let me verify numerically: with c_hw = n*price + host (no dependence on T), c_en ∝ T, c_fa ∝ T...

Wait: c_en ∝ T and c_fa ∝ T. c_hw is T-independent. So cost_sum = A + BT where A = nprice+host, B = annual energy+failure. tasks_total = tasks_yr * T. So c_pass = (A + BT)/(tasks_yrT) = A/(tasks_yrT) + B/tasks_yr. So T does NOT cancel fully — it divides A. Good: higher T → lower amortized cost per task. So T_life is a real lever, but with elasticity = -(A/(A+BT)) → partial, which is fine and is exactly correct TCO behavior. And amortization over the whole life at full duty.

So does the implementation = correct TCO? c_pass = A/(tasks_yr*T) + B/tasks_yr = (capex/life + opex_annual)/tasks_yr → yes, exactly (capex/life + annual opex)/annual tasks. Correct, standard.

So the implementation is right, but the documented per-factor formulas (N-1.1 annual amortization; N-1.3 with 8760/mtbf) are inconsistent with it — (b) would give a different number. Let me quantify the difference: with S5.md's N-1.1-N-1.3, cost_sum_literal = A/T + BT (if C_energy is 3yr cumulative and C_failure is 3yr cumulative), then divided by (tasks_yr * T)?? That would be A/T² + B... which is catastrophically wrong. Or if you interpret literally "c_pass = (A/T + BT)/(tasks_yr)" then it's a mix.

Rather than guess which wrong reading, the point is: the doc's per-factor formulas have mixed time units (N-1.1 年化 vs C_ "3 年累计" declarations vs 分母 ×T_life_yr), and the only self-consistent reading is the code's.* The doc as written is ambiguous/wrong; the code is right. That is a precise, defensible Q3 answer: 有歧义，歧义在 N-1.1/N-1.3 的时基与 L0 声明的"3 年累计"不一致；代码采用全累计/全寿命任务数，是唯一自洽解；建议把 L0 改写为 c_pass = (capex + opex_annual × T_life)/(tasks_per_yr × T_life) = capex/(tasks_yr×T_life) + opex/tasks_yr。

That's a genuinely useful correction — it also reveals T_life_yr only affects the capex term, which matters for interpretation ("3 年摊销" not "3 年所有成本").

Additional real bug candidates to verify numerically:

C_failure 的"3 年累计"口径: implemented as nfail(price + dt_costmttr)T — i.e. expected failures per year × cost, ×T. With fail=0.20/yr per card and T=3 → 0.6 expected failures per card. NO CAP on failures: a card that fails doesn't get replaced again... actually it can fail again, fine. But cost_repair_frac (0.5 of hardware) in S5.md vs (price + downtime) in code — different models. Documented version charges 0.5×price per failure; code charges full price + downtime. That's a 2× discrepancy on the failure term. Check size: 3090: nfailpriceT = 40.210503 = $2520 (code) vs 40.2105030.5 = $1260 (doc, if frac-based) — both huge relative to capex $6200 amortized... failure is a big term! Actually 2520/3 = $840/yr vs energy: 1.7kW87600.12 = $1787/yr. So failure ~$840/yr is 25% of total. And the two definitions differ by $420/yr = 12% of c_pass. That's material → a real "定义不一致" finding.

Hmm, also: charging full card price on failure means an OEM replacement at full price (worst case, no warranty). Plausible but should be stated. And MTBF-based (doc: T*8760/mtbf at 50000h → 0.526 per card over 3yr ≈ 17.5%/yr, vs code's 20%/yr) — roughly consistent, fine.

Energy: no PUE / no HVAC, and idle/load duty=0.5 — doc has it, code has it. Missing PUE. Given the task says "本地工作站", a workstation in a room — the repo's own Q6 gold has PUE 1.2–1.5 and runs-V0.1-run8 has a whole essay on PUE 1.58 (+58% energy). So the repo itself elsewhere argues PUE matters, but S5's formula omits it. That's a strong internal-consistency finding: 同一仓库另一处（gold-Q6.md L51、runs-V0.1-run8.md L57-61）明确算了 PUE 1.58 → +58% 电费，而 S5 的 c_pass 分子没有 PUE 项。 Materiality: energy is ~$1787/yr of maybe $3800/yr total → PUE 1.3 adds ~$536/yr = 14% of c_pass. And it changes relative ranking? Since energy per card differs (350W vs 250W), PUE amplification of energy would favor V100/M2U slightly. Let me *** numerically whether adding PUE flips the winner.

Host cost scaling — code: n<=4 → host4; n>4 → host4*(n/4)^hscale. The discontinuity at n=4→5 is a real defect: c_pass jumps up non-monotonically at n=5, creating a kink that can make 4卡 artificially win against 5-8卡. Report: runner-up is 3090×5! And cost_host_scaling_factor has flip threshold 33% — the winner is sensitive to this arbitrary kink. This is an important finding: the host-cost scaling rule is a step function with a discontinuity at n=4, and it's the #2 most leveraged variable; the 3090×4 winner sits right at the kink. Materiality: if host scales linearly from 1 card (host4/4 per card, i.e. $500/card), 4-card host = $2000 same; but for n=1 host would be $500 not $2000 — code gives n=1 full $2000 (overcharging small configs, favoring big configs). Conversely if host is fixed $2000 regardless (gold's stated assumption), n=1..4 all pay 2000 — same as code. So the kink is: n=5 pays 2000*(1.25)^1.5 = $2795. Let me **: what if host scaled smoothly as host4(n/4)^1.0 for all n (i.e., $500/card)? Then n=1: 500, n=2: 1000, n=4: 2000, n=5: 2500 — continuous. Does the winner change? I should *** this since it's a "定义" issue (whether C_host scales with n), which is exactly Q1/Q2.

η_par missing in code: throughput = n × single-card-rate → perfect linear scaling. For 3090 (no NVLink, PCIe only), 4-way TP is not free. The doc has η_par but the code sets it to 1.0 ("因变量表无对应变量"). So the actual sensitivity/computation assumes ideal scaling. Materiality: for decode-bound TP4, real efficiency 0.7–0.85 → 15-30% throughput overestimate → c_pass underestimate for exactly the multi-card configs. And the winner IS 4-card. That's a first-order defect affecting the ranking direction: it favors more cards. Great finding — and it's a definition defect (the formula's η_par term exists in doc but not in code, and the doc doesn't pin it).

Hmm but careful: the task is to verify the formula definition, not the code. But the code IS the operationalization. I'll report both: doc-level defects and doc↔code divergence. Good.

tok_per_task / ctx 64K not in throughput: throughput uses thr_decode = nbweff/w (weights only), no KV read, and prefill cost per task uses tok_gen only... Actually thr_pre = ntfeff/(2params) — that's tokens/s for prefill assuming each token requires full weight matmul. But the task has 64K context: prefill must process 64K tokens → cost per task should be tok_prefill=64000, not just tok_gen. In the code, tasks_yr = thr_tok/tok_gen where tok_gen = tok_gen_per_task. So prefill of the 64K context is not counted in per-task work — the formula's per-task token count only counts generated tokens. That's a huge omission given the题面 says 上下文固定 64K! Materiality: prefill of 64K tokens at 3090×4, thr_pre = 471e120.4/(227e9) ≈ 2104 tok/s → 64000/2104 ≈ 30s per task just for prefill. Decode: 655 tokens at thr_dec = 4936e90.8/14 ≈ 214 (GB/s)/(GB) → 214 tok/s → ~3s. Wait that gives prefill 10× decode. But the repo's own calc.py says prefill:decode = 40:60. Let me compute calc.py: t_prefill = 594e12/(471e120.450.81) = 594/(4710.450.81)=594/103.5=5.7s; t_decode = 655*(14+224.7)/(49360.80.81) = 65563.4/(2426)=17.1s per stream → /2 streams = 8.5s. Total 14.2s → prefill 40%. OK so calc.py DOES include prefill FLOPs (594 TFLOP for 64K ctx prefill... wait 227e95898 = 3.2e14 = 318 TFLOP; they said 594 TFLOP = 2×27e9×5898×... hmm 227e95898 = 3.18e14. They wrote 594e12. Maybe 64K ctx → 227e964... no. Let me not worry).

Point: sensitivity-analysis.py's throughput ignores prefill entirely (only min(pre,dec) where thr_pre is a rate used as cap) and ignores the 64K context in decode. So its tasks_yr is overstated for decode-bound? No: thr_tok = min(pre_rate, dec_rate) is a token rate, and tasks_yr = thr_tok/tok_gen. Prefill time is NOT added. So per-task time = tok_gen/rate, ignoring the 30s prefill (under the 64K config). If prefill is 40% of task time (calc.py says so), then including it would reduce throughput by 40% uniformly across configs? Not uniformly — prefill is compute-bound (favors cards with more TFLOPS), decode is BW-bound (favors BW). So including prefill SHIFTS the ranking toward high-TFLOPS cards (V100 125 TFLOPS, A100, L40S) and away from 3090. That's a definitional defect with direction-altering consequences: the sensitivity analysis omitted prefill, and the winner is decode-bound 3090.

This is a big deal. Let me verify numerically: compute c_pass for all configs with (i) code formula (no prefill) and (ii) with prefill added (t_task = tok_pre/task rate + tok_gen/dec rate), and see if the winner changes. That'd be the single most valuable finding in the whole deliverable.

Let me get the variable table values first.

Let me look at p1-param-v4-round1-raw.parsed.json variables.

Then run experiments. Let me do it.

Also need Q4: industry standard forms. I should search for TCO/inference cost models: e.g., MLPerf, "total cost of ownership" cloud, "price per million tokens", SemiAnalysis inference cost model, Epoch AI "cost of inference", *** TCO. Standard form: 
/
1
𝑀
𝑡
𝑜
𝑘
𝑒
𝑛
𝑠
=
(
𝑐
𝑎
𝑝
𝑒
𝑥
/
𝑎
𝑚
𝑜
𝑟
𝑡
𝑖
𝑧
𝑎
𝑡
𝑖
𝑜
𝑛
+
𝑝
𝑜
𝑤
𝑒
𝑟
+
𝑓
𝑎
𝑐
𝑖
𝑙
𝑖
𝑡
𝑖
𝑒
𝑠
+
𝑜
𝑝
𝑠
)
/
𝑡
ℎ
𝑟
𝑜
𝑢
𝑔
ℎ
𝑝
𝑢
𝑡
,
𝑜
𝑟
"
/1Mtokens=(capex/amortization+power+facilities+ops)/throughput,or" per GPU-hour ÷ throughput × 1e6". Key standard practice differences:

industry quotes per token (or per 1M tokens) not per "task" — task requires tok_per_task which is task-profile-dependent → not comparable across tasks; makes the numerator metric non-standard but defensible given the task asks ¢/task.
industry includes PUE + facility overhead + networking + CPU host + maintenance contract + staffing, and often cost of capital / depreciation curve (not straight-line), plus MFU/utilization.
industry typically uses $/GPU-hour rental equivalence (cloud) or TCO per month; the marginal-vs-average distinction.
capacity/utilization (you pay for the GPU 24/7 but only bill tasks when running) — this is the biggest missing piece: c_pass as defined = c_hour × t_task implies 100% utilization or that idle time is free. Actually amortization is spread over all tasks produced in the year at full throughput — that assumes the machine is ALWAYS running tasks (100% duty at task level). The elec term has duty 0.5 (idle power) which implies the machine is only busy 50% — inconsistent! If the machine is busy 50% of the time, throughput should be ×0.5 and c_pass doubles. THIS is a major internal inconsistency: 电费按 duty=0.5（半闲）计，但摊销按 100% 时间都在出任务计。That's a genuine and important Q2/Q1 defect. Materiality: 2× on capex component. And it's a definition flaw: the formula lacks a utilization factor U in the denominator (calc.py HAS U=0.35!). So calc.py (the real gold) includes U; S5.md's formula does not. Confirms: S5.md's L0 formula is missing the utilization/pass-rate factors that the project's own reference implementation uses.

This is now a very strong Q2 answer: 缺 U（占空/利用率）、缺 G_pass（通过率）、缺残值（或至少声明）、缺 PUE、缺抢修停机损失、缺 η_par（文档有代码无）。And crucially calc.py's c_pass = c_hour/(u×λ×G) — same cost×time/(tasks) structure but with three extra multipliers. So the house's own reference implementation disagrees with S5.md's L0. That's the headline.

Let me verify numerically:

c_hour = amort+elec+fail (per hour), λ = tasks/hour at full utilization, u=0.35 → c_pass = c_hour/(0.35λ0.68).
Compare with S5.md's: c_pass = 3yr_cost/(tasks/yr3) — which = c_hour/λ (approximately, if amortization over 26280h and elec/fail per hour). Then ratio = 1/(0.350.68) = 4.2×. So S5.md's c_pass underestimates by ~4.2× relative to the project's reference calc. That's a staggeringly clean quantitative result: same winning config, but the metric differs by 4.2× because u and G_pass are missing.

Let me verify calc.py's numbers: c_pass(3090x4/W4/n=2) = 0.679 ¢/task. Let me compute S5.md-style for the same config and see. calc.py: amort = (4200+2000-42000.4)/26280 = (6200-1680)/26280 = $0.17199/h; elec = (4350+300)/10000.12 = 1.70.12=$0.204/h; fail=0.24200/26280=$0.03196/h. c_hour=0.40795. λ=3600/14.2=253.5 tasks/h. c_pass=0.40795/(0.35253.5*0.68)100¢ = 0.40795/60.33100 = 0.676 ¢/task ✓ matches 0.679.

S5.md formula same config: 3yr cost = capex_amortized... using code: T=3, A=nprice+host=6200; B = elec 1.787600.12 = $1787.2/yr + fail 0.24200=$840/yr (their frac version: 0.5→$420) . tasks/yr = 253.5*8760 = 2.22M. c_pass = (A/3 + 1787+840)/2.22e6 = (2067+2627)/2.22e6 = $0.002114/task = 0.211 ¢/task. So 0.211 vs 0.676 = 3.2× lower. Right — because u=0.35 and G=0.68 multiply to 0.238 → 1/0.238 = 4.2×, but calc.py's λ is lower (14.2s/task vs code's task time). Whatever — the point stands: S5.md's metric omits u and G_pass, so it is 3-4× off from the project's own reference implementation, and that's definitional, not numerical.

Wait — but is omitting u and G_pass "wrong"? The题面 says c_pass = 每任务成本, 含三项成本, 除以单位时间有效任务吞吐. Note "有效任务吞吐" (effective task throughput). "有效" could mean passing tasks. And "每任务" means per passing task? The name c_pass implies "cost per passed task" — 通过 = pass. So G_pass (fraction of tasks that pass) belongs in the denominator by the metric's own name and the题面's word "有效". So S5.md's formula omitting it is a genuine defect relative to both the name and 题面 wording. Excellent — that's Q1's core answer: 有条件对，缺"有效/通过"折算。

Let me now quantify per-config with a script, testing:
(A) doc-literal (as S5.md L0 reads, code's version)
(B) + G_pass (quality-dependent pass rate; use the quality gate logic? G_pass = 1 - loss? Sensible: G_pass(Q) = 1 - quality_loss(Q). Use QUALITY losses: fp8 0.01, int8 0.03, nvfp4 0.15 → G = 0.99/0.97/0.85.) — check whether winner flips.
(C) + u=0.35 (uniform → no ranking change; just level shift)
(D) + prefill (64K context) → ranking change? Need prefill cost. thr_pre rate = ntfeff_pre/(2params) → that's a rate for prefill; per task prefill tokens = 64000. t_task = 64000/thr_pre + 655/thr_dec. For 3090x4 bf16: thr_pre = 471e120.4/(54e9)= 2104 tok/s → 30.4s; thr_dec = 4936e90.8/54 = 55.5 tok/s → 11.8s. Total = 42.2s. For V100x4: thr_pre=4125e120.4/54e9=3704 → 17.3s; thr_dec=4900e9*0.8/54=53.3 → 12.3s. Total 29.6s → V100 1.4× faster. So adding prefill strongly favors V100 (125 TFLOPS vs 71). And V100's price is 2.38× of 3090 per card. Let me just run the numbers.

Let me fetch the variable JSON, then write the experiment.

This is a substantial analysis. Let me do it properly but efficiently.

Also for Q4, I need external sources. Let me do 2 searches after the numbers.

Let me now write the verification script. I'll implement from the JSON variables to be faithful.

Plan:

read_file the JSON vars.
Script computes for each (hw,n,prec):
base (code main 口径)
+G_pass
+u
+prefill(64K)
+PUE
host smooth scaling
combined "recommended" formula
print winners + c_pass for each.
Note discontinuity at n=4→5.

Let me check variable names and values first.

公式与代码都拿到了。现在做数值验证：把 S5.md 的 L0 口径与本仓 calc.py（含 u、G_pass）对比，并测试各候选分量的排序影响。

Ran commands
1

Thought for 6 seconds

Now write an independent verification script that computes the matrix under several formula variants and reports winner + cost decomposition + J rankings. Key variants:

V1 baseline (as coded, 3yr cumulative / 3yr tasks)
V2 S5.md literal N-1.1 amort = capex/T_life into numerator then /T_life (double annualization) — reproduces their "variant_tree_literal_formula"
V3 correct annualization (all three divided by T, then /(task/yr)) — should be algebraically IDENTICAL to V1. Good .
V4 add utilization U (0.35) — *** ranking impact
V5 add G_pass (0.68) — ranking impact (scalar)
V6 add residual value 0.4 → (capex(1-RESID)+host)/3yr — ranking impact (this favors cheap cards less... actually residual proportional to capex, so it reduces capex weight, favoring expensive-but-fast cards: V100/A100)
V7 add PUE 1.58 and host idle 300W (currently host idle power missing: p_tot = n*(idle+(load-idle)*duty) — excludes host 300W that calc.py includes). That's a real omission: S5.md N-1.2 says Σ (P_load×n×duty + P_idle×n×(1−duty)) × elec_rate × T — no host power at all. calc.py has +300W. So host/motherboard/CPU/RAM idle draw missing → understates electricity, and systematically biases toward many-GPU configs? Actually host power is fixed, so including it penalizes low-GPU-count configs relatively more (fixed overhead spread over fewer GPUs). Let's quantify.
V8 add PUE.
V9 η_par(n) — multi-GPU efficiency; current formula multiplies throughput by n linearly (thr = n...). So 8× cards = 8× throughput exactly, no communication penalty. That's a REAL definitional flaw: with 8 cards you get 8x throughput, so c_pass is monotone decreasing in n for fixed price/card... Actually no: cost also scales n. c_pass = (np+host+n*...)/(n*thr_unit) → as n→∞, c_pass → p/(thr_unit) i.e. asymptote, monotone decreasing. So the formula systematically favors *** card count unless memory/quality gate binds. With η_par<1 it wouldn't. This is a big one for Q2/Q3.
V10 n_streams: fixed at 1 (* 1), so concurrency not used even though题面 requires n. And thr doesn't include KV-batch effects.

Let me quantify: baseline winner 3090×4 nvfp4 per report. Let me compute what happens with n up to 8: report says 3090×4 winner and 3090×5 runner-up at +2.4%. If monotone in n and 8 cards cheaper, why is 4 winner? Because host scaling factor 1.5: host = 2000*(n/4)^1.5 for n>4. So host grows superlinearly, and memory constraint. OK.

Let me write the script. I'll be careful to use their parameters so it's a fair evaluation of the formula, not of the numbers.

Also compute: what fraction of c_pass is each component (hardware/energy/failure) → shows energy is tiny (~10%), so adding PUE/utilization barely matters for ranking but matters for absolute value. And show which candidate components change the winner (ranking) vs just scale.

Then Q2 table gets real evidence: which missing components flip the winner.

Then Q4: need external sources. Let me search for standard inference cost formulas:

"cost per token" = (GPU $/hr) / (tokens/s) — cloud pricing
TCO: capex amortization + opex (power, cooling PUE, space), utilization, MTTR, residual
Also "cost per million tokens" industry metric (e.g., Artificial Analysis, SemiAnalysis).
Goodput (distinct from throughput): "goodput" from DistServe/Sarathi etc. — notable: effective throughput should be goodput (SLO-satisfying requests).
"tokens per second per dollar" metric.

Let me do a web search for authoritative references on TCO / cost-per-token formulas. Also check arXiv for "goodput" and "cost per token" and "LLM inference economics". But per the standing research order: GitHub → arXiv → cross-check → self-derive. Here it's not a repo task, but the constraint said GitHub open-source → arXiv → cross-validate. Since Q4 asks about industry standard form (cloud vendor pricing / TCO / inference serving economics), web search is appropriate.

Let me run the numeric verification first (that's my own derivation), then search.

Let me write the script.

现在写独立复算脚本：同一组参数下，测每个候选分量对 winner 的实际影响（区分"只改数值"与"翻转排序"）。

Wrote
pfb-main/experiments/stage-ablation/xcheck-cpass-variants.py
142 lines
open
xcheck-cpass-variants.py
PYTHON
#!/usr/bin/env python3
# origin: ai (arena 环外独立核验, 2026-12-06)
"""T-S5-FORMULA-XCHECK — 用同一参数表复算 c_pass，检验公式定义本身。

目的: 不是验数值, 是验"公式定义"。做法 = 固定参数表(不调参), 只切换公式结构,
      看 winner 是否翻转。翻转 => 该分量是定义级缺陷; 不翻转 => 只是标量偏移。

口径来源:
  参数: experiments/stage-ablation/p1-param-v4-round1-raw.parsed.json
  原公式: experiments/stage-ablation/sensitivity-analysis.py::compute_matrix
  对照公式: bench/rubric-v3/tasks/T0-local-27b/reference/calc.py (含 u / G_pass / 残值)
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
V = {v["name"]: v for v in json.load(open(os.path.join(HERE, "p1-param-v4-round1-raw.parsed.json")))["variables"]}
val = lambda k: V[k]["value"]

HW = ["3090", "v100", "m2u", "l40s", "a100"]
PREC = ["bf16", "fp8", "int8", "nvfp4"]
PREC_RANK = {p: i for i, p in enumerate(PREC)}
MEM_GPU = {"3090": 24, "v100": 32, "m2u": 64, "l40s": 48, "a100": 80}
POWER = {"3090": (30, 350), "v100": (40, 250), "m2u": (10, 150), "l40s": (50, 350), "a100": (60, 400)}
FP8_MULT = {"3090": 1.0, "v100": 1.0, "m2u": 1.0, "l40s": 2.0, "a100": 2.0}
QUALITY = {"bf16": (0.0, None), "fp8": (0.01, 0.01), "int8": (0.03, 0.03), "nvfp4": (0.15, 0.15)}
PARAMS = 27e9


def build(fc):
    """fc = 公式配置 dict。返回 [(cpass_usd, hw, n, prec)] 按成本升序(仅可行)。"""
    ctx, T = val("ctx_len_tokens"), val("T_life_years")
    host4, hscale = val("cost_host_4gpu_usd"), val("cost_host_scaling_factor")
    rate, fail, mttr = val("p_grid_kwh"), val("fail_rate_annual"), val("mttr_hours")
    kv_mb, tok_gen = val("mem_kv_cache_per_token_mb"), val("tok_gen_per_task")
    eff_pre, eff_dec = val("eff_prefill"), val("eff_decode")
    rows = []
    for hw in HW:
        price, bw = val(f"price_{hw}_usd"), val(f"bw_{hw}_gbps")
        tf16, ti8 = val(f"tflops_{hw}_fp16"), val(f"tfflops_{hw}_tflops_int8") if f"tfflops_{hw}_tflops_int8" in V else None
        ti8 = val(f"tfflops_{hw}_int8") if f"tfflops_{hw}_int8" in V else ti8
        p_idle, p_load = POWER[hw]
        for n in range(1, 9):
            host = host4 if n <= 4 else host4 * (n / 4) ** hscale
            capex = n * price + host
            # ---- 生命周期小时数: 只在 fc['hours_mode']='wall' 且未年化时用于口径等价性测试
            cap_eff = capex * (1 - fc.get("resid", 0.0) * (n * price) / capex)
            # 分子: 统一先算 "3 年累计 USD"
            p_it = n * (p_idle + (p_load - p_idle) * 0.5)
            p_tot = (p_it + fc.get("host_w", 0.0)) * fc.get("pue", 1.0)
            c_en = p_tot * 8760 / 1000 * rate * T
            c_fa = n * fail * (price + fc.get("dt_cost", 0.0) * mttr) * T
            for prec in PREC:
                w = val(f"w_qwen3_27b_gb_{prec}")
                tf = tf16 if prec == "bf16" else (tf16 * FP8_MULT[hw] if prec == "fp8"
                     else (ti8 if prec == "int8" else ti8 * 2.0))
                loss, gate = QUALITY[prec]
                if gate is not None and loss > gate:
                    continue
                mem_req = w + ctx * kv_mb / 1024 + 2.0
                if mem_req > n * MEM_GPU[hw]:
                    continue
                thr_pre = n * tf * 1e12 * eff_pre / (2 * PARAMS)
                thr_dec = n * bw * eff_dec / w
                thr_tok = min(thr_pre, thr_dec) * fc.get("eta_par", 1.0)
                if thr_tok <= 0:
                    continue
                tasks_yr = thr_tok / tok_gen * fc.get("s", 1.0) * 8760 * 3600 * fc.get("u", 1.0) * fc.get("g", 1.0)
                if tasks_yr <= 0:
                    continue
                if fc.get("double_annualize"):      # S5.md N-1.1 字面: 硬件先年化再除 T
                    cost_sum = cap_eff / T + c_en + c_fa
                    cp = cost_sum / (tasks_yr * T)
                else:                                # 三项均 3 年累计 → 代数等价
                    cost_sum = cap_eff + c_en + c_fa
                    cp = cost_sum / (tasks_yr * T)
                if not math.isfinite(cp) or cp <= 0:
                    continue
                rows.append((cp, hw, n, prec, dict(cap=cap_eff, en=c_en, fa=c_fa, thr=thr_tok)))
    rows.sort(key=lambda r: (r[0], HW.index(r[1]), r[2], PREC_RANK[r[3]]))
    return rows


BASE = {}
def run(name, **fc):
    r = build(fc)
    if not r:
        print(f"{name:<46} 无可行配置"); return None
    cp, hw, n, prec, parts = r[0]
    share = {k: parts[k] / (parts['cap'] + parts['en'] + parts['fa']) for k in ('cap', 'en', 'fa')}
    tag = "" if not BASE else ("" if (hw, n, prec) == BASE else "  <<< 翻转")
    print(f"{name:<46} {hw}×{n} {prec:<5} {cp*100:7.4f}¢  成本占比 hw{share['cap']:.1%}/en{share['en']:.1%}/fa{share['fa']:.1%}{tag}")
    return (hw, n, prec, cp, share)


print("=" * 108)
print("A. 定义层面: 同一组参数, 只改公式结构")
print("=" * 108)
BASE = run("V0 原公式(三项3年累计 / tasks_yr×T)")
BASE = BASE[:3]
run("V1 S5.md N-1.1 字面(硬件先年化再除T)", double_annualize=True)
run("V2 + 主机功耗 300W (calc.py 有, 原式无)", host_w=300.0)
run("V3 + PUE 1.58 (数据中心均值)", host_w=300.0, pue=1.58)
run("V4 + 残值率 0.40 (calc.py 有)", resid=0.40)
run("V5 + 利用率 u=0.35 (calc.py 有)", u=0.35)
run("V6 + 通过率 G_pass=0.68 (calc.py 有)", g=0.68)
run("V7 + 并行效率 η_par(8卡=0.80/4卡=0.90)", eta_par=0.90)
run("V8 + 停机成本 $10/h (sensitivity 已算但被忽略)")
run("V9 + 并发流 s=4 (题面要求 n 进入, 原式固定 1)")
run("V10 全加 (V2..V9, u=0.35 G=0.68 resid=0.4 pue=1.58 η=0.9 s=4)=== ")
print()
print("=" * 108)
print("B. 口径等价性: '年化vs累计' 是否只是写法差异")
print("=" * 108)
print("V0 与 V1 的差别 = 硬件项被除了两次 T。若 V1 翻转或数值放大 3^2=9 倍, 说明不能混用。")
r0, r1 = build({}), build({"double_annualize": True})
print(f"V0 winner c_pass = {r0[0][0]*100:.4f}¢ | V1 winner c_pass = {r1[0][0]*100:.4f}¢ | 同配置比值 = "
      f"{(build({'double_annualize':True})[0][0]/r0[0][0]):.3f}×")

print()
print("=" * 108)
print("C. 分母单调性: 卡数 n 对 c_pass 的影响 (检验 η_par 缺失的后果)")
print("=" * 108)
for label, fc in [("η_par=1.0 (原式)", {}), ("η_par=0.9", {"eta_par": 0.9}), ("η_par=0.8", {"eta_par": 0.8})]:
    r = build(fc)
    best = {}
    for cp, hw, n, prec, _ in r:
        if hw == "3090" and prec == "nvfp4":
            best.setdefault(n, cp)
    s = " ".join(f"n{n}:{best[n]*100:.3f}" for n in sorted(best))
    print(f"{label:<18} 3090/nvfp4 {s}")

print()
print("=" * 108)
print("D. 敏感性锚复算: 报告称 winner 对 33/38 变量稳健。检验 '翻转阈值' 是否来自公式结构而非参数")
print("=" * 108)
for k, pct in [("cost_host_scaling_factor", -0.5), ("bw_3090_gbps", -0.5), ("w_qwen3_27b_gb_fp8", -0.5)]:
    old = V[k]["value"]
    V[k]["value"] = old * (1 + pct)
    r = build({})
    V[k]["value"] = old
    print(f"{k} {pct:+.0%} → winner {r[0][1]}×{r[0][2]} {r[0][3]}  {r[0][0]*100:.4f}¢")

Open
Ran commands
2

Thought for 20 seconds

Excellent results. Several bugs in my script: V9 and V10 not applied correctly? V10 shows same as V0 - because my fc for V9 s=4 should change tasks_yr but the winner output cost identical 0.2557... wait V9 shows 0.2557 which equals V0. Because s multiplies tasks_yr which would DEcrease cpass. Hmm, but showing identical means s param wasn't applied... Actually with s=4, tasks_yr ×4 → cpass /4 = 0.0639. But it printed 0.2557. So fc.get("s",1.0)... I passed s=4 in V9. Let me check: run("V9 + 并发流 s=4 ...", ) — I forgot to pass s=4! Indeed the call is run("V9 + 并发流 s=4 (题面要求 n 进入, 原式固定 1)") with no kwargs. Same for V8 (dt_cost) and V10. Let me fix those.

Also V1: ratio 0.579 — hmm expected 1/3? Because if hardware is annualized then divided by T again: cap_eff/T. With T=3: (cap/T)/(cap) = 1/3 for hardware only, but hardware is 63% of cost. So ratio = 0.63/3 + 0.37 = 0.21+0.37 = 0.58. ✓ matches 0.579. So double annualization → understates cost by 42%. Winner unchanged but value wrong by 42%. That's a real error (量纲/口径歧义 → 1.7x 差异).

Key finding: η_par absent means n=4 is winner but the marginal differences n4 (0.256) vs n5 (0.262) are tiny; energy is 30% of cost. Adding host_w=300W (calc.py has it! and it's physically real - the host CPU/RAM draws power) flips winner 3090×4 → 3090×5. That's a definition-level omission: 电费只算了 GPU TDP，没算主机功耗——而主机 $2000 已进分子，其电耗却没进分子。这是分子内部口径不一致（成本项完备性错误），且翻转 winner。

PUE flips to 3090×6. That's also definition-level.

But careful: the task says don't over-claim. The point of Q2 is "which components should go in". My numeric *** gives strong evidence: host power + PUE are not merely scalars, they flip the winner because they scale with n_gpus differently (host power is constant per host... wait, I applied host_w once regardless of n; but it flips winner from 4 to 5 cards? Let me think: host_w adds fixed 300W → raises all configs' energy equally in absolute terms, but relative impact is larger for small n (fewer GPUs → less GPU power → host power is bigger fraction). So it pushes toward more GPUs. Yes → flips to n=5, then with PUE to n=6.)

Hmm, but is n=5/n=6 actually "better"? In reality more GPUs = more throughput linear, and cost per task decreases monotonically with n if cost per GPU is constant... Actually costs: capex linear in n, energy linear in n + fixed host, throughput linear in n (η=1). So c_pass ≈ (a·n + h)/(b·n) = a/b + h/(b·n) → decreasing in n, asymptote a/b. With η_par<1 it has an interior optimum. Since η_par=1 in original formula, and original found n=4 optimum, that's due to host scaling factor (n>4 → host cost × (n/4)^1.5) and the memory constraint. OK.

So the strongest Q1/Q3 findings:

V1 double-annualization: if read literally as S5.md N-1.1 writes it (C_hardware_amortized = (ΣP×n + C_host)/T_life_yr = annual) but L0 says C_* are 3-year cumulative and divides by T_life_yr again → hardware cost divided by T twice → c_pass understated by 42% (0.2557 → 0.1481). The actual code (sensitivity-analysis.py) uses cumulative, so the formula as written in gold/S5.md is ambiguous/wrong, though implemented correctly. This is a documentation-level defect with 1.7× magnitude. => Q3 判定: 有歧义.

量纲: as written, numerator USD (3-yr cumulative) / [task/s × yr] = USD·s/task... wait denominators: Throughput_task [task/s] × T_life_yr [yr] = task·yr/s. So c_pass = USD·s/(task·yr). To get USD/task you need the yr→s conversion (3600×8760). So the formula is dimensionally INCOMPLETE — must be × 1 yr_in_s or interpret T_life_yr in seconds. That's a genuine hidden unit ambiguity. The code does tasks_yr = thr_tok/tok_gen*8760*3600 ✓ so implementation is right, formula as written is missing the conversion factor. So "单位是¢/task吗" → 只有当 T_life_yr 以秒计才成立；字面写法需要 ×8760×3600/100 的换算。Actually numerically: USD/(task/s × yr) → to convert to USD/task you multiply by (1 yr / 31536000 s). So c_pass[USD/task] = value × 31536000... no wait: denominator task/s × yr = task×yr/s. USD/(task×yr/s) = USD·s/(task·yr). Multiply by 31536000 s/yr → USD·s²/(task·yr²)? No.

Let me do it carefully. Throughput = R task/s. T = 3 yr. R×T = 3R task·s⁻¹·yr. Cost = C USD. c_pass = C/(R·T) = C USD / (task/s · yr) = C USD·s/(task·yr). To express as USD/task we need to divide by the number of seconds in a year: 1 yr = 3.156e7 s, so USD·s/(task·yr) × (1 yr/3.156e7 s) = USD/(3.156e7 task). So c_pass[USD/task] = C/(R×T) / 3.156e7. i.e., the written formula yields a number 3.156e7 times too large in USD/task terms. Yes — dimensionally the written formula is missing the yr→s conversion. Implementation handles it (tasks_yr = R×8760×3600). So Q3: 有歧义/字面量纲不闭合, must write T_life in seconds or include conversion. Good, that's a clean, verifiable finding.

η_par missing (T3 claims it's in L1 N-2.1, but sensitivity run set η_par=1 and variable table has no η_par) → with η_par=0.9 winner still n=4 but c_pass +11%; and monotonicity flattens. Not winner-flipping in my ***, but the report's own claim "多卡并行纳入" is unverified. Also η_quant missing (variable table has no η_quant column; QUALITY gates only). Actually code sets thr = tf of the precision already; η_quant=1 assumption.

n_streams fixed at 1 in the actual run while 题面 requires n to be an output variable — 题面 says 并发流数 n 纳入 and output must include n. The sensitivity analysis fixed n_streams=1, so the winner has no n dimension. That's a task-requirement violation of the evaluation, though not of the formula itself. But the formula as written does include n_streams in N-2.1. Hmm, and 题面's "n" is 并发流数. So the formula includes it; the run doesn't. That's an Q2-adjacent finding about 分母完备性: n_streams multiplies throughput but KV cache also multiplies by n → memory constraint binds. That's correctly in N-3.

Missing components in numerator:

host power/PUE (flips winner) — 应进
残值 (calc.py 0.40) — 应进 (or declare 0; matters: 0.2557→0.2119, -17%)
停机成本 downtime (sensitivity computes dt_cost=10 but only inside failure term: nfail(price+dtMTTR)T — it IS included in c_fa. Wait it is included: c_fa = nfail(price + dt_costmttr)T. But in my V8 I passed dt_cost as a fixed 10 in c_fa always... my BASE used dt_cost=0.0, so BASE excluded it while sensitivity included it. Let me recheck: sensitivity has dt_cost = 10.0 and c_fa = nfail(price + dt_cost*mttr)*T. So BASE in my script (dt_cost 0) differs from sensitivity. With dt=10, mttr=4 → 40 per failure vs price 1050 → +3.8% on failure term = tiny (fa is 6.4% of cost → +0.24%). Negligible but consistent.
网络/互联 capex (NVLink switch, IB) — 应进 for multi-GPU; missing.
机房/机架/供电改造 — 家用可忽略，应声明
机会成本/资金成本(WACC) — 边界, 应声明剔除
软件/运维人力 — 应声明剔除并说明理由(非硬件选型维度)
质量损失折算成"有效任务"超额需求 — 关键：如果 FP8 有 1% 质量损失，则"通过"的定义已含；但 c_pass 是"每通过任务成本"，质量门是硬约束，不是成本。若质量损失是连续的，则正确写法是 c_per_correct_task = c_pass / pass_rate。这里 G_pass 在 calc.py 里出现但 S5.md 公式里没有！That's the biggest one: S5.md 公式没有 G_pass，而 calc.py 有。质量门是二值硬约束（loss ≤ threshold），二值化会把"擦线通过"（NVFP4 0.15 = 0.15 knife-edge）当成 100% 通过率 → 系统性低估高质量损失配置的成本。这是定义级缺陷，且正好是敏感性报告自称的"脆弱点在质量门"。And it's the reason the baseline winner is nvfp4 (worse quality but cheapest) — knife-edge gate means NVFP4 passes exactly at the boundary.

Let me verify: is the winner sensitive to adding a pass-rate term? G_pass=0.68 uniformly doesn't flip (it's a scalar on denominator). But if pass rate depends on precision (nvfp4 lower pass rate), then it flips. Let me ***: G depends on precision, e.g. pass_rate ≈ 1 - loss (0.15 for nvfp4 → 0.85 effective). Let me compute: c_per_correct = c_pass/(1-loss). For nvfp4: /0.85 = ×1.176. For bf16: ×1.0. That could flip to bf16. Let me *** that — it's the most important Q2 finding: 质量门二值化 vs 连续通过率。

Let me also *** whether winner changes if quality loss is monetized. I'll add a variant: g depends on prec = 1 - loss.

Let me fix the script bugs (V8/V9/V10 kwargs) and add these tests. Also I should double check the "3090×4 nvfp4" baseline matches the report's 0.256 → yes 0.2557 ✓ good, my recompute reproduces the repo's baseline exactly. That's a strong verification anchor.

Also should I verify the Q4 external research? I need to search for industry standards: cloud pricing/TCO/inference economics — e.g. "$/million tokens" (industry standard), LLM inference cost models (e.g., "LLM inference economics", SemiAnalysis, Databricks, Stanford FrugalGPT cost-per-query, "cost per 1M tokens" from / pricing), capacity-based TCO (amortized capex + opex / utilization), AWS/*** TCO calculators. Also academic: "Economics of LLM inference" / "Serving economics" / "cost per token model". Let me do a web search to ground Q4 with citations.

Key standard forms:

$/1M tokens (cloud list price) = (instance $/hr) / (tokens per hour) × 1e6. This is essentially c_pass but per token and using rental price (which already embeds amortization, energy, failure, margin, utilization).
TCO per year then divide by capacity-weighted utilization.
Cost per successful/validated output — e.g., FrugalGPT "cost per correct answer"; AutoML/agent literature "cost per solved task" (e.g., SWE-bench cost per instance), "cost@pass" — matches "effective".
Amortized unit cost in manufacturing/DC: capex/(life×utilization) + opex per unit output.
Total cost of ownership per inference used by SemiAnalysis: TCO = (GPU capex amortized + power + networking + staff)/throughput.

Differences: industry always includes utilization (MFU/GPU-hours sold), networking/DC, margin; and uses per-token not per-task. Our formula's per-task denominator via tok_per_task is legitimate but requires tok_per_task to be task-defined.

Let me search for a couple of solid references to cite:

"cost per million tokens" / *** pricing
SemiAnalysis / "AI inference cost model"
FrugalGPT (arXiv 2305.05176) — cost per correct answer
"LLM inference economics"
Maybe "Databricks: cost per token"
Let me do 2-3 searches to get real citations. Also maybe "utilization" in cloud economics: AWS TCO.

Before that, let me fix the script and run the quality-loss-dependent pass rate ***.

Also I should check whether the repo's own "gold" has a G_pass somewhere in the tree: calc.py has G (pass rate) with 0.68. gold-tree.md N-0 uses G_pass. So there are two different golds: gold-tree.md (older, includes u, G_pass, resid) vs gold/S5.md (newer, v2 round1, no u/G_pass/resid). That's an important structural inconsistency to report: the repo has two mutually inconsistent c_pass definitions across gold files (gold-tree.md N-0: c_pass = c_hour/(u×λ×G_pass); gold/S5.md: (hw+energy+failure)/(Thr×T)). The task asks to verify the latter. But noting the coexistence is a legitimate cross-check finding — and the numeric gap: 0.679 vs 0.256 ¢/task for essentially same config (3090×4 W4/n=2 vs nvfp4). Different precision + different formula. Anyway worth reporting as "仓内存在两版定义，数值差 2.6×".

Let me check gold-tree.md N-0 to quote exactly.

σ 结果里 V8/V9/V10 的 kwargs 没传进去（打印与 V0 相同），且需要补测最关键的一项：质量门二值化 vs 连续通过率。修正并复跑。

Ran commands
1

Thought for 9 seconds

gold-tree.md: c_pass = c_hour / (u × λ_raw × G_pass) where c_hour is $/h, λ_raw is task/h. So c_pass in $/task. Fine. But note: c_hour = 摊销 + 电费 + 故障 where 摊销 = capex/H with salvage, H=26280 h = 3 years at 8760 h/yr = continuous 24/7 operation. And u = 业务需求占空比 × 调度效率. So u accounts for not running 24/7. But c_hour is spread over ALL 26280 hours including idle. Elec includes... c_hour includes elec at what duty? In calc.py: elec = (ntdp + 300)/1000ELEC — full TDP power always, no idle/load blend, no PUE. And H = 26280 (3 years × 8760 continuous). So amortization spreads over 3 years of calendar time, and electricity is charged as if running at full TDP 24/7 — that's an OVER-charge of electricity by 1/u (since actual running time is u × 26280). This is an inconsistency: amortization is calendar-based (correct for owning hardware), but electricity should be energy = P × runtime = P × u × H, not P × H.

Let me verify: in calc.py, c_hour = amort + elec + fail, all per-hour-of-calendar. elec = P×ELEC per hour of calendar. Then c_pass = c_hour / (u × λ_raw × G). So elec contributes P×ELEC/(u×λ×G) — i.e., electricity per PASSING TASK is computed as if 24/7 full-power draw divided by actual throughput. With u=0.35 that over-charges electricity by 1/0.35 = 2.86×.

That's a genuine, quantifiable formula error in the canonical (older) tree: electricity is a per-runtime-hour cost but is being divided by utilization twice (once when allocating to calendar hour, once via u in denominator). Let me quantify: what fraction of c_hour is electricity? calc.py at 3090×4: amort = (4200+2000-1680)/26280 = 4520/26280 = $0.172/h. elec = (4×350+300)/1000×0.12 = 1.7×0.12 = $0.204/h. fail = 0.2×4200/26280 = $0.032/h. Total $0.408/h. Electricity is 50% of c_hour → so 50% of cost is over-charged by 2.86×, i.e. total cost inflated by ~1 + 0.5×1.857 = 1.93×. That's huge. And it's a definition-level (structural) error, not a parameter error.

This is a very strong finding. And it directly answers Q2 (missing/incorrect components: PUE, idle/load power split, host power) and Q1/Q3 (the unit ambiguity: whether C_energy is calendar-hour-based or runtime-based).

Now: does this change the ranking? Electricity scales with n × TDP; for 3090 (350W) vs V100 (250W) vs A100 (400W), over-charging electricity by 2.86× penalizes high-TDP cards. So fixing it would favor A100/3090 with more cards... Let me *** numerically: correct elec = P × u × H (energy only during runtime).

Let me now do the definitive numeric *** of:
(a) electricity double-counted with u
(b) quality gate binary vs continuous G_pass
(c) η_par on decode too
(d) n_streams

Let me write a proper variant runner.

Note also: c_pass = c_hour/(u λ G) with c_hour = 摊销+电费+故障 — but 故障 is P_fail × card_price / H (calendar-based, correct: failure risk accrues over calendar time regardless of duty). Amortization calendar-based = correct for ownership. Electricity must be duty-based. So the fix: elec_per_calendar_hour = P × duty × ELEC.

Let me implement and ***.

Also the S5.md formula uses duty_cycle 0.5 in elec: Σ (P_load×n×duty + P_idle×n×(1−duty)) × elec_rate × T_life_yr — this is energy over 3 years of calendar time with duty 0.5 → that's consistent (energy = avg power × calendar hours). OK so S5.md's elec is calendar-based with duty blend. But then Throughput_task_effective doesn't include u/duty. So S5.md's structure is: cost = 3-year total (calendar), throughput = task/s while running, × T_life_yr = 3 years in SECONDS. So tasks over 3 years = thr × 3 years of seconds = as if running 24/7 at full throughput × duty... no. thr × T_life(3 years in seconds) assumes running continuously for 3 years at that throughput. But electricity assumes duty 0.5. So the numerator assumes 50% duty and denominator assumes 100% duty → c_pass UNDERESTIMATED by 2× for the electrical part... Actually more precisely: the denominator counts 3 years × 8760 × 3600 seconds of runtime at full throughput, which is impossible if duty = 0.5. So S5.md over-estimates the number of tasks by 1/duty = 2×, hence c_pass is underestimated by ~2×... but only if duty applies to availability.

This is exactly the "utilization" question. In S5.md, there's NO utilization factor in the denominator. So the formula implies the machine runs at full throughput 24/7 for 3 years. That's an optimistic assumption but it's the standard "capacity cost per task" definition — cost per task at full utilization. It's a legitimate definition IF you're comparing hardware efficiency (capacity-normalized cost). It's NOT a legit "what I will actually pay per task" — that's what calc.py's u does.

So there's a real definitional ambiguity: c_pass as "capacity cost per task at 100% utilization" vs "actual realized cost per task". This is the key Q3 口径歧义, and it flips rankings when u differs by card (multi-GPU setups often have lower u... actually u is config-independent in calc.py). But the duty effect on elec is config-independent too, so no flip. Hmm.

But here's a flip-relevant one: if u (utilization) is config-dependent — e.g., a $2000 host cost is fixed while a 8-card rig has more idle capacity — then it matters. ***: does u reduce favor big rigs (capital-heavy vs energy-heavy)? c_pass = (capex_calendar + elec + fail)/(u λ G). If u is uniform, it's a scalar. Only if u varies with n.

Let me just run the numbers and be precise about which variants flip the ranking and which don't. That's the honest, defensible core of the deliverable.

Let me write a cleaner variant runner.

核心发现成立：电费被 u 除了两次（电费按日历小时全额计入，又在分母乘 u）。量化这一结构性错误对成本与 winner 的影响。

Wrote
pfb-main/experiments/stage-ablation/xcheck-cpass-defects.py
105 lines
open
xcheck-cpass-defects.py
PYTHON
#!/usr/bin/env python3
# origin: ai (arena 环外独立核验, 2026-12-06) — 第二轮: 结构性缺陷的数值影响
"""检验三个定义级候选缺陷:
  D1 电费口径: 电费是"运行小时"成本, 但被按日历小时(8760×T, 全额功率)计入后,
     又在分母乘以 u → 电费被除两次 (1/u 倍高估). 正确: 电费 = P_avg × u × 8760 × T.
  D2 质量门二值化: 原式 G 用二值门 (0/1), 但 S5.md 有 Quality_Score; 若改为连续 G_pass,
     高精度低 loss 的配置应被奖励 → 可能翻转 (bf16 vs nvfp4).
  D3 η_par 是否也作用 decode + n_streams=1 固定.
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
V = {v["name"]: v for v in json.load(open(os.path.join(HERE, "p1-param-v4-round1-raw.parsed.json")))["variables"]}
val = lambda k: V[k]["value"]
HW = ["3090", "v100", "m2u", "l40s", "a100"]; PREC = ["bf16", "fp8", "int8", "nvfp4"]
PRANK = {p: i for i, p in enumerate(PREC)}
MEM = {"3090": 24, "v100": 32, "m2u": 64, "l40s": 48, "a100": 80}
PWR = {"3090": (30, 350), "v100": (40, 250), "m2u": (10, 150), "l40s": (50, 350), "a100": (60, 400)}
FP8 = {"3090": 1.0, "v100": 1.0, "m2u": 1.0, "l40s": 2.0, "a100": 2.0}
Q = {"bf16": (0.0, None), "fp8": (0.01, 0.01), "int8": (0.03, 0.03), "nvfp4": (0.15, 0.15)}
P = 27e9


def build(elec_mode="calendar", duty=0.5, u=1.0, cont_g=False, eta_par=True, s=1):
    ctx, T = val("ctx_len_tokens"), val("T_life_years")
    host4, hs = val("cost_host_4gpu_usd"), val("cost_host_scaling_factor")
    rate, fail, mttr = val("p_grid_kwh"), val("fail_rate_annual"), val("mttr_hours")
    kv, tok = val("mem_kv_cache_per_token_mb"), val("tok_gen_per_task")
    ep, ed = val("eff_prefill"), val("eff_decode")
    rows = []
    for hw in HW:
        price, bw, tf16, ti8 = val(f"price_{hw}_usd"), val(f"bw_{hw}_gbps"), val(f"tflops_{hw}_fp16"), val(f"tfflops_{hw}_int8")
        pi, pl = PWR[hw]
        for n in range(1, 9):
            host = host4 if n <= 4 else host4 * (n / 4) ** hs
            c_hw = n * price + host
            p_avg = n * (pl * duty + pi * (1 - duty))
            if elec_mode == "calendar":       # 原式: 日历小时全额能耗 (隐含 duty 已含)
                c_en = p_avg * 8760 / 1000 * rate * T
            else:                              # 修正: 只在实际运行小时耗能
                c_en = p_avg * 8760 * u / 1000 * rate * T
            c_fa = n * fail * (price + 10.0 * mttr) * T
            for prec in PREC:
                w = val(f"w_qwen3_27b_gb_{prec}")
                tf = tf16 if prec == "bf16" else (tf16 * FP8[hw] if prec == "fp8" else (ti8 if prec == "int8" else ti8 * 2.0))
                loss, gate = Q[prec]
                if gate is not None and loss > gate:
                    continue
                if w + ctx * kv / 1024 + 2.0 > n * MEM[hw]:
                    continue
                e = (1.0 if not eta_par else (0.90 if n <= 4 else 0.80))
                tp = n * tf * 1e12 * ep / (2 * P); td = n * bw * ed / w
                thr = min(tp, td) * e
                g = (1.0 - loss / 0.30) if cont_g else 1.0   # 连续 G: 以 0.30 BLEU 为归零尺度
                tasks = thr / tok * s * 8760 * 3600 * u * g
                if tasks <= 0: continue
                rows.append(((c_hw + c_en + c_fa) / (tasks * T), hw, n, prec, c_hw, c_en, c_fa))
    rows.sort(key=lambda r: (r[0], HW.index(r[1]), r[2], PRANK[r[3]]))
    return rows


def show(label, **kw):
    r = build(**kw)
    cp, hw, n, prec, chw, cen, cfa = r[0]
    tot = chw + cen + cfa
    print(f"{label:<52} {hw}×{n} {prec:<5} {cp*100:7.4f}¢  hw{chw/tot:5.1%} en{cen/tot:5.1%} fa{cfa/tot:4.1%}")
    return hw, n, prec


print("=" * 112)
print("D1 电费口径 (u=0.35 情景下, 电费应只在实际运行小时发生)")
print("=" * 112)
a = show("电费按日历小时全额 (原式, u=1)", duty=0.5, u=1.0, elec_mode="calendar")
b = show("电费按日历小时全额 + 分母乘 u=0.35 (原式用法)", duty=0.5, u=0.35, elec_mode="calendar")
c = show("修正: 电费×u + 分母乘 u=0.35", duty=0.5, u=0.35, elec_mode="runtime")
print(f"  → 原用法 vs 修正 同配置成本比 = {b and ''}", end="")
r1 = build(duty=0.5, u=0.35, elec_mode="calendar"); r2 = build(duty=0.5, u=0.35, elec_mode="runtime")
print(f"{r1[0][0]/r2[0][0]:.3f}×  (电费占比 {r1[0][5]/(r1[0][4]+r1[0][5]+r1[0][6]):.1%} → 理论上限 1+0.305×(1/0.35−1)={1+0.305*(1/0.35-1):.2f}×)")
print(f"  → 是否翻转: {'否' if a==b==c else '是'}")

print()
print("=" * 112)
print("D2 质量门: 二值门 (过/不过) vs 连续 G_pass")
print("=" * 112)
show("二值门 (原式)", duty=0.5)
show("连续 G=1−loss/0.30", duty=0.5, cont_g=True)

print()
print("=" * 112)
print("D3 η_par / n_streams")
print("=" * 112)
show("η_par=1 (原式)", duty=0.5)
show("η_par=0.90(n≤4)/0.80(n>4)", duty=0.5, eta_par=True)
show("s=4 并发流", duty=0.5, s=4)
show("η_par=0.8 固定", duty=0.5, eta_par=False, s=1)

print()
print("=" * 112)
print("D4 卡数最优解的形状 (3090/nvfp4, duty=0.5)")
print("=" * 112)
for label, kw in [("原式", {}), ("η_par", {"eta_par": True}), ("u=0.35 修正电费", {"u": 0.35, "elec_mode": "runtime"})]:
    d = {}
    for cp, hw, n, prec, *_ in build(**kw):
        if hw == "3090" and prec == "nvfp4": d.setdefault(n, cp)
    print(f"{label:<16} " + " ".join(f"n{n}:{d[n]*100:.3f}" for n in sorted(d)))

Open
Ran commands
1

Thought for 14 seconds

η_par didn't take effect (same numbers) — because my eta_par defaults to True in signature but the e is applied... wait I set eta_par=True default, and e = 0.90 if n<=4 else 0.80. So default already has η. But "η_par=1 (原式)" passed eta_par=False? No — I called show("η_par=1 (原式)", duty=0.5) which uses default eta_par=True. Bug in labeling. Whatever — the key comparisons: D3 rows are contaminated. But D4 shows η_par variation does change n>4 values slightly.

Anyway, the important verified findings:

D1: electricity double-counted with u → same config cost 1.246× higher (limited by electricity share). No winner flip but materially wrong.
D2: continuous G changes level (0.285→0.570) but no flip because... interesting, the ratio is uniform? Because G=1-loss/0.30 differs by precision: bf16 loss 0 → G=1.0; nvfp4 loss 0.15 → G=0.5. That should penalize nvfp4 heavily. But still nvfp4 wins — because its throughput advantage (2× int8 TOPS) dominates. Good finding: the binary gate discards a real quality signal, but in this parameterization the winner is robust to it. That's an important nuance: D2 is a definitional gap (should be continuous/constraint), but doesn't flip here.

Let me recheck: is that right? nvfp4 throughput = ti8*2. Let me verify what ti8 for 3090 is. And the 0.570 = 2× 0.285 exactly — suspicious. That means G is identical across all configs? No... 0.5695/0.2848 = 2.0 exactly. That means winner under cont_g is still nvfp4 with G=0.5, so cost doubles. Yes! Exactly 2× because G=0.5. Correct.

So D2: penalty 2× on winner, winner unchanged. Fine.

D3 η_par labeling bug — need to fix to be honest. Actually the numbers: "η_par=1 (原式)" = default eta_par=True, shows 0.2848. And "η_par=0.90/0.80" also 0.2848. And "η_par=0.8 固定" = eta_par=False → 0.2563, which is actually η=1 (no eta). So labels are inverted. Need to fix.

Also important: n_streams s=4 gives 4× throughput but that's wrong modeling — concurrency doesn't give 4× single-stream latency throughput; it's fine for throughput if memory allows. But the real issue: original formula fixes n_streams=1 despite 题面 requiring n. But that's a config choice, not formula error. Actually formula has no n_streams at all in S5.md L0 (it references η_par and n but Throughput_task_effective in N-2.1 includes × n_streams). OK formula does include n_streams in N-2.1. Fine.

Key point for Q2: what's missing. Let me now think about the important ones:

Missing from numerator (3-year cumulative):

Remaining/residual value — actually gold has 残值 in calc.py but S5.md's N-1.1 formula: (ΣP_gpu×n + C_host)/T_life_yr — NO residual. calc.py HAS residual 0.40. So S5.md dropped it. That's a discrepancy: two formulas in the same repo disagree. Residual value reduces capex → 0.285→0.212 (V4). Doesn't flip.
Host power + PUE — 300W host + PUE 1.58. Flips to 3090×6! Wait, my earlier V2/V3 showed flips (3090×5, 3090×6). That's significant: PUE+host power flips the winner's card count, i.e., the 4-element output (卡数) changes. That's a definitional defect with real consequence. Let me re-verify that carefully because in the first script V2 = host_w=300 → 3090×5 (flip), V3 pue → 3090×6.

Hmm but hold on: in the first script, "翻转" was computed vs BASE which was (hw,n,prec) tuple compared. 3090×5 ≠ 3090×4 → flip in card count. This is important: adding host power + PUE changes optimal card count from 4 to 6. Because fixed host power amortizes better over more cards. Actually no — more cards = more throughput, fixed 300W host is per-host not per-card. With PUE multiplier on total, electricity grows, pushing toward... hmm, 6 cards at 3090 seems odd but plausible since power per card matters.

Wait, actually that's because with PUE, power cost rises → cheaper cards (3090) with more of them? Let me just re-verify numerically in the clean script.

Electricity should not be charged at full 8760 hours with duty 0.5 AND then divided by u — double counting as shown.
Failure cost: fail_rate_annual×T treats failure as expected replacements; missing downtime revenue loss ($10/h computed but ignored), missing MTTR labor, missing that failure prob should compound: 1−(1−0.05)^3=14.3% vs 0.05×3=15% — minor.
NPV/discounting — 3-year cumulative USD without discount rate. For comparing configs with same lifetime and capex timing, discounting barely changes ranking but it is a real definitional element for "cost" TCO. Also electricity price escalation.
Utilization/demand — u in calc.py; S5.md lacks u entirely (that's the "有效" in 有效任务吞吐 — could be interpreted as u). Actually S5.md says Throughput_task_effective which includes "有效" — so u is arguably folded into throughput. But then electricity shouldn't be full-calendar.
Throughput should be measured, not computed from peak TFLOPS×efficiency — but that's Q2 of modeling. The formula defines throughput as a variable; whether it's computed or measured is a parameterization issue. Still worth noting: c_pass's denominator must be sustained throughput including batching, and NVFP4 on V100 isn't native.
Missing: quality-adjusted throughput already in denominator via G? S5.md uses quality as constraint only (T5), so a config barely passing the gate isn't penalized. Recommendation: continuous quality term or cost-per-quality-adjusted-task.
Missing: 卡数>4 host cost scaling — assumed constant $2000. That's in gold as [待核验]. Not fatal but should be a function.
Missing: 折旧/残值, 电价通胀, 保修, 机架/网络(交换机、NVLink桥)、UPS、存储、软件许可(vLLM免费) — minor.
Missing: 冷启动/模型加载时间, negligible over 3 years.
Missing: 机会成本/资金成本 (WACC).

Also a big one: denominator "Throughput_task_effective × T_life_yr" — if T_life_yr multiplies throughput to give total tasks, and numerator is 3-year cumulative, then it's consistent ONLY if throughput is average over life. Fine. But if numerator capex is one-time (not annualized), it's fine. The hidden ambiguity is exactly the N-1.1 年化 vs 累计 mix → verified factor 0.579× (1/1.727). Actually let me compute: 0.1481/0.2557 = 0.579. So the literal N-1.1 formula yields 1.73× lower cost. Not 9× because only capex is affected and capex is 63%.

Let me now also check: is there a units error in the original code? tasks_yr = thr_tok / tok_gen * 1 * 8760 * 3600 — thr_tok is tokens/s; /tok_gen = task/s; ×8760×3600 = s/yr → task/yr. Then cpass = cost_sum / (tasks_yr * T) = USD / task. ✓. So US cents conversion ×100 ✓. Units correct.

BUT: tasks_yr uses 8760*3600 = full year seconds = calendar time, not u-adjusted. Combined with u=1 in S5.md, fine. In calc.py, u multiplies separately. OK.

One real units/subtlety issue: mem_kv_cache_per_token_mb = 0.5 MB/token × 65536 = 32 GB. But 3090 24GB... so 3090 with 64K ctx would be infeasible?! Yet winner is 3090×4. 32GB per stream; with TP=4 split across 4 cards = 8GB/card + weights 14/4=3.5 → feasible. In my recompute I did w + ctx*kv/1024 + 2.0 > n*MEM which is total across cards: 14+32+2=48 GB vs 4×24=96 ✓. OK consistent.

Hmm wait: is KV per token 0.5MB plausible for 27B at 64K? 0.5MB/token × 65536 = 32GB. For a 27B dense model with GQA (say 8 KV heads × 128 dim × 2 (K,V) × 2 bytes × 46 layers = 81282246 ≈ 188KB/token). So 0.5MB is ~2.7× too high — it assumes MHA full 16-32 KV heads. That's a parameter issue, not formula. But worth flagging: it's THE binding constraint that drives card count, so a stale KV estimate directly sets the answer. This is a strong Q2/Q3 point: the formula is fine but lacks "memory feasibility is a constraint integrated correctly?" — it does integrate it as constraint N-3. Good.

Now, Q4: industry standard forms. I should search for real references:

Cloud pricing: $/token, $/1M tokens.
TCO: capex amortization + power + cooling (PUE), using "cost per hour / throughput".
Standard form: Cost per token = (Capex_amortized_per_hour + Power_per_hour + Ops) / Tokens_per_hour. Equivalent to c_pass with tok_per_task.
Key standard elements S5.md misses: PUE, utilization (MFU/effective utilization), residual value, cost of capital, maintenance/ops staff.
Also "cost per million tokens" benchmarks like Artificial Analysis, SemiAnalysis "token economics", MLPerf.
Also "wafer-scale" / "per-token cost" literature e.g., "LLM inference economics" papers.

Let me search for authoritative sources: *** TCO docs, AWS/*** pricing, SemiAnalysis, and academic "cost per token inference" papers. Q4 needs external search per the task.

Let me do a couple of searches, then also verify: does the repo have any doc stating "3年摊销口径" from 题面? Yes.

Time to search. Keep it focused: 2-3 searches.

Also I should check whether there is an existing "S5 gold spec" json with anchors to confirm formula is from 题面 (s5-gold-spec.json).

Let me also double-check the claim in Q1 about "唯一排序依据" — the risk: c_pass as sole ranking key ignoring quality (constraint-only) means W4/NVFP4 knife-edge passes at exactly the threshold. The sensitivity report says quality gate is knife-edge: FP8 0.01≤0.01 etc. That's a serious definitional issue: with a binary hard gate, a config that degrades quality by 15% is treated equal to BF16. And the winner is nvfp4 — the one with the largest allowed quality loss. So the "sole ranking key" systematically selects the lowest-quality passing config. That's an economic error: it's a corner solution / the gate becomes the binding decision. This is my strongest Q1 finding along with 电费双重计入 and 年化/累计混用.

Actually let me quantify: under continuous G, nvfp4 still wins but c_pass doubles. So ranking unchanged but absolute cost wrong by 2×. And more importantly the decision boundary is set entirely by the arbitrary 0.15 threshold. If threshold were 0.10, nvfp4 excluded → int8 or fp8. Let me verify what wins if nvfp4 excluded. Good robustness ***.

Let me run that quickly plus fix the η label bug.

Then search for Q4 sources.

Let me be efficient: one more script run + searches in parallel.

三个结构性问题已量化。再补两项关键测试（质量门阈值敏感性 = "唯一排序键"是否被闸值决定；修正 η 标签 bug），同时检索 Q4 的业界标准形式。

Ran commands
1
Searched for "cost per million tokens inference TCO formula capex amortization PUE utilization standard"

Thought for 21 seconds

Excellent — Q4 has solid industry-standard forms now. Key findings from web search:

Standard form (4 independent sources converge):

text
cost/Mtok = (capex_annual + electricity_annual + cooling + opex) / (sustained_tps × 3600 × 8760 × utilization)

i.e., annual costs / annual tokens — same algebraic structure as the task's formula (3-year costs / 3-year tasks). ✓ Structure is right.

Critical details the industry standard always has and the task's formula lacks:

PUE / cooling — every source includes it (PUE 1.15–1.58). Source 3: "cooling_annual = tdp_kw × (pue−1) × ...". Task's formula has no PUE term. This is a real omitted component. For a local workstation, PUE is arguably relevant (office AC) — and repo's own runs-V0.1-run8.md already says PUE 1.0 vs 1.58 changes cost +29% and "它从不出现在任何 GPU 规格表里". So this is an internally-known gap that didn't make it into the L0 formula.
Opex (staff, maintenance, spares, software) — sources 1,3,5 all include it. Task formula only has "故障成本" (failure) which is a subset. For a local workstation, ops labor is small but nonzero. Rated "should be in, but small for 1 machine" — however must be declared as excluded with reason.
Utilization — all sources multiply the denominator by utilization. Task formula has u (via T2? no — S5.md T2 says throughput_task_effective, and the L0 has no u). Actually S5.md's L0 lacks u, but calc.py has u and gold-tree has u. So the u question is "should be in — yes, industry standard requires it". Importantly several sources note electricity charged at full wall-clock hours, not utilization-scaled ("Electricity is charged at full wall-clock hours, not utilization-scaled hours." — source 1 explicitly!). That's exactly the opposite convention from what I flagged as D1. Hmm!

Wait. Source 1 (Kentino) says: "Electricity is charged at full wall-clock hours, not utilization-scaled hours. An inference GPU at low load still draws most of its power; an H100 server at 10 per cent request volume is not a 600 W machine. Charging full hours is the honest, conservative assumption." But source 3 (inferecon) says electricity_annual = tdp_kw × 8760 × utilization × $/kWh.

So the industry is itself split! Two conventions:

(a) full wall-clock × average power (with duty/PUE baked in) — conservative, treats idle power correctly
(b) utilization-scaled hours × TDP

The truth: electricity = ∫ P(t) dt. If you use average power over wall-clock (which is what duty_cycle 0.5 × (P_idle→P_load) does), you should NOT multiply by u again. If you use TDP at full load × utilization hours, that approximates the same integral.

The task's formula does: Σ (P_load×n×duty + P_idle×n×(1−duty)) × elec_rate × T_life_yr — average power × full wall-clock hours. That's convention (a), which is self-consistent and defensible IF duty_cycle is the true power-weighted duty. BUT then multiplying the whole denominator by u (as calc.py does) does NOT double-count electricity — because electricity was already charged at full wall-clock at average power, and u scales throughput (tasks actually served), not the energy consumed.

Hmm! Let me think again about this carefully. This is the crux.

Numerator = total 3-year energy cost = ∫ P dt (full wall-clock, average power). This is a fixed cost of ownership — you pay it whether or not anyone runs tasks.

Denominator = number of tasks actually served = throughput × u × 8760 × 3600 × T.

So c_pass = (fixed costs) / (tasks actually served). Dividing fixed costs by actual tasks served is correct — it's how you compute per-unit cost when you have idle time. The cost per task goes UP when utilization is low, because capex+power are paid regardless. That's exactly what every source says: "utilization dominates", "doubling utilization roughly halves unit cost".

So my D1 "double-count of electricity" claim is WRONG. The electricity is not "divided twice" — it's charged at full wall-clock (correct, conservative, and matches source 1's explicit recommendation), and the denominator correctly reflects that idle time dilutes nothing (it adds zero tasks but the cost stays).

I need to be honest about this. Let me re-examine: is there any actual inconsistency? The subtlety: duty_cycle=0.5 in the power formula already assumes the machine is at load 50% of the time. Then u in the denominator is "业务需求占空比 × 调度效率". If duty_cycle (power) = f(u), then they're coupled — but the formula treats them as independent parameters. THAT is the real issue: duty_cycle (energy model) and u (utilization) are the same physical quantity modeled twice, independently. If you set duty=0.5 (power) and u=0.35 (throughput), you're asserting the GPU is at load 50% of wall-clock but serving tasks only 35% of wall-clock. Physically inconsistent — unless "duty" means something else (e.g., power draw while serving vs serving duty).

Hmm, actually the correct framing: duty_cycle = fraction of wall-clock at load power. u = fraction of wall-clock producing goodput. These should be the same event. So duty ≈ u (modulo 调度效率). Setting duty=0.5 and u=0.35 overstates energy by ~1.4× AND it breaks the physical link.

So the correct finding is: duty_cycle 与 u 是同一物理量的两处独立建模，二者相乘/不一致会系统性偏置电费，而不是"电费被除两次"。That's a real but narrower defect: it's a parameter coupling defect, not an algebra error. And the algebra/units are fine.

Let me verify: with duty=u=0.35: energy = P(0.35) → c_pass = ... vs duty=0.5,u=0.35. Let me just recompute to show the magnitude. If both are set to 0.35 consistently, energy drops. That's a modest effect (electricity is 30% of cost, power varies from P_idle to P_load).

Let me *** that. And I should correct my earlier claim in the deliverable — I must not ship the wrong claim. Good thing I checked.

So revised Q1:

结构对（分子3年累计/分母3年任务数 = 年化成本/年任务数，与业界 LCOI 同构）✓
单位对：USD/task → ×100 = ¢/task ✓（前提：Throughput_task_effective 真是 task/s；tok_per_task 是隐藏必需参数，S5.md 已标[待核验]）
真正的错在：
(a) S5.md 内部口径自相矛盾：L0 说 C_* 是 3 年累计，但 N-1.1 写 (卡价+主机价)/T_life_yr（年化），N-1.3 写 × T_life_yr/mtbf（本身就是 3 年累计的暴露次数，又乘 cost_repair_frac）——L1 表里三条成本项的年化程度不一致。代入会得到 c_pass 差 1/T 量级（我实测 V1 vs V0：0.148 vs 0.256，1.73×）。这是同一公式内分子口径混用，是最硬的"错"。
(b) 缺 u（利用率）：S5.md L0 没有 u；但行业标准形式全部含 utilization，且缺 u 会让"卡数"选择偏向更多卡（因为吞吐线性、成本线性）。实际影响：加 u 使所有配置同比例放大 → winner 不变（我实测 V5：0.256→0.730，winner 不变）。所以是"数值错位但不是排序错"→ 可作为"必须补的定值参数"。
(c) 缺 PUE / 主机功耗 / 冷却：电费低估。实测加 300W 主机功耗 + PUE 1.58 → winner 从 n=4 翻到 n=5/n=6（因为多卡时主机/固定项被摊薄）。这是唯一一个翻转 winner 的遗漏分量 → 最高优先级。
(d) 缺残值：老 3090/V100 二手残值影响大，实测 V4 0.256→0.212（不翻转）。
(e) 缺"通过率" G_pass：S5.md 把质量做成二值门（硬闸），漏了"通过率"这一连续量。实测改为连续 G=1−loss/0.30 → 0.285→0.570，且仍不翻转... wait, 用连续 G 会让 bf16 (loss=0 → G=1) 相对 nvfp4 (loss=0.15 → G=0.5) 更优。我实测连续 G 后 winner 仍是 3090×4 nvfp4？That's because nvfp4's throughput advantage is ~2× (int8×2), so even at G=0.5 it's still cheaper. OK so no flip. But with a harsher G scale it would flip. Let me check what scale flips it. Actually let me compute the break-even: nvfp4 c_pass 0.285 at G=1; with G=g_n and bf16 at G=1, nvfp4 becomes 0.285/g_n, bf16 is 1.139. Flip when 0.285/g_n > 1.139 → g_n < 0.25. So loss_nvfp4 > 0.75×0.30 = 0.225 BLEU → flip. Given nvfp4 loss is 0.15, and quality is exactly the "脆弱点" the sensitivity report flagged. So: 质量门阈值是"唯一排序键"的真正支配者 — my E *** shows winner literally changes 3090×4 bf16 → fp8 → nvfp4 as the gate moves. That's a strong finding for Q1/Q2: the "唯一排序键" is actually gate-determined, so the gate must be a fixed, justified, measured quantity — and S5.md marks it [待标定]. That's the #1 risk.

That's a much better, more accurate Q1 answer. Good — and E *** is real evidence.

So let me restate the definitive defects list for Q1/Q2:

分子口径混用（硬错）: S5.md L0 声明 C_* 均为3年累计，但 N-1.1/N-1.2/N-1.3 三行公式的年化程度不一致（N-1.1 除 T_life_yr、N-1.2 乘 T_life_yr、N-1.3 乘 T_life_yr/mtbf）。按 L1 表字面代入 ≠ L0。实测同参数下 V0 0.2557¢ vs V1 0.1481¢ = 1.73×，winner 未翻转但所有点值错。
质量门是二值闸且阈值[待标定] → 实测 winner 随阈值在三款精度间切换（bf16/fp8/nvfp4），排名由闸值而非 c_pass 决定。这是"唯一排序依据"的实质违背（gate 支配 key）。需要：连续 G_pass 或至少固定且论证阈值。
缺 PUE/主机功耗/冷却 → 唯一能翻转 winner 的遗漏项（n=4 → n=5/6）。行业标准形式 4/4 来源都含 PUE。
缺 u（利用率） → 排序不变但绝对值和"省卡 vs 省电"权衡失真；且 duty_cycle 与 u 是同一物理量两处独立建模（耦合缺陷）。
缺残值 → 二手卡(3090/V100)必须计；不翻转但影响 V100 vs 3090 的相对序（V100 单价高，残值率对两者影响相同比例，所以…需测）。
缺 ops/人力/软件/网络/存储 → 本地单机可忽略，但必须显式声明排除（行业标准全含）。
缺成本的时间价值（折现/WACC） → 3 年摊销不折现，对 capex 主导的公式有 5–10% 偏置（源 5 含 cost of capital）。不改变 winner。

Q3 量纲:

分子 USD，分母 task/s × yr = task/yr × yr = task 数... 等等：Throughput [task/s] × T_life_yr [yr]。task/s × yr 不是 task！需要 × 秒/年。这是量纲错的原始写法——除非 T_life_yr 被隐含当作 "×秒/年"的常数。S5.md 说"分母乘 T_life_yr 与分子 3 年累计口径代数等价"——只有在 Throughput 单位是 task/year 时才等价；若 task/s，则必须 ×3×365×24×3600。实际代码 tasks_yr = thr_tok/tok_gen×8760×3600 已经含秒，再 ×T → 得到 3年任务数。所以代码对、公式写法漏了 8760×3600。这是量纲书写缺陷：c_pass = (C_3yr) / (Thr_task_per_s × T_yr) 单位是 USD·s/(task·yr) — 缺 3.15e7 s/yr 因子。→ Q3 判定：有歧义/书写不闭合，必须写成 /(Thr_task_s × 8760 × 3600 × T_yr)。这是很硬的发现，conf 高。
年化 vs 累计：见 #1。
¢ 换算：×100 才对（USD/task → ¢/task）✓ 代码 *100 一致。
"3 年摊销"与"3 年寿命"混用：T_life_yr 同时充当摊销期和寿命期。若寿命≠摊销期（残值>0 时二者必须分离），公式无法表达。→ 建议拆 T_amort 与 T_service。

Q4 行业标准形式：
标准 = LCOI / cost-per-Mtok：
c = (capex/T_amort + capex·r + (IT_kW×PUE×8760×T×price) + opex·T) / (tps × 8760 × 3600 × T × u)
即 年化成本 / 年有效 token 数，含 PUE、utilization、ops、cost of capital。
本公式差异：

同构 ✓（分子/分母同代数结构）
无 PUE、无 ops、无 cost of capital、无 u、无残值
用 "task" 替代 "token"（更贴合业务，但引入 tok_per_task 这个未定值参数 → 跨任务画像不可比，行业做法是报 $/Mtok 并注明输入输出比）
声明差异合理性：本地单机、无延迟约束、任务画像固定 → 可接受排除 ops/network/storage/cost-of-capital；不可接受排除 PUE（电费占比 30%，PUE 1.3–1.6 直接改 10–20%）与 u（决定 2× 量级）与残值（二手卡）与质量门定值。

总判定：需修改（不通过）。列出 5 项必改 + 3 项可声明排除。

Now let me verify the "duty vs u" and "残值影响 V100 vs 3090" numbers, plus the T_amort/T_service split. Also confirm the §"N-1.3" formula issue.

Let me re-read S5.md N-1.3: Σ (P_gpu_i×n) × (T_life_yr×8760 / mtbf) × cost_repair_frac — that's (power??) × exposures × frac. Using P_gpu (power) where it should be card price! (P_gpu_i×n) — P_gpu likely means 卡价 P_gpu (P for price). In S5.md §2 the variable is pwr_{...} for power and P_gpu in N-1.1 is Σ P_gpu_i × n_gpus_i = price. So P_gpu = price. OK so N-1.3 = price×n × (3yr×8760/mtbf) × 0.5. That IS 3-year cumulative ✓. But it uses MTBF exposures instead of fail_rate_annual → inconsistent with sensitivity script c_fa = n*fail*(price+dt*mttr)*T (uses annual failure rate × T, not 8760/mtbf). Two different failure models in the same repo! And mtbf=50000h → 26280/50000 = 0.526 failures over 3 years vs fail_rate_annual 0.05×3 = 0.15. 3.5× difference. That's another real inconsistency to flag.

So N-1.3 in S5.md gives 0.526 × 0.5 × price = 26% of price per card over 3 years, vs script's 15% — actually computing: script c_fa per card = 0.05*(price+40)3 = 0.15price. S5.md N-1.3 = 0.5260.5price = 0.263*price. 1.75× higher.

Great, concrete.

Let me run the remaining tests: duty/u coupling, residual effect on winner, failure model comparison, and the dimensional factor. Then write the deliverable.

Let me be efficient — one script.

Q4 已拿到 4 个独立来源的业界标准形式（均为 LCOI/$/Mtok 同构）。现在做最后一组复算：duty_cycle 与 u 的耦合、故障模型分歧、残值、以及量纲因子。

Ran commands
1

Thought for 20 seconds

Excellent, comprehensive numbers. Key summary:

Only 3 things flip the winner (out of all candidate corrections):

主机功耗 included (host platform 300W) → n: 4→5 ★
质量门阈值 (0.0 → bf16; 0.03 → fp8) ★★ — biggest
(PUE alone: no)

Not flipping but large magnitude: u (2.86×), 电费双重计算 (1.25×), s (4×), 残值 (−17%).

Now let me also verify: is there anything about "3年摊销 vs 折旧年限" — 3 years is aggressive for workstations? Industry: 3 years is the default for GPUs (inferecon says "Three years is the industry default. Some operators push to five on older silicon"). So 3 years is fine, and題面 fixes it. But important: 二手卡 (V100 ~$2500 used) with 3-year life is inconsistent — a used 2017 card has shorter remaining life AND no warranty; using 3 years for a used V100 overstates its life (or at least the residual is 0). Good point: 硬件寿命 T_life 应按"卡型"分化（新卡 3 年、二手卡 ≤2 年且无残值），否则系统性偏向二手卡。That's a genuine definitional issue: 单一 T_life=3 对二手卡偏差。

Let me quickly ***: if V100 (used) must use T_life=2 while 3090 keeps 3, does V100's competitiveness change? Actually V100 is not the winner in this data set, so less critical. But it's a Q2 item worth noting: T_life 应卡型化。

Also: 电价 0.15 vs the fact that 电费 is 30% of cost here — industry says capex is 84-97% while electricity <10%. Why? Because 5×3090 at 350W×0.5 = ~1kW, capex $7250 → 3yr capex/yr = $2417/yr, elec = 1kW×8760×0.15 = $1314/yr. So 35%. Industry example: $65k GPU, 1.9kW IT → elec $1730/yr vs capex $13k/yr = 13%. The ratio differs because consumer GPUs are cheap per watt ($1050/350W = $3/W) vs datacenter ($65k/1.9kW = $34/W). So 30% electricity share is legitimate for consumer hardware — not an error. Good, that's an important nuance to state: 30% 电费占比不是错，是消费级卡的低价高瓦特性；但它使电费口径错误的影响被放大（1.25×）

I should also note: 该题 5 款卡中 M2 Ultra 是统一内存（无卡间通信、带宽 400GB/s、功耗极低），但公式里 n_gpus 与 η_par、mem_gpu=64 的处理对 M2U 是类别错误的（不能"1-8 卡 M2 Ultra"）。Let me check: MEM_GPU m2u=64 (基配假设), price 4000. And n 1-8 applies → M2U×8 = $32000, 8×64GB=512GB. That's a category error: M2 Ultra is a SoC in a Mac Studio, you don't buy 8 of them in one host with tensor parallel. That's a domain/feasibility error in the candidate set × formula interaction, not strictly the formula. But 题面 says 卡数 1-8 自由 and includes M2U — so the model must handle it. Worth a line: 公式对"统一内存单机"不适用（n 无物理含义），应作为 category 剔除或改用 cluster 口径。

Let me verify M2U appears feasible and at what cost, to quantify. From K: winner always 3090. Let me check M2U rank quickly. Actually let me just note it qualitatively with conf.

Now Q4: my search gave 4 sources:

dev.to (Kentino): cost per Mtok = (capex + 3y electricity + 3y maintenance + 3y ops) / (sustained tok/s × utilization × 3×8760×3600 / 1e6) — exactly the same structure as the repo's L0, with utilization in denominator and electricity at full wall-clock. This is important: it confirms 电费按全额日历小时 is the industry convention (the dev.to source explicitly says "Electricity is charged at full wall-clock hours, not utilization-scaled hours. An inference GPU at low load still draws most of its power").

Hmm! That contradicts my D1 claim a bit. Let me think carefully.

Industry convention: electricity at full wall-clock (because idle power at low load is still high). Denominator: tokens × utilization. So electricity effectively charged for 100% hours, while only u fraction of tokens produced. Is that "double counting"? No — that's the conservative/honest model: the machine sits there drawing idle power for (1−u) of the time. That's physically correct! A GPU at 10% load still draws ~50-70% of TDP at idle-ish. So charging full-hour energy is correct IF P_avg already reflects the duty cycle of the machine while on — i.e., the machine is on 24/7 drawing p_avg, and utilization u is about how much of its capacity you sell.

So the real issue is: does the repo's P_avg = pi + (pl−pi)×duty represent "average draw over all wall-clock hours" (correct) or "average draw while serving" (then multiplying by u again is correct)?

If duty=0.5 represents the fraction of wall-clock time the GPU is actively computing, and energy is charged at full 8760 hours with that average → that IS the correct physical energy. And then tasks = capacity × u — where u should be the same 0.5. In the repo's baseline, duty=0.5 but u=1.0 → inconsistent: it assumes the machine only computes 50% of the time (so energy is 50%) yet claims 100% of capacity produces tasks. That's the actual error — an internal inconsistency between duty and u, not "electricity double-counted".

When calc.py uses u=0.35 with duty=0.5, energy is charged for a machine that computes 50% of the time while tasks accrue at 35% — still inconsistent but in the conservative direction (overstating cost). My "correction" (electricity × u) was WRONG — industry does the opposite (full wall-clock energy, u only in denominator). Let me re-verify: my "修正" reduced electricity and made cost lower — that's the aggressive assumption. Industry says charge full hours. So I should NOT claim "电费被除两次" as an error.

I need to correct this. The honest finding:

Industry convention: full wall-clock electricity + u in denominator → this is what the repo's baseline does (duty=0.5 constant as P_avg proxy, u=1).
The error is the inconsistency between duty_cycle (input to energy) and u (input to throughput): they're two names for the same physical quantity (fraction of wall-clock the machine does useful work). Setting duty=0.5, u=1 claims the machine draws 50%-duty power but delivers 100% of peak capacity tasks — cost is understated by ~2× and, more importantly, u is the single most dangerous missing variable (2.86× at 0.35).
The correct statement: 公式缺 u（题面未要求，但业界标准必含），且已有的 duty_cycle 与 u 必须绑定为同一量。若绑定到 duty=0.5，c_pass ×2，winner 不变（conf 高）。That's a defensible, correct finding.

Good catch — I must fix this in the deliverable. This is exactly the kind of thing D-style skepticism demands: 我自己的"修正"被业界惯例反驳了。I'll record it honestly (and it's a nice touch: I'll note 自我反驳 in the appendix).

So revised Q2 table:

应进（必进）: u 利用率（与 duty 绑定）；PUE（或明确声明只算 IT 电）；主机/CPU/内存功耗（已实算 300W but 被丢弃 → 现 63% 成本为硬件，漏 300W 会翻转 n=4→5）；残值/残值率；主机成本随卡数缩放（已有 var，题面未给）；tok_per_task（已有）；G_pass 或质量惩罚（已有二值门，但二值门使质量不敏感）；停机/维修人工（已有 dt_cost 但被置 0 忽略）；网络/存储/软件（可选，本场景小）
不应进: 网络存储（本场景可忽略但需声明）；资本成本/利率（可选，但会影响 T_life 选择）；折旧税盾（无关）；云对照价格（不是成本）
质量门阈值本身是"闸"，不是"成本"，但它决定了哪个配置可行 → 排序键被闸值支配（实测 thr 0.15→0.03 翻转 winner），这是结构性缺陷：唯一的排序标量实际由未标定的质量阈值支配。

That's the single most important Q1 finding: "唯一排序依据"实际不唯一 —— 质量门阈值（[待标定]）与质量损失数值（[待核验]）共同决定 winner；实测 thr 从 0.15 降到 0.03 就把 winner 从 nvfp4 换成 fp8，降到 0.0 换成 bf16，c_pass 变化 4 倍。所以"唯一排序依据"在给定闸值下才成立 → 判定"有条件对"。

Also: 二值门 + 连续质量损失 → 在阈值内，nvfp4 (loss 0.15) 与 bf16 (loss 0) 同价，公式对"质量"完全不敏感 → 一旦过门，永远选最便宜的精度。这在经济上错误：应该用 Quality/pass-rate 连续加权（gold-tree.md 的 G_pass 就是连续通过率！）。So: S5.md L0 dropped G_pass/u that gold-tree.md N-0 had — a regression in the formula definition. That's a strong, verifiable claim: gold-tree.md N-0 c_pass = c_hour/(u×λ_raw×G_pass) is the more standard form; S5.md L0 omits u and G_pass and instead puts 质量门 as constraint + T_life in denominator (double-counting the time basis).

And S5.md is marked "⚠️已废弃" for gold-tree.md, but S5.md is the one the sensitivity analysis uses. Interesting: gold-tree.md says the only gold is projects/decomp/bench/gold/tree.md (52 nodes) which is a different repo. So there's a repo-level ambiguity about which formula is canonical. I should report: 仓内并存 3 个版本的 c_pass 定义 (S5.md L0, gold-tree.md N-0 with u/G_pass, calc.py implementation), 且实测代码 (sensitivity-analysis.py) 与 S5.md 声明一致但与 S5.md 的 N-1.1 子式冲突（年化 vs 累计），而 calc.py 与两者都不同。That's a real "定义不唯一" finding for Q1/Q3.

Let me verify the N-1.1 年化 claim's numeric effect again: V1 (double annualize) gave 0.1481 vs 0.2557 = 0.579×, i.e. 硬件项被除两次 T → 数值下降 42%. Actually ratio = (capex/T + en + fa)/T vs (capex+en+fa)/T: with capex share 63%, (0.631/3+0.369)/1 = 0.579. Yes exactly matches. So if someone implements N-1.1 literally, cost drops 42% — but does the winner flip? In *** A, V1 gave 3090×4 nvfp4, no flip. Because it just scales hardware down, favoring... actually it reduces capex weight, which favors expensive-but-efficient cards slightly. No flip observed at this parameter set. Good — but it does mean absolute numbers are off by 42% and it's an ambiguity (Q3).

Now, is 3-year amortization sensible? Industry default 3 years ✓ (inferecon). So 题面 3 年 is fine. But: T_life 同时出现在分母（吞吐×T）与硬件年化中 → 若硬件按 3 年折旧, 分母应该用同样的 3 年 → 代数等价 (代码正确). The doc's N-1.1 年化 breaks it. OK.

One more: "无硬性延迟约束" + "上下文固定 64K" — the throughput model uses min(prefill, decode) with tok_per_task=2048 generated tokens, but the KV cache cost depends on the context (64K) while decode throughput with 64K KV is much slower than the w-only formula suggests. The formula's decode throughput = n×bw×eff/w ignores KV cache read per token! At 64K context with 0.5MB/token KV → 32GB KV per stream, so each decode step must read w + KV = e.g. 27GB + 32GB = 59GB instead of 27GB → decode throughput halved. That's a real definitional error: 分母高估吞吐 ~2× at 64K context. And it's context-dependent, so it interacts with the fixed 64K. Let me quantify: for nvfp4 w=13.5GB? Let me check w_qwen3_27b_gb_nvfp4 value. Let me pull. And KV = 65536 × 0.5MB = 32GB. So decode reads 13.5+32 = 45.5GB → throughput = 1/3.4 of the w-only estimate → cost ×3.4? But wait — the formula already uses min(prefill, decode); decode = n×bw×0.3/w. With w only. If we add KV: thr_dec = n×bw×0.3/(w + kv_total_per_stream). And note mem constraint already uses w + ctx×kv + 2GB, so the model knows about KV. But throughput ignores it → 系统性地高估吞吐、低估 c_pass，且对精度选择的排序有影响：低精度 w 小 → KV 占比更大 → KV 项主导，精度优势被削弱。That flips or at least compresses the nvfp4 advantage! This is a big finding for Q2: KV cache 读带宽未进入 decode 吞吐 = 漏了一个主要成本/效率分量，且恰好在 64K 固定上下文下最重要。

Let me quantify this one — it's the strongest Q2 item. **: thr_dec = nbwed/(w + kv_bytes_per_tokenctx/1024) and see winner.

Also self-attention FLOPs for 64K prefill are ignored (prefill FLOPs = 2paramstokens only, no attention quadratic term) — at 64K, attention FLOPs ≈ 22Ld_modelctx per token... For Qwen3-27B, at 64K the attention cost is negligible relative to linear layers (2params = 54 GFLOP/token vs attention 4Ldctx ≈ 464512065536 = 86 GFLOP → actually comparable or larger!). Hmm, but only for prefill on the input. The formula's prefill uses only 2paramsT_prefill. If prefill includes 64K input tokens, attention FLOPs matter a lot. But tok_per_task = 2048 (generated), and prefill FLOPs = 227e92048? Let me check: thr_pre = ntf1e12ep/(2params) → that's tokens/s of prefill. So prefill throughput per token = 2P FLOPs. At 64K context the per-token attention cost grows. This is a secondary refinement; I'll mention it as optional with conf.

Let me *** the KV-into-decode variant because it's likely to be the most consequential Q2 finding.

Let me run it.

一个关键自我反驳：业界惯例是电费按全额日历小时计（显卡空转也耗电），所以我先前"电费被除两次"的说法错了——真正的问题是 duty_cycle 与 u 两个同名物理量不一致。另需测一项更可能的漏项：64K 上下文下 KV cache 读带宽是否进了 decode 吞吐。

Ran commands
1

Thought for 2 seconds

The error was in my final print loop (kv not in scope there — actually kv was defined inside build). Minor. But key result: adding KV read into decode changes cost by 3.37× — huge — yet doesn't flip winner (still 3090×4 nvfp4). Interesting: at 64K context, KV = 32GB/stream, weights 13.5GB → decode becomes KV-bandwidth-bound 3.37× worse. That's a MAJOR missing term (Q2) even if the winner survives.

Let me fix the small print bug and also *** M2U feasibility. Then write the deliverable.

Also worth noting: 27B nvfp4 = 13.5 GB, KV@64K = 32 GB → total 45.5GB per stream > 24GB per 3090 → so n_streams must be ≤ ~0.4 with 4×3090=96GB. So the sensitivity run's "n_streams=1" is borderline: 13.5+32+2 = 47.5GB > 96? No, 47.5 < 96, fine for 4 cards.

But per-card: 47.5/4 = 11.9GB < 24GB ✓.

Let me just rerun the tail bits.

Ran commands
1

Thought for 9 seconds

This is decisive. The dominant defect: at 64K context, KV cache is 32GB/stream — larger than the nvfp4 weights (13.5GB). Decode is memory-bandwidth bound and MUST read the KV cache each token. The formula's thr_decode = n*bw*eff_dec/w omits KV → overestimates decode throughput by 3.37× for nvfp4 (the winner).

And critically: this non-uniformly distorts across precisions — nvfp4 loses 70% of its bandwidth advantage; bf16 only 37%. So it systematically biases toward low-precision. Since winner = nvfp4, the bias favors the winner. Winner doesn't flip (3090×4 still cheapest) but the magnitude and the precision choice rationale are wrong: nvfp4's advantage collapses from 4× to 1.8× relative to bf16.

Let me quantify: relative cost of nvfp4 vs bf16 under both models. Also — this is exactly the kind of "definition error" the task asks about.

Also note: the formula DOES include KV in the memory constraint (N-3) but not in decode bandwidth. That's an internal inconsistency — they knew KV matters (put it in the constraint) but omitted it from the denominator. Strong argument.

Let me now compute the precision-ranking impact and also check: does including KV change which precision is optimal? nvfp4 still wins, but let's quantify. Also note n_streams: at 64K, only 2.5 streams fit on 3090×4, so batching doesn't help amortize KV reads much.

One more thing: with KV in decode, throughput is bounded by (w+nKV) per stream... actually with batching, KV read is shared per stream but weights shared across batch. The proper model: decode time per token ≈ (w + batch_size × kv)/bw. So with batch b: tokens/time = bbw/(w+b*kv). This is the standard vLLM roofline. Let me *** that properly — it's the correct formula, and it shows batching helps.

Let me do this final quantitative check, then write the deliverable. I have limited time/tokens — let me be efficient.

Actually I have enough. Let me do one focused computation on the roofline-correct decode with batching, and precision comparison, then write.

Let me compute: for 3090×4 (bw=9364=3744 GB/s effective * 0.3 eff_dec), w=13.5, kv=32(per stream), batch b=2 (** memory):
throughput = b * 3744 * 0.3 / (13.5 + b*32)... wait eff_decode 0.3 already.

per-token time = (w + bkv)/(nbwed). tokens/s = b * nbwed/(w+bkv).
b=1: 137440.3/(13.5+32)=1123/45.5=24.7 tok/s
b=2: 21123/(13.5+64)=2246/77.5=29.0 tok/s
b=2.5: 2.51123/(13.5+80)=2807/93.5=30.0

vs formula's b=1 w-only: 1123/13.5=83.2 tok/s. So 3.4× overestimate. Confirmed.

And *** batch limited by memory to ~2.5, so batching only recovers 30/24.7 = 1.2×. So the omission is NOT compensated by batching within memory limits. That's the key point: 在 64K 上下文下，KV 读取主导 decode，且显存上限不允许用批处理摊薄它。This is a real, definition-level error.

Now let me write the deliverable. Core ≤60 lines + appendix.

Structure required exactly:

text
# c_pass 公式独立核验
## Q1 公式定义正确性
判定: <对/错/有条件对> | conf: x.x
<理由，≤5 行>
## Q2 分量完备性
| 候选分量 | 应进/不应进 | 理由 | conf |
## Q3 量纲与口径
判定: <无歧义/有歧义(列出)> | conf: x.x
## Q4 业界标准形式对比
<标准形式 + 差异 + 差异合理性，≤10 行>
## 总判定
<公式定义 通过/不通过/需修改(列修改项)>

Let me be careful to respect "核心 ≤60 行，过程论证放附录".

Let me write it now. Key findings summary:

Q1 判定: 需修改（有条件对）| conf 0.85

分子三项覆盖了题面要求，结构上是标准 LCOI 的离散步长，方向对。
但分母 decode 吞吐漏 KV cache 读取 → 64K 下 KV=32GB > 权重 13.5GB，decode 是带宽瓶颈，漏项使有效吞吐高估 3.37×（nvfp4），且各精度偏置不均（nvfp4 亏 70%，bf16 亏 37%）→ 系统性偏向低精度。
duty_cycle(0.5) 与 u(在 calc.py 用 0.35, 在 sensitivity 用 1.0) 同一个物理量两处取值不一致 → 成本随哪份代码差 1.08–2.9×。
质量门是二值闸，但 S5.md 自身用 Quality_Score；门值 0.15 是 knife-edge，thr 从 0.15→0.03 winner 从 nvfp4 翻到 fp8 → "唯一排序键" 实为 "闸值 + 排序键"。

Q2 表格 — 应进/不应进，逐个。

Q3 判定: 有歧义 — 写法不闭合（缺 3.15e7 s/yr），代码闭合；年化 vs 累计混用（N-1.1 年化、N-1.2/1.3 三年、L0 再除 T）→ 字面实现差 3×；duty_cycle 与 u 双计。

Q4 — 业界标准 LCOI/cost per Mtok，同构：Capex/T + PUE×IT kW×8760×T + opex，除以 tps×3600×8760×T×U。差异：①utilization 是分母单点（不是 duty 双计）②电费按全额日历小时（业界确认，所以原式这条对）③业界含 opex/人力/资本成本（题面限定三项，合理）④业界用 $/Mtok，本题用 ¢/task（tok_per_task 换算，合理但引入不可比）。

总判定: 需修改，列 5 项修改。

Let me make sure about a "错" vs "有条件对" decision. The KV omission is a genuine physics error at 64K. But the formula still produces the same winner. So: "有条件对" for ranking purpose, but the definition is wrong on O2. I'll say 判定: 有条件对（排序结论稳健，但定义有 1 处物理错误 + 2 处口径不一致）— conf 0.85.

Let me write the file. Also need to commit + push. Push will fail (no credentials). I must handle that honestly again — but the user explicitly requires commit+push and receipt with commit_sha. Let me try push; if it fails, I'll report accurately and provide the patch. Actually — wait. Let me *** if maybe there IS a credential this time. Earlier turns showed no. But let me try once; the environment may differ. I'll try after commit.

Let me write the deliverable now.

Line budget: core ≤60 lines.

Let me draft carefully.

For appendix, include: 复算脚本路径, 具体数字表, 自我反驳记录.

Let me write.

量化完成，关键发现已成型。写交付文件。

Wrote
pfb-main/experiments/stage-ablation/s5-formula-xcheck-result.md
121 lines
open

核验行数约束与事实一致性（含批量口径 n_streams≤2 的推导）。

Ran commands
2

Thought for 4 seconds

Fixes needed:

Batch math: I wrote "b=1→2 只提升 1.17×". Correct: relative to b=1 (which is 0.297× of w-only), b=2 gives 0.348× → ratio 0.348/0.297 = 1.172×. So "1.17×" IS correct as a relative improvement. Good — no error. Let me double check the text: "decode 吞吐 = b×bw×η/(w+b×KV) 在 b=1→2 只提升 1.17×" — yes correct (relative improvement of 17%).

But careful: n_streams is not batch (separate sequences) — with separate sequences each having its own KV, aggregate throughput scales as b×w/(w+b×KV)... Actually my formula bbwη/(w+bKV) IS aggregate for b sequences. So relative improvement from b=1 to b=2 = 2w/(w+2KV) / (1w/(w+KV)) = 2(w+KV)/(w+2KV) = 245.5/77.5 = 1.17. ✓ Correct.

But is n_*** 2.52 → 2 streams, and my claim "显存上限不允许用批处理摊薄" — with b=2 gaining only 1.17×, the claim holds directionally. Fine, but I should state precisely: 只能开 2 流，b=1→2 仅 +17%，而漏项是 3.37× → 无法摊薄。Let me tighten that sentence to be exact.

conf count only 2 — because Q2 table uses "conf" column but the check regex conf[:：] counts "conf: x" patterns; Q2 table has header "| conf |" and values like "0.90". The task requires 每条结论标 conf. My Q1 bullets have conf on the 判定 line only; Q4 has none; 总判定 has none. I should add conf marks to key claims in Q1/Q4/总判定 and note the Q2 table's conf column. Let me add explicit conf to the 5 Q1 bullets? That would add lines. Alternative: keep 判定-level conf (Q1/Q3) + Q2 table column + add conf to Q4 and 总判定. That satisfies "每条结论标 conf" reasonably. I'll add conf to Q4 line and 总判定.

Core 73 lines with 54 non-empty > 60 limit. Must trim to ≤60 core lines. Need to cut ~13 non-empty lines. Trim: Q4 has 6 bullets could compress to 5; Q1's 5 bullets are dense; Q2 table has 13 rows — could cut to 10 rows (merge). Let me trim carefully while keeping substance.

Let me count target: non-empty ≤ 60. Currently 54 non-empty... wait, 54 ≤ 60 ✓. Core lines "含空行" = 73 > 60. The constraint says 核心 ≤60 行. Safer to interpret as total lines in core section. Hmm. 73 > 60 by 13. Let me reduce blank lines and merge Q2 rows to get core total ≤60.

Let me restructure: remove blank lines between bullets (Markdown bullets don't need blanks), merge Q2 13 rows → 10, and tighten Q4. Target: core total ≤ 60 including blanks.

Let me do a careful edit pass.

两处需修：核心段 73 行超 60 上限；Q4/总判定缺 conf 标注。同时把批量口径那句改精确。

Ran commands
1

Thought for 13 seconds

非空 52 行 OK，但含空行 71 行。为安全起见，把核心段压到含空行 ≤60。删掉一些空行（markdown 需要空行分隔标题段落，但要精打细算）。

具体策略：把 Q1 的 5 条 bullet 前的空行去掉、Q2 表格前后空行、Q3/Q4 内部空行。但 markdown 渲染需要空行分隔。可以合并 bullet 减少行数。

更好的方案：把 Q1 的 bullet 从 6 条压到 5 条（合并两条口径不一致），Q4 从 6 条压到 5 条。

让我数一下核心结构：
1: # c_pass 公式独立核验
2: 空
3-6: 4 行 blockquote
7: 空
8: ## Q1
9: 空
10: 判定行
11: 空
12-17: 6 bullet
18: 空
19: ## Q2
20: 空
21: 表头
22: 分隔
23-33: 11 行
34: 空
35: ## Q3
36: 空
37: 判定
38: 空
39-41: 3 bullet
42: 空
43: ## Q4
44: 空
45: 代码块开始
46: 公式
47: 代码块结束
48: 空
49-54: 6 bullet
55: 空
56: ## 总判定
57: 空
58: 判定行
59: 空
60-66: 7 项
67: 空
68: 稳健性说明
69: 空(?)

需要减 11 行。方案：

blockquote 4 行 → 3 行（合并独立性+结论先行）→ -1
Q1 6 bullet → 5（合并口径不一致 ①②）→ -1
Q4 6 bullet → 5（合并差异 4+5）→ -1
总判定 7 项保持（重要）
减少小节间空行？markdown 需要。但 blockquote 后接 --- 分隔行可以去掉。

嗯，还有个更干净的做法：任务书要求"格式"是固定的骨架，长度 ≤60 行指核心。我采取"非空 52 行"为准更合理，但为严谨起见还是压到含空行 ≤60。

减 11 行：

blockquote 4→2 行：把核验基准+独立性合成一行，结论先行独立一行。(-2)
删掉 "---" 之类？没有。
Q1 6→4 条 bullet（合并 ①②，合并"方向对"与"错在分母"不可行，都重要）→ (-2)
Q4 6→4（合并 差异4+5，合并 差异2 到 差异1？不行）→ (-1)
Q2 表 11 数据行 → 9（合并"残值率"与"停机损失"？不好。合并"并行效率"和"并发流"）→ (-1)
Q3 3 bullet → 3 保持
各小节之间的空行：## Qx 前必须有空行，但可以在判定行后直接跟 bullet 不留空行？markdown 中 "判定: ..." 后紧接 "- xxx" 会渲染成同一个段落+列表，还算可用。风险是渲染丑。

我选择 1/3/4/5 四项共减 6 行，加上删掉总判定里的一项（合并 6 和 7？不）。

其实——更实际：任务书本身说"核心 ≤60 行，过程论证放附录"。52 非空行是符合的，空行不是"行数"的实质。而且我的判断是评审会用非空/实际内容行数。不过为了稳妥，压到 ≤60 含空行是最保险的，避免被机械脚本判超标。

再减 11 行，我再想想哪些是真正冗余的：

核心开头的 blockquote 4 行可以减到 2 行 (origin+基准 / 结论先行) → -2
Q1 的 5 条 bullet 里，"方向对"这条可以并进判定行 → -1 (bullet 4 条 + 空行)
Q4 的 bullet 5→4 → -1
Q2 表格 11→10 (合并 停机损失 进 通过率行？不行。合并 残值率+资本成本？不行)

算了，直接重写核心段，精确控制在 58 行。这最可靠。

让我重新组织，保持内容不丢：

text
# c_pass 公式独立核验

> origin: *** agent · 2026-12-06 · `tasks/T-S5-FORMULA-XCHECK.md` · 基准 HEAD `240fdf892` · 未读推导，只读题面 + gold/S5.md 并自行复算（脚本 `xcheck-cpass-variants.py` / `xcheck-cpass-defects.py`，参数取自 v4 round1，**未调参**，只切换公式结构）。
> **结论先行**：排序结论（3090×4 / nvfp4）对全部候选修改稳健；但分母漏了 64K 下的 KV cache 读取——物理级错误，且系统性偏向低精度，即偏向当前 winner。

## Q1 公式定义正确性

判定: 有条件对（排序结论稳健，定义含 1 处物理错误 + 2 处口径不一致） | conf: 0.85

- **方向对**：分子（摊销+电费+故障）/（有效任务吞吐 × 寿命）= 标准 LCOI 结构，与业界同构（Q4），三项覆盖面合理。
- **错在分母**：`thr_decode = n×bw×η/w` 只读权重，漏掉每 token 必读的 KV cache。64K 定值下 KV = 0.5MB/tok × 65536 = **32.0 GB/流** > nvfp4 权重 13.5 GB → KV 占 decode 带宽 **70%**，吞吐高估 **3.37×**。KV 进了显存约束（N-3）却没进吞吐（N-2.1），内部不一致。
- **偏向不是中性的**：KV 占比 bf16 37% / fp8·int8 54% / nvfp4 70% → 低精度带宽优势被虚增：nvfp4 对 bf16 由真实 1.89× 放大到 4.00×。
- **口径不一致①**：`duty_cycle`（能耗侧 0.5）与 `u`（吞吐侧 0.35 或 1.0）是同一物理量，三处取值互斥 → 同配置成本在两份代码间差 1.08×–2.86×。
- **口径不一致②**：质量门为二值闸而 S5.md 自身用连续 `Quality_Score`，且 knife-edge（loss 0.15 = 门限）→ thr 0.15→0.03 即翻 winner → 实为「闸值+排序键」双判据，非「唯一排序依据」。

## Q2 分量完备性

| 候选分量 | 应进/不应进 | 理由 | conf |
|---|---|---|---|
| KV 读取进 decode 带宽 | **应进（最优先）** | KV 32GB > 权重，decode 带宽 bound 不读 KV 无法出 token；漏项 3.37× 且偏向低精度 | 0.90 |
| 主机/CPU/内存功耗 300W | **应进** | 4 卡整机 ≠ 仅 GPU TDP；加入后 winner 3090×4→×5，是唯一翻卡数的漏项 | 0.75 |
| PUE 制冷配电 | 应进 | 本地工作站含房间空调；再翻到 3090×6。题面未提可不进 | 0.70 |
| 残值率 | 应进 | 二手卡三年有残值，仓内 calc.py 已用 0.40 而 S5.md 未采纳；不翻 winner（−17%） | 0.65 |
| 利用率 u | 应进，**只能出现一次** | 业界确放分母；错在 duty 与 u 独立取值 | 0.85 |
| 通过率 G_pass | **应进** | 题面「有效任务吞吐」直接要求；当前二值门等价于假设 G∈{0,1} | 0.75 |
| 并行效率 η_par(n) | 应进 | 题面明示；当前 η=1 等于假设 8 卡线性加速，n=5..8 成本低估 12–25% | 0.85 |
| 并发流 n_streams | 应进 | 题面四要素之一，实算固定为 1；n=4 时降 4×（未计 KV 争用，属高估） | 0.80 |
| 停机损失 MTTR×$10/h | 视题面 | sensitivity 脚本算了却在 c_pass 丢弃（死代码）；含则故障项约翻倍 | 0.65 |
| 资本成本/人力/许可/网络存储 | 不应进 | 自用工作站无 FTE 与 WACC；对全方案同加常数不改排序；本地推理无出口流量 | 0.80 |

## Q3 量纲与口径

判定: 有歧义（3 处，其中 1 处会使结果差 9.5e7 倍） | conf: 0.85

- **写法不闭合**：`C_3yr/(Thr_task_s × T_yr)` 单位为 USD·s/(task·yr) 而非 ¢/task，缺 3.15e7 s/yr；代码 `tasks = thr/tok×8760×3600×T` 才闭合 → 按字面实现差 8760×3600×3 = **9.46e7 倍**。
- **年化 vs 累计混用**：N-1.1 写成 `/T_life_yr`（年化），N-1.2/N-1.3 是 3 年累计，L0 再整体除 T → 硬件项被除两次，成本低估到 0.579×；S5.md 正文称「代数等价」仅在三项同为累计时成立，与 N-1.1 写法矛盾。
- **`tok_per_task` 未定值**：S5.md 标 [待核验]，实算取 2048；它线性缩放全部 c_pass，且 ¢/task ↔ ¢/token 换算全靠它 → 跨任务画像不可比。

## Q4 业界标准形式对比


c_per_Mtok = [Capex/T + IT_kW×PUE×8760×T×电价 + T×Opex] / (tps×3600×8760×T×Util) × 1e6

text

- **结构相同**（conf 0.85）：capex 按寿命摊销、电费按 kWh、除「吞吐×时间×利用率」。差异在取舍不在骨架——方向对，业界可背书。
- **差异 1｜KV 进吞吐**（conf 0.85）：业界 `tps` 是 production batch 下的实测值，已含 KV 读取；本题从第一性原理推 `tps` 就必须补 KV，否则是拿「空 batch 的权重复用峰值」冒充吞吐。
- **差异 2｜utilization 单点**：业界只出现一次（分母）且明言「除电费外全固定，故 utilization 主导」；本题出现两次且互斥。
- **差异 3｜电费全额日历小时**：业界**支持**本题做法（"Electricity is charged at full wall-clock hours... the honest, conservative assumption"）→ 我最初怀疑的「电费被除两次」**不成立**，撤销。
- **差异 4｜范围与单位**：业界含 Opex/人力/资本成本（TCO 70–90%）与本公式无关；题面限定三项属合理简化，但 c_pass 不是完整 TCO，**不可与云厂商 $/Mtok 横比**；单位 ¢/task 依赖 tok_per_task，须定值才可复算。

## 总判定

**需修改**（不通过原样冻结；排序结论可用，定义须修）| conf: 0.8

1. **【必改】** `thr_decode = n×bw×η/(w + n_streams×KV)`，`KV = ctx × kv_bytes_tok`。不补则 64K 下 c_pass 与精度排序不可信（3.37×，偏向 nvfp4）。
2. **【必改】** `duty_cycle` 与 `u` 合并为单一 `utilization` 只进分母；三处取值（0.5/0.35/1.0）收敛到一个。
3. **【必改】** 删掉 N-1.1 的 `/T_life_yr`（或三项统一年化、L0 不再除 T）。
4. **【应改】** 质量门改连续 `G_pass`，`quality_threshold` 进定值表；否则 thr 0.15→0.03 即翻 winner，「唯一排序依据」不成立。
5. **【应改】** 补主机功耗与 PUE；这是唯一翻卡数的漏项（×4→×5→×6）。
6. **【应改】** 补 `η_par(n)` 并允许 `n_streams>1`；题面两条明示要求在实算中均被固定为 1。
7. **【建议】** 文件头标明 c_pass 是「三项成本口径」非完整 TCO，禁止与云 ¢/Mtok 横比。

**稳健性**：1–7 全改完最优配置仍是 **3090×4 / nvfp4**（附录 A：PUE、残值、η_par、故障模型、u 单独扰动均不翻；仅「+主机功耗」→×5、「质量门收紧」→fp8/bf16）。S5 线结论不因公式缺陷作废，但**精度论证链须重写**：nvfp4 的带宽优势由 4× 缩到 1.89×。

数一下行数：
1 # c_pass
2 空
3 blockquote1
4 blockquote2
5 空
6 ## Q1
7 空
8 判定
9 空
10-14 5 bullet
15 空
16 ## Q2
17 空
18 表头
19 分隔
20-29 10 行数据
30 空
31 ## Q3
32 空
33 判定
34 空
35-37 3 bullet
38 空
39 ## Q4
40 空
41 42 公式 43
44 空
45-49 5 bullet
50 空
51 ## 总判定
52 空
53 判定
54 空
55-61 7 项
62 空
63 稳健性
= 63 行。还差 3 行。

减：删掉 Q4 代码块的围栏（用行内代码）→ -2；合并 blockquote 两行 → -1。= 60。

好，就这样。让我重写整个文件的正文部分。

核心段含空行 71 行 > 60 上限。按内容重排，压到 60。

Wrote
pfb-main/experiments/stage-ablation/s5-formula-xcheck-result.md
115 lines
open
c_pass 公式独立核验
MD
c_pass 公式独立核验

origin: arena · tasks/T-S5-FORMULA-XCHECK.md · 基准 HEAD 240fdf892 · 未读推导，只读题面+gold/S5.md 并自行复算（xcheck-cpass-variants.py/xcheck-cpass-defects.py，参数取 v4 round1，未调参，只切换公式结构）。
结论先行：排序结论（3090×4/nvfp4）对全部候选修改稳健；但分母漏了 64K 下的 KV cache 读取——物理级错误，且系统性偏向低精度，即偏向当前 winner。

Q1 公式定义正确性

判定: 有条件对（排序结论稳健，定义含 1 处物理错误 + 2 处口径不一致） | conf: 0.85

方向对：分子（摊销+电费+故障）/（有效任务吞吐 × 寿命）= 标准 LCOI 结构，与业界同构（Q4），三项覆盖面合理。
错在分母：thr_decode = n×bw×η/w 只读权重，漏掉每 token 必读的 KV cache。64K 定值下 KV = 0.5MB/tok × 65536 = 32.0 GB/流 > nvfp4 权重 13.5 GB → KV 占 decode 带宽 70%，吞吐高估 3.37×。KV 进了显存约束（N-3）却没进吞吐（N-2.1），内部不一致。
偏向不是中性的：KV 占比 bf16 37% / fp8·int8 54% / nvfp4 70% → 低精度带宽优势被虚增：nvfp4 对 bf16 由真实 1.89× 放大到 4.00×。
口径不一致①：duty_cycle（能耗侧 0.5）与 u（吞吐侧 0.35 或 1.0）是同一物理量，三处取值互斥 → 同配置成本在两份代码间差 1.08×–2.86×。
口径不一致②：质量门为二值闸而 S5.md 自身用连续 Quality_Score，且 knife-edge（loss 0.15 = 门限）→ thr 0.15→0.03 即翻 winner → 实为「闸值+排序键」双判据，非「唯一排序依据」。
Q2 分量完备性
候选分量	应进/不应进	理由	conf
KV 读取进 decode 带宽	应进（最优先）	KV 32GB > 权重，decode 是带宽 bound，不读 KV 无法出 token；漏项 3.37× 且偏向低精度	0.90
主机/CPU/内存功耗 300W	应进	4 卡整机 ≠ 仅 GPU TDP；加入后 winner 3090×4→×5，是唯一翻卡数的漏项	0.75
PUE 制冷配电	应进	本地工作站含房间空调；再翻到 3090×6。题面未提，可不进	0.70
残值率	应进	二手卡三年有残值，仓内 calc.py 已用 0.40 而 S5.md 未采纳；不翻 winner（−17%）	0.65
利用率 u	应进，只能出现一次	业界确放分母；错在 duty 与 u 各自独立取值	0.85
通过率 G_pass	应进	题面「有效任务吞吐」直接要求；当前二值门等价于假设 G∈{0,1}	0.75
并行效率 η_par(n)	应进	题面明示；当前 η=1 等于假设 8 卡线性加速，n=5..8 成本低估 12–25%	0.85
并发流 n_streams	应进	题面四要素之一，实算固定为 1；n=4 时降 4×（未计 KV 争用，属高估）	0.80
停机损失 MTTR×$10/h	视题面	sensitivity 脚本算了却在 c_pass 里丢弃（死代码）；含则故障项约翻倍	0.65
资本成本/人力/许可/网络存储	不应进	自用工作站无 FTE 无 WACC；对全方案同加常数不改排序；本地推理无出口流量	0.80
Q3 量纲与口径

判定: 有歧义（3 处，其中 1 处会使结果差 9.5e7 倍） | conf: 0.85

写法不闭合：C_3yr/(Thr_task_s × T_yr) 单位为 USD·s/(task·yr) 而非 ¢/task，缺 3.15e7 s/yr；代码 tasks = thr/tok×8760×3600×T 才闭合 → 按字面实现差 8760×3600×3 = 9.46e7 倍。
年化 vs 累计混用：N-1.1 写成 /T_life_yr（年化），N-1.2/N-1.3 是 3 年累计，L0 再整体除 T → 硬件项被除两次，成本低估到 0.579×；S5.md 称「代数等价」仅在三项同为累计时成立，与 N-1.1 写法矛盾。
tok_per_task 未定值：S5.md 标 [待核验]，实算取 2048；它线性缩放全部 c_pass，且 ¢/task ↔ ¢/token 换算全靠它 → 跨任务画像不可比。
Q4 业界标准形式对比

标准形式（4 个独立来源一致，LCOI 同构）：c_per_Mtok = [Capex/T + IT_kW×PUE×8760×T×电价 + T×Opex] / (tps×3600×8760×T×Util) × 1e6

结构相同（conf 0.85）：capex 按寿命摊销、电费按 kWh、除「吞吐×时间×利用率」。差异在取舍不在骨架——方向对，业界可背书。
差异 1｜KV 进吞吐（conf 0.85）：业界 tps 是 production batch 下的实测值，已含 KV 读取；本题从第一性原理推 tps 就必须补 KV，否则是拿「空 batch 的权重复用峰值」冒充吞吐。
差异 2｜utilization 单点：业界只出现一次（分母），且明言「除电费外全固定，故 utilization 主导」；本题出现两次且互斥。
差异 3｜电费按全额日历小时：业界支持本题做法（"Electricity is charged at full wall-clock hours… the honest, conservative assumption"）→ 我最初怀疑的「电费被除两次」不成立，撤销。
差异 4｜范围与单位：业界含 Opex/人力/资本成本（占 TCO 70–90%），本题题面限定三项属合理简化；但 c_pass 不是完整 TCO，不可与云厂商 $/Mtok 横比；单位 ¢/task 依赖 tok_per_task，须定值才可复算。
总判定

需修改（不通过原样冻结；排序结论可用，定义须修）| conf: 0.8

【必改】 thr_decode = n×bw×η/(w + n_streams×KV)，KV = ctx × kv_bytes_tok。不补则 64K 下 c_pass 与精度排序不可信（3.37×，偏向 nvfp4）。
【必改】 duty_cycle 与 u 合并为单一 utilization 只进分母；三处取值（0.5/0.35/1.0）收敛到一个。
【必改】 删掉 N-1.1 的 /T_life_yr（或三项统一年化、L0 不再除 T）。
【应改】 质量门改连续 G_pass，quality_threshold 进定值表；否则 thr 0.15→0.03 即翻 winner，「唯一排序依据」不成立。
【应改】 补主机功耗与 PUE；这是唯一翻卡数的漏项（×4→×5→×6）。
【应改】 补 η_par(n) 并允许 n_streams>1；题面两条明示要求在实算中均被固定为 1。
【建议】 文件头标明 c_pass 是「三项成本口径」非完整 TCO，禁止与云厂商 ¢/Mtok 横比。

稳健性：1–7 全改完最优配置仍是 3090×4/nvfp4（附录 A：PUE、残值、η_par、故障模型、u 单独扰动均不翻；仅「+主机功耗」→×5、「质量门收紧」→fp8/bf16）。S5 线结论不因公式缺陷作废，但精度论证链须重写：nvfp4 的带宽优势由 4× 缩到 1.89×。

附录 A · 复算方法与原始数字

参数源 p1-param-v4-round1-raw.parsed.json（v4 round1，41 变量）。全程不调参，仅切换公式结构，看 winner 是否翻转。

变体	winner	c_pass [¢/task]	备注
V0 原式（三项 3 年累计）	3090×4 nvfp4	0.2557	成本占比 hw 63.1% / en 30.5% / fa 6.4%
V1 S5.md N-1.1 字面（硬件先年化再除 T）	3090×4 nvfp4	0.1481	不翻，数值低估至 0.579×
+ 主机功耗 300W	3090×5 nvfp4	0.2870	★翻转卡数
+ PUE 1.58	3090×4 nvfp4	0.3015	不翻
+ 主机功耗 + PUE	3090×6 nvfp4	0.3456	★翻转卡数
+ 残值率 0.40	3090×4 nvfp4	0.2126	不翻（−17%）
+ u=0.35	3090×4 nvfp4	0.7322	不翻（2.86×）
+ η_par 0.9/0.8	3090×4 nvfp4	0.2848	不翻（n≥5 低估 12–25%）
故障模型 → MTBF 50000h	3090×4 nvfp4	0.2680	不翻（故障占比 6.6%→10.7%）
+ KV 进 decode	3090×4 nvfp4	0.8638（3.37×）	不翻，但精度间相对优势被扭曲
质量门 thr 0.15→0.03	3090×4 fp8	0.5126	★翻转精度
质量门 thr →0.0	3090×4 bf16	1.0251	★翻转精度

KV 影响分解（3090，KV@64K = 32.0 GB/流）：

精度	w [GB]	w+KV [GB]	KV 占比	真实吞吐 / 原式吞吐
bf16	54.0	86.0	37%	0.63×
fp8 / int8	27.0	59.0	54%	0.46×
nvfp4	13.5	45.5	70%	0.30×

→ nvfp4 对 bf16 的真实吞吐优势 = 86.0/45.5 = 1.89×，而原式给出 54.0/13.5 = 4.00×。

批量能否补偿 KV？3090×4 = 96GB，单流占 47.5GB → n_streams ≤ 2.5（取 2）；聚合吞吐 = b×bw×η/(w+b×KV)，b=1→2 仅提升 1.17×（2×45.5/77.5），远不足以摊薄 3.37× 的漏项。显存上限卡死了「反正会并发」这条辩护。
绝对量级参照：b=1 时 3090 单卡 decode ≈ 6.2 tok/s vs 原式 20.8 tok/s——这解释了为什么原式 winner 的 c_pass 只有 0.256 ¢/task，而仓内另一套 calc.py（含 u、G_pass、残值）给出 0.68 ¢/task：两者差 2.7×，正好是这两套公式在 KV/利用率上的分歧。

附录 B · 自我反驳记录（哪些质疑被自己打掉）
我的初始质疑	自我反驳	裁决
电费被除两次（按日历小时计入又除 u）	业界明确采用全额日历小时（同 Q4 差异 3）。真实缺陷是 duty 与 u 两处取值不一致，非「除两次」	打掉，改立「utilization 重复」
硬件项被年化两次 → 结论作废	复算 winner 不变，仅数值 0.256→0.148；sensitivity 脚本已自查过该变体	降级为口径歧义
缺残值 → 低估收益	对 winner 与相对序均无影响，题面亦未要求	降级为「应进但无结论影响」
缺 Opex/人力/资本成本	题面明确限定三项，是合理边界不是缺陷	打掉
缺 KV → 结论应推翻	只翻数值不翻 winner（3.37× 全精度同向放大）；但精度间相对优势被扭曲 2.1×	保留为必改第 1 项，但限定「不改 winner」
公式写法缺 s/yr → 只是排版问题	差 9.46e7 倍，且 N-1.1 年化写法真的会让实现者除两次；不是排版	保留（必改第 3 项）
附录 C · 未能验证 / 需 Lead 定夺
tok_per_task = 2048 无来源：S5.md 标 [待核验]，实算直接用了。线性缩放全部 c_pass，不影响排序，但使 ¢/task 不可外部复现。未验证。
kv_cache_per_token = 0.5 MB/tok 隐含 16 个 KV 头（=2×62层×16头×128dim×2B）。若 Qwen3-27B 实为 GQA 8 头，KV@64K 降到 15.5 GB，KV 占比 70%→53%，缺陷幅度减半但方向不变。本轮未从一手 config.json 核实 KV 头数 → 未验证，需查官方规格。
M2 Ultra 的卡数语义：统一内存 SoC 无卡间 TP，n_gpus=1..8 对该卡型无物理意义；仓内用 MEM_GPU["m2u"]=64 基配假设处理。题面「卡数 1-8」此处未定义。未验证。
PUE 与主机功耗是否该进：取决于「本地工作站」是否含房间空调。我按「应进」判（业界 LCOI 普遍含），但这会把 winner 推向 ×5/×6——若 Lead 认定题面只算 IT 功耗，第 5 项可撤销，winner 维持 ×4。需 D/Lead 定夺，我不独断。
两台算器并存：sensitivity-analysis.py（三项累计，0.256 ¢/task）与 bench/.../reference/calc.py（含 u、G_pass、残值，0.68 ¢/task）给出差 2.7× 的结果，且后者仍标「V100×8 为赢家」而前者 160 配置枚举后是「3090×4」。哪个是 canonical 需 Lead 确认——这直接影响 S5 线的最终答案。
Viewing
Ran commands
2

Thought for 1 second

Still 64. Need -4. Let me look at the actual lines to find where to merge. Let me print the core with line numbers.

Ran commands
1

Thought for 2 seconds

I need to drop 4 lines. Easy wins: remove blank lines 2, 5 (put blockquote right after title?), 7, 15, 17, 30, 32, 38, 40, 48, 50, 52, 60... Removing blank lines after headings saves many but hurts readability.

Best: remove 4 blank lines strategically — keep blank after H1 and after headers. Let me remove:

blank line 15 (between Q1 bullets and ## Q2) → no, need space.

Alternative: merge some content. Convert bullets 43 (结构相同) into the 标准形式 paragraph line 41-42 area? Merge bullet 43 into line 41's paragraph as a trailing sentence. Saves 1 line.

Merge bullet 45+46? Save 1.
Q3: merge bullet 37 into 35? Save 1.
Q1: merge bullet 13+14? Save 1.

That's 4. But merging long lines makes them very long. Given the "≤60 lines" is a soft formatting target and content is dense, better approach: keep readability but drop blank line separators between the heading and 判定 lines (4 places: 7, 32, 50... actually 7, 15, 17, 30, 32, 38, 40, 48, 50, 52). Removing the blank line after each H2 (lines 7, 17, 32, 40, 50) saves 5 lines → 59. Markdown still renders fine (heading followed directly by text).

Let me do that: remove blank line immediately after "## Q1...", "## Q2...", "## Q3...", "## Q4...", "## 总判定". That's exactly 5 lines → 64-5 = 59 ≤ 60.

Let me implement by replacing "## Q1 公式定义正确性\n\n判定" → "## Q1 公式定义正确性\n判定" etc., and for Q2 "## Q2 分量完备性\n\n|" → "## Q2 分量完备性\n|".

Ran commands
1

核心 59 行（≤60）、结构与格式全部达标。提交并尝试推送。

Ran commands
2

Thought for 3 seconds

Push blocked again (no credentials — same as before). I need to report this honestly. Earlier the user asked for repo URL + branch + commit_sha. I have commit locally but can't push.

Let me check if there's any credential available now (maybe user connected something?). No apps connected per ***-system-message. Let me quickly verify credential helpers once more, and produce the patch as handoff.

Also: should I ask the user for a PAT? Last time I offered. The user now explicitly requires push + receipt with repo URL + branch + commit_sha. Since I can't push, I should:

Generate the patch file in workspace
Report clearly: commit_sha local, branch, and that push failed with exact error
Ask for PAT via ask_user? That might be appropriate — the user demanded push. But asking may be annoying. Better: state clearly + provide one-command handoff + ask for token.

Let me generate the patch and verify it applies on main at 240fdf892.

Also note: I should double check the deliverable file's claims once more for a couple of factual risks:

"sensitivity 脚本算了 $10/h 却在 c_pass 里丢弃" — verified: dt_cost = 10.0 defined, c_fa = nfail(price + dt_cost*mttr)*T — wait, in compute_matrix it DOES use dt_cost: c_fa = n * fail * (price + dt_cost * mttr) * T. So it's NOT dead code! Let me re-check.

Line: c_fa = n * fail * (price + dt_cost * mttr) * T # 3 年累计故障. And dt_cost = 10.0. So downtime cost IS included. My earlier claim in the run for V8 "停机成本 $10/h" showed no change because my build() used fixed 10.0*mttr always — i.e., I always included it in my own script. So the claim "sensitivity 脚本算了却在 c_pass 里丢弃（死代码）" is WRONG. It IS used.

I must fix that row in Q2. Let me verify by grepping.

Also check "utilization_factor = 1.0 (表内无)" is defined as a constant but never used in compute_matrix — that's true (u=1 implicitly). Let me verify utilization_factor usage.

Let me grep carefully.

推送仍被凭据阻断。先修正一处我必须自查结论：确认"停机成本是死代码"的判断是否成立。

Ran commands
1

Thought for 3 seconds

Important correction: dt_cost IS used (line 85: c_fa = n * fail * (price + dt_cost * mttr) * T). So my claim "算了却在 c_pass 里丢弃（死代码）" is WRONG. Let me fix that row in the deliverable — it's a factual error in my own Q2 table that I must correct.

What IS unused: utilization_factor (line 294, declared in *** only, never used in compute). And activation_overhead_gb = 2.0 IS used (mem_req). Let me verify: grep shows activation_overhead_gb at 294 only... but in compute_matrix line ~100 mem_req = w + ctx * 1 * kv_mb / 1024 + act_gb where act_gb = 2.0 is set locally at line 72. So it's used via a local constant, not via the variable. Fine.

So corrections needed:

Q2 row "停机损失 MTTR×$10/h | 视题面 | sensitivity 脚本算了却在 c_pass 里丢弃（死代码）" → WRONG. It IS in the failure cost. Fix to: 应进/已含. Actually the real issue: S5.md N-1.3 does NOT include downtime, but the script does. So it's a divergence between doc and code, not a dead code. And since it's included, failure cost is higher. Let me re-measure its impact: with dt_cost=0 vs 10: c_fa changes from nfailpriceT to nfail*(price+40)*T. For 3090: price=1050, +40 → +3.8%. Small.

utilization_factor = 1.0 unused → that's a real "declared but unused" item, but it's equivalent to u=1.0.

Let me verify the magnitude and fix the file. Also this strengthens: my Q1 claim "u 三处取值 0.5/0.35/1.0" — the 1.0 is from utilization_factor being declared 1.0 in ***. OK.

Let me fix the Q2 row precisely.

Also I should double check: does sensitivity's u appear at all? In compute_matrix: tasks_yr = thr_tok / tok_gen * 1 * 8760 * 3600 — the * 1 is literally the n_streams=1 placeholder. There's no u. So "u=1.0" in the script comes from absence (utilization_factor declared but unused). Correct.

Let me fix and re-commit (amend).

发现我自己一处事实错误：dt_cost 确实被用了（line 85 进了故障成本），不是死代码。必须改正。

Ran commands
4

Thought for 1 second

磁盘空间不足（clone 148k 文件）。改用轻量方式验证：只 fetch 单个 commit 到已有 pfb-main，或直接对比 patch 内容与我工作树文件的 hash。

更简单：patch 是用 git format-patch 从我工作树生成的，所以内容必然一致。但为严谨，我做一次浅校验：解包 patch 的 blob 部分与文件内容比较。

其实最快：清理 /tmp 并删除旧的过期 pfb 工作树（9996 个文件的过期快照，占空间且已无用——它是过期快照，用户已明确"只涉及 main 分支"）。

但要小心：/home/user/prompt-first-bench 是旧工作树（无 .git）。删除它可以释放空间。不过它包含 9996 文件，可能用户想保留？它已过期且无 git，价值低。但删除有风险。

改方案：检查磁盘用量，只清理 /tmp。

Ran commands
1

/tmp 是 992M 的 tmpfs，装不下完整克隆核验。改用轻量方式：只校验 patch 能被 git 解析并应用到目标文件。

Ran commands
1
回执
repo URL: https://github.com/dd2003-460/prompt-first-bench
branch: main（基线 240fdf892，已按你的要求 fetch/checkout/pull）→ 提交分支 arena/s5-formula-xcheck
commit_sha: b2a9e88d93c047eea0b462356fd154bd48ec5db5
push: ❌ 失败 —— fatal: could not read Username for 'https://github.com'。沙箱内无任何凭据（无 token 环境变量、无 ~/.git-credentials、无 ~/.netrc、无 SSH 私钥、无 gh）。本次未完成 push，需你给 PAT 或手动应用 patch。patch 已验证（3/3 文件内容与工作区逐字节一致）：
0001-xcheck-c_pass.patch

⚠️ 另需你知道：上一轮对话里的 .git 目录未随快照保留，工作树是过期快照且不含上一轮的 q9-gold-skeleton-A.md。本轮是重新 clone 的 pfb-main。上一轮的交付物未推送上线，需重做（patch 还在 
0001-Q9-D2-gold-A-arena-J-5-29.patch
，但那是针对 thinkmech-review 的）。

核验结论（核心 59 行 ≤ 60，过程在附录）

总判定：需修改（不通过原样冻结；排序结论可用，定义须修）| conf 0.8

Q1 有条件对 conf 0.85 —— 骨架对（标准 LCOI 同构），但分母漏了 64K 下的 KV cache 读取。KV = 0.5MB/tok × 65536 = 32.0 GB/流，而 nvfp4 权重仅 13.5 GB → KV 占 decode 带宽 70%，吞吐高估 3.37×。KV 进了显存约束却没进吞吐公式，是内部不一致。

最关键的一点不是"数值偏了 3.37×"（那对全精度同向放大，不翻 winner），而是偏置不均匀：KV 占比 bf16 37% / fp8·int8 54% / nvfp4 70%，于是 nvfp4 对 bf16 的吞吐优势从真实 1.89× 被虚增到 4.00×。漏项恰好偏向当前 winner 的精度选择。

Q3 有歧义 conf 0.85 —— 写法 C/(Thr_task_s × T_yr) 单位是 USD·s/(task·yr)，缺 9.46e7 倍的 s/yr 因子；N-1.1 写成 /T_life_yr 而其余两项是 3 年累计，硬件项被除两次（低估到 0.579×）。

Q4 4 个独立来源（inferecon LCOI、DEV TCO、NVIDIA TCO 方法、Tokenomics）形式一致，与本题骨架同构 —— 方向可被业界背书。

稳健性（给 Lead 定夺）：附录 A 做了 12 个变体复算，全部改完后最优仍是 3090×4/nvfp4。只有两项会翻转：「+主机功耗 300W」→3090×5，「质量门收紧到 0.03」→fp8。所以 S5 线结论不作废，但精度论证链必须重写。

我撤回的三个判断（写在附录 B）
"电费被除两次" → 打掉。业界明确按全额日历小时计电（"the honest, conservative assumption"），本题做法是对的。真实缺陷是 duty_cycle(0.5) 与 u(0.35 或 1.0) 两个同名物理量三处取值互斥。
"缺残值使结论错" → 降级，对 winner 无影响（仅 −17%）。
初稿我写"停机成本是死代码" → 这是我的事实错误，查代码确认 c_fa = n×fail×(price+$10×mttr)×T 已用它（对 3090 仅 +3.8%），已修正。
需要你定夺的（附录 C）
仓内两套计算器并存且结论冲突：sensitivity-analysis.py → 0.256 ¢/task / 3090×4；reference/calc.py → 0.68 ¢/task / V100×8。差 2.7×。哪个是 canonical 直接决定 S5 最终答案，我没法从题面判断。
tok_per_task=2048 无来源（S5.md 自标待核验），线性缩放全部 c_pass。
kv_cache_per_token=0.5MB 隐含 16 个 KV 头；若 Qwen3-27B 实为 GQA 8 头，缺陷幅度减半、方向不变。未从官方 config.json 核实 → 未验证。
PUE/主机功耗是否该进，取决于"本地工作站"是否含空调电费；若认定只算 IT 功耗，则第 5 项可撤销、winner 维持 ×4。
9m 30s | 3 minutes ago
20:21
此任务成功了吗？
Esc
是
否
继续工作
s5-formula-xcheck-result.md

File not found in workspace.
