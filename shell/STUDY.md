# Where a tied vault first reaches a limit

**A crown check can miss the critical section.** On the [six-metre example](cases/uniform.cert), 7 kN/m over the full span gives a peak moment of $315/106$ kN m. Moving the same weight to [one half](cases/half.cert) leaves horizontal thrust unchanged at $2520/53$ kN. The peak becomes $250047/24592>10$ kN m at $x/L=63/232$. Both Euler checks pass.

This study supplies **conditional loads and limits** for a roof-to-wall collar investigation. It treats a parabolic cylindrical shell as independent transverse strips. Equilibrium is continuous over each strip. The capacity tests are separate idealizations. A passing calculation gives no construction, seismic, material or connection approval.

## Reproduce

From the repository root with Python 3.10+ and GCC supporting signed 128-bit integers, run

```sh
python3 -I -B shell/study.py
python3 -I -B shell/verify.py shell/cases/*.cert
gcc -std=c11 -O3 -Wall -Wextra -Werror shell/verify.c -o /tmp/strip-check
/tmp/strip-check shell/cases/*.cert
python3 -I -B shell/replay.py
sha256sum -c SHA256SUMS
```

Each verifier prints one **ACCEPT** or **REJECT** per file. Exit codes are 0 for all accepted, 1 for any rejection and 2 for missing arguments. **ACCEPT validates the calculation, including a correctly reported failure.** Read the eight `_ok` fields and their conjunction `pass` for the engineering result. `study.py` also binds every named case to its prescribed inputs and expected failures. Use `study.py --write` to regenerate them. Changing a design limit and recomputing the record describes a different hypothesis. The file format does not authenticate the design brief.

## Relation to the existing calculations

The [original roof calculation](../verify.py) uses uniform service load, active prestress and a crown stress screen. The [original frame result](../results/certificate.json) combines building mass and aggregate story stiffness. This study adds asymmetric load paths, elastic spreading, thermal mismatch, and a limit-point screen. It leaves those calculations unchanged.

The repository review covered all seven files at `17d05bb`. The other merged tip `c59e36c` has the same tree. The open [roof and cooling change](https://github.com/aska-physical/funi-frame/pull/5) at `204551d` covers symmetric virtual-work deflection, tie elongation, camber, convection and cooling. The [acoustics](https://github.com/aska-physical/funi-frame/issues/1) and [storage](https://github.com/aska-physical/funi-frame/issues/2) questions are separate. The [collar issue](https://github.com/aska-physical/funi-frame/issues/3) cites 2181.65 kN horizontal and 307.03 kN uplift per bay. These refer to different load combinations. The collar must distinguish gross arch thrust, tie force, the balance delivered to a column and uplift at each end.

### The 24 m strip

The 3 m tributary width, 1.35 m rise, 5.45 m story and section inputs follow the repository. `bay_inputs()` recovers the dead mass $54831/250$ kg/m², rounds the dead line load to 6.45 kN/m, and adds $3(7.5+4)$ kN/m. It rounds $4(780\cdot 195800+1150\cdot 165000)$ N to 1370 MN. Squared rational bounds round the original section stiffness to 12268 kN m². These rounded inputs define the new problem exactly. The tie is passive, the vault axially inextensible in the shallow approximation. There is no activation or camber credit.

Assumed per-column stiffness is 20 MN/m, local effective length 3 m, and story force 100 kN split equally between eaves. Trial ceilings are 50 kN m bending, 2000 kN tie tension, 400 kN horizontal shear per footing, 391 kN uplift per end (half the repository's 783 kN rounded down), and 1/100 drift. These are sensitivity inputs. The 100 kN force is an equivalent static seismic scenario, with no claim of derivation from a site spectrum.

| Case | Left / right line loads in kN/m | Result at these ceilings |
| --- | --- | --- |
| [Service](cases/bay.cert) | 40.95 / 40.95 | Pass. $H=854446320/394297$, $T=727075440/394297$, $R=127370880/394297$ kN |
| [Warming](cases/heat.cert) | Same, expansion $4/10000$ | Thrust increases, crown moment falls, pass |
| [Snow](cases/snow.cert) | 46.95 / 40.95 | Half-span surcharge 2 kPa, bending fails |
| [Equipment](cases/rack.cert) | 40.95 / 28.95 | The 4 kPa suspended equipment allowance occupies one half, bending fails |
| [Wind](cases/wind.cert) | −12.15 / 6.45 | Dead load with 6.2 kPa half-span suction, slack tie, 90 kN left uplift, bending fails |
| [Uniform suction](cases/suction.cert) | −12.79 / −12.79 | Round $0.9$ times unrounded dead load minus 18.6 kN/m. Each end lifts $3837/25$ kN. Anchor passes, horizontal base shear fails |
| [Shallow](cases/shallow.cert) | Service at 0.68 m rise | Bending, snap, tie and foundation shear fail |

Snow, asymmetric equipment placement, differential expansion and support properties are test scenarios. No site loads or test measurements were collected.

## Why the governing mode changes

### 1. Why can the crown look unchanged?

Let $q_l,q_r$ act vertically downward per horizontal metre, $w=(q_l+q_r)/2$, $d=(q_l-q_r)/2$, $B=wL^2/8$, $D=dL^2/8$. Vertical reactions are $V_a=L(2w+d)/4$ and $V_b=L(2w-d)/4$ by force and moment balance. Put $t=2x/L$ on the left and $t=2(1-x/L)$ on the right, $p=t(2-t)$ and $j=t(1-t)$. The axis is $y=fp$. Taking moments about a cut gives the **entire** beam diagram and its arch correction, with the upper sign on the left.

$$
M_0=Bp\pm Dj,\qquad M=M_0-Hy=Ap\pm Dj,\qquad A=B-Hf.
$$

The thrust line is $M_0/H$ wherever $H\ne0$. `line_a`, `line_c`, `line_b` store its quarter, crown and three-quarter ordinates. All three use the sentinel 0 at $H=0$, when no finite line is defined. For a cut with slope $s=y'$ and $V=M_0'$, the tangent compression and transverse force times $\sqrt{1+s^2}$ are $H+sV$ and $V-sH=M'$ respectively. This gives exact rational projections without evaluating a radical. Pure compressive membrane action requires $H>0$ and $A=D=0$. At the crown $j=0$ even when $D\ne0$.

### 2. Why does thrust ignore the odd load?

Set $J=EI$, tie rigidity $T_e=EA_{\rm tie}$ and one column's lateral stiffness $K$. The two supports resist separation with stiffness $K/2$. Hence $E=T_e+KL/2$ is a force, the combined restraint per unit span strain. In the linear shallow force method take constant $J$, projected length $dx$, and free differential arch expansion $e$. Compatibility follows by making the complementary energy stationary in $H$.

$$
\frac{\partial}{\partial H}
\left[\int_0^L\frac{(M_0-Hy)^2}{2J}\,dx+
L\left(\frac{H^2}{2E}-eH\right)\right]=0.
$$

The opposite $pj$ integrals cancel and $\int_0^1 p^2\,dt=8/15$. Thus

$$
15J(H/E-e)=8fA,\qquad
H=E\frac{8fB+15Je}{8Ef^2+15J}.
$$

If the numerator is negative, remove the tension-only tie and solve with $E_a=KL/2$. Otherwise $E_a=E$. Span strain is $\epsilon=H/E_a$, tie force $T=T_e\max(0,\epsilon)$, and the outward thrust reaching each column is $R=H-T=KL\epsilon/2$. The reported `restraint` always gives the taut value $E$.

Under signed horizontal force $S$, column demands $s_a=S/2-R$ and $s_b=S/2+R$ sum to $S$. Foundation reactions on the frame have opposite signs. The transmitted moments in the same demand convention are $hs_a,hs_b$. Relative to the fixed feet the column displacements are $s_i/K$. Their difference is $L\epsilon$. The worst absolute shear is $|R|+\lvert S\rvert/2$, drift ratio is that shear divided by $Kh$, and uplift is $\max(0,-V_a,-V_b)$. Checking only rigid translation drops $|R|$.

### 3. Why does a half load change the first limit?

With $a=|A|$ and $g=|D|$, one half aligns the signs at **every** $t$. The larger absolute diagram is $ap+gj$. For $a+g>0$ its stationary point and peak are

$$
t_*=\frac{2a+g}{2(a+g)},\qquad
P=\frac{(2a+g)^2}{4(a+g)}.
$$

Use the leftmost maximizer on ties, including $x=0$ for the zero diagram. `station` is $x/L$. Both verifiers independently solve for extrema on each closed half. The challenge suite checks the result against this envelope. It is possible to have a zero crown moment and two nonzero quarter moments.

### 4. Why can local buckling checks pass at a snap?

The local screens use the straight pinned-member value $\pi^2 J/\ell^2$ against horizontal compression $H$ and the fixed-free value $\pi^2 Kh/12$ against the larger vertical reaction. The latter follows from $K=3EI_c/h^3$ and effective length $2h$. See [column boundary conditions](https://web.stanford.edu/class/me111/handouts/lecture_13.pdf). These idealizations omit interaction, initial curvature, bracing failure and geometric stiffness in the sway calculation.

For the separate global screen, constrain the deformed rise to $z$ with shape $zp$. The shallow excess length per span is $8z^2/(3L^2)$ from half the integrated squared slope. Let $\eta=e+8(f^2-z^2)/(3L^2)$. With the tie engaged the potential per horizontal metre is

$$
U(z)=32J(f-z)^2/L^4+E\eta^2/2-(2/3)w(f-z).
$$

Only the even load does work on this coordinate. Stationarity gives

$$
B(z)=I+bz-cz^3,\quad I=12Jf/L^2,\quad c=8E/(3L^2),\quad b=cf^2+Ee-12J/L^2.
$$

For increasing downward load the initially raised stable branch has $B'(z)<0$. If $b>0$ its first fold is at $z_*^2=b/(3c)$ with $B_*=I+2bz_*/3$. The taut assumption holds there since $\eta>0$. For $e\ge0$ the unloaded raised solution lies between $f$ and the zero-strain rise, so the path to the fold also stays engaged. The screen concerns downward loading. Suction uses the slack rule in linear statics and has no positive downward fold crossing. With $u=\max(0,B-I)$ the fold gate fails exactly when

$$
b>0,\quad u>0,\quad 27cu^2\ge4b^3.
$$

The sign guards avoid an extraneous root from squaring. There is no positive-rise fold for $b\le0$. At $b=0,z=0$ a horizontal inflection remains. Passing this gate says only that the specified fold was avoided. Python compares cubes. C compares $(b/u)^2$ and $9/(4z_*^2)$ with zero sentinels for inactive terms.

This is a one-coordinate energy calculation. The trial shape leaves incremental end moments unconstrained pointwise. At $e=0$ the small-load ratio $H/B$ from this trial is $8Ef/(8Ef^2+18J)$, whereas the linear force method gives $8Ef/(8Ef^2+15J)$. We keep the two tests separate. Higher modes can bifurcate earlier. See [elastic supports and nonlinear arch stability](https://d-scholarship.pitt.edu/concern/etds/d8b98382-351b-429e-81e3-9506d3e6074c) and [limit points and member buckling](https://ocw.mit.edu/courses/2-080j-structural-mechanics-fall-2013/68c42799d8ec61fe7933cc5f7f74f8c1_MIT2_080JF13_Lecture10.pdf).

### 5. Which mechanical quantities survive a change of scale?

For $w>0$ write $r=f/L$, $\rho=\lvert d\rvert/w$, $\lambda=J/(EL^2)$, $m=B/(EL)$ and $\beta=8r^2/3+e-12\lambda$. The bending and fold tests share this dimensionless relation

$$
\alpha=\frac{|A|}{EL}=\frac{15\lambda|m-re|}{8r^2+15\lambda},
\quad \frac{P}{EL}=\frac{(2\alpha+\rho m)^2}{4(\alpha+\rho m)},
\quad (m_*-12\lambda r)^2=\beta^3/18.
$$

Use zero for the removable zero-diagram case, and the larger root only for $\beta>0$. At zero expansion the peak grows linearly with $m$. Substituting $m_*$ into the peak expression and equating it to the normalized bending limit separates snap-first and bending-first loading paths, subject to earlier frame or local limits. The tie enters twice, through $E$ in the stored energy and through $T_e/E$ in the support force split. This is the mechanical stopping point. Force balance fixes the odd diagram, compatibility fixes the even part, and loss of positive second variation fixes the projected fold.

## Exact switches and minimal controls

The [small example](cases/fold.cert) has $L=6$, $f=3/5$, $h=5$ m, $J=180$ kN m², $T_e=6000$ kN, $K=1000$ kN/m, $\ell=3$ m, $e=S=0$. The bending, tie, base and anchor limits are 10 kN m, 100, 50 and 1 kN. These are algebraic controls, with no physical measurements implied. At nonnegative mean $w$ the exact responses are $A=45w/106$, $H=360w/53$, $T=240w/53$ and $R=120w/53$.

| What the shorter check misses | First failure on the stated integer grid |
| --- | --- |
| Uniform-only bending | For nonnegative half loads at fixed mean, $\lvert d\rvert\le w$. The worst half-load peak grows linearly from $107163/12296<10$ at $w=6$ to $250047/24592>10$ at $w=7$. Thus 7 is the first positive integer mean. Reflection sends the peak to $169/232$. |
| Euler-only stability | $I=36$, $b=180$, $c=2000/3$, $z_*=3/10$, $B_*=72$. The uniform fold is exactly $w=16$. The adjacent grid point $1599/100$ passes. Both Euler tests pass at the fold, where both squared witnesses are 25. |
| [Tie](cases/tie.cert) | Set tie limit 60. Then $w\le53/4$ is required. At 14, $3360/53>60$ while the bending, stability and other frame gates pass. |
| [Drift](cases/drift.cert) | Set $w=8$ and base limit 60. Pure translation would permit $\lvert S\rvert=100$. Compatibility requires $\lvert S\rvert\le3380/53$ kN. The first failing integer is 64, with drift $332/33125>1/100$. |

**Snap versus bending.** Follow $q_{l,r}=w(1\pm\rho)$ for $0\le\rho\le1$. At the fold put $a=360/53$, $g=72\rho$. The polynomial $(2a+g)^2-40(a+g)$ has negative constant and positive leading coefficient, hence just one positive root. Exact opposite signs give

$$
246418564148/10^{12}<\rho_*<246418564149/10^{12}.
$$

Below the switch snap governs. Above it bending reaches its ceiling earlier. Equality puts the two limits together, with bending admissible at equality and snap inadmissible. The [lower](cases/skew_low.cert) and [upper](cases/skew_high.cert) load-grid neighbors have $\rho=394/1600,395/1600$. All competing gates clear through $w=16$, even at the maximum reaction $V_a=72$ kN.

**Tie versus drift.** With $h=3$ m, tie limit 60 and $T_e=1000t$ kN for $5\le t\le7$, uniform loading gives $R=360w/(16t+63)$ and $T=tR/3$. The drift ceiling $R\le30$ and tie ceiling $R\le180/t$ exchange places at exactly 6 MN. The allowable means at $t=5,6,7$ are $143/12,53/4,25/2$. The fold stays above these since $B(3/10)=18+6(t+3)\ge66$. Over this range $H\le90$, $P\le(9/2)(53/4)\cdot 15/143<10$ and vertical reactions are at most $159/4$ kN. The [coincident limits](cases/coincident.cert) are admissible.

**Column stiffness on the 24 m bay.** For $K$ in kN/m the span strain is $u/(v+aK)$ with $u=8fB$, $v=8f^2T_e+15J$, $a=96f^2$. Tie demand falls with $K$, while $R=12K\epsilon$ increases. At the prescribed lateral load the foundation has 350 kN left for $R$. The two inequalities give the exact interval

$$
\frac{6890180}{729}\le K\le\frac{2099856250}{95499}.
$$

The allowable strains $2000/T_e$ and $350/(12K)$ coincide at $K=119875/6$ kN/m. The tie limits the softer side and shear the stiffer side. Throughout the interval bending and drift decrease with $K$ and already pass at 9000 kN/m. The horizontal compression used for the member check is bounded by $B/f=2184$ kN, column reactions by $2457/5$ kN and the trial fold exceeds $B$ even at the lower endpoint by evaluating $B(f/2)$. The integer grid gives 10 through 21 MN/m. At fixed $K=20000$ the upper rise roots for tie and shear lie respectively in

$$
(1242948823931,1242948823932)/10^{12},\qquad
(1244269095233,1244269095234)/10^{12}\quad{\rm m}.
$$

The residual $8Bf-\epsilon_{\rm lim}(8Ef^2+15J)$ decreases strictly across each bracket. The grid study checks every centimetre from 1 through 600. Only rises at least 125 cm pass all gates there. Very small rises can lose the positive fold altogether while still failing in bending.

## Record and arithmetic contract

The record is ASCII, at most 8192 bytes, with exactly one LF after every `key=value`, no whitespace, comments, duplicate, reordered or extra fields. After `shell=1`, supply these 15 ordered integer fields. Each output must be a canonical integer or reduced `n/d` with $d>1$, without plus signs, leading zeroes or negative zero. See [one full record](cases/bay.cert) for the fixed order of the 43 recomputed outputs. The [Python](verify.py) and [C](verify.c) checkers require no external data or shared calculation code.

| Fields in order | Input unit | Inclusive integer range |
| --- | --- | --- |
| `span` | m | 1 to 32 |
| `rise`, `height` | cm | 1 to $25L$, 1 to 3000 |
| `rigidity` | kN m² | 1 to 1000000 |
| `tie_ea`, `column_k` | MN, MN/m | 1 to 2000, 1 to 200 |
| `heat` | differential strain in $10^{-4}$ | 0 to 10 |
| `left`, `right` | $1/100$ kN/m | −50000 to 50000 |
| `lateral` | kN | −100000 to 100000 |
| `length` | cm | 1 to 1000 |
| `bend_cap`, `tie_cap`, `base_cap`, `anchor_cap` | kN m, kN, kN, kN | 1 to 1000000 each |

Results use kN and m. Bending, tie, shear, drift and anchor ceilings include equality. Buckling and snap limits exclude equality. The frame screen checks shear and reports footing moments. It has no footing moment capacity gate. `euler_arch` and `euler_column` are rational lower bounds. The decisions against the ideal Euler loads are exact for this domain.

**Why the Euler comparison is decisive.** `pi_squared()` encloses $\pi^2$ between consecutive Farey neighbors

$$
24466227308244882182935/2478947110133859041288,\quad
24634389529516017700457/2495985505436975202129.
$$

It uses $\pi=16\arctan(1/5)-4\arctan(1/239)$ with 40 alternating terms and a one-term remainder bound. The identity follows from the tangent double-angle formula twice and subtraction in the first quadrant. The cross determinant is one. Any rational strictly inside has denominator at least the sum of the denominators, by writing it in this unimodular basis.

For the input grid set $m=E_a/500$, $F=100f$, $n=1600B$, $p=1600D$, $i=10000e$ and $Y=2mF^2+75J\le13387000000$. Then $H=m(Fn+30Ji)/(8Y)$. The denominator of $H\ell^2/J$ is at most $8Y\cdot 10000\cdot 10^6$, and that of $12V/(Kh)$ at most $800\cdot 200000\cdot 3000$. Both are smaller than either endpoint denominator. Neither equality nor an unresolved gap is possible.

**Arithmetic range.** Every C sum and product of signed 128-bit quantities is checked, including digit accumulation, with the most negative integer excluded for safe negation. Reduction and cross-cancellation precede products. Continued fractions avoid comparator overflow. For example $A,D$ have common denominator $Q=1600Y$ and numerators $15J(5n-4mFi),pY$. Their absolute values are bounded by $12680000000000000$ and $1371000000000000000$ respectively. At a vertex $u=A\pm D/2$, $v=A\pm D$, the code forms $u(u/v)$, so even $(2Qu)^2<2\cdot 10^{36}<2^{127}-1$. The ratio $b/(B-I)$ before squaring has integer representation $80(8mF^2+3miL^2-720J)/(3(nL^2-192JF))$ using **taut** $m=E/500$. The components are below $5\cdot 10^{12}$ and $8\cdot 10^{11}$. The direct [arithmetic tests](arithmetic_test.c) also exercise overflows outside the input range.

**Evidence.** [Replay](replay.py) regenerates the records in fresh directories, compares all three isolated Python modes, builds optimized C and a separate address/undefined-behavior sanitizer build, and checks the manifest. [Challenges](challenge.py) cover both validity directions for spelling and omission, boundary cases, reflection, free bodies, exact extrema and deterministic additional probes. The two single-parameter bay sweeps are exhaustive on their grids. The other probes sample the joint domain. [Isolation](isolate.py) deletes each output equality and relaxes it in each direction in temporary code. Each mutant must admit exactly its targeted alterations and reject all unrelated ones. Each language accepts 1111 distinct valid records and rejects 893 corruptions. The 129 source variants per language cover the 43 witness equalities. Parser and arithmetic checks have separate input and unit controls. The source mutation count excludes parsing, range, I/O and arithmetic branches.

## What remains open

The model omits longitudinal shell coupling, local panel wrinkling, asymmetric snap modes, imperfections, coupled large-displacement equilibrium, cracking, creep, actual thermal strains and gradients, prestress history, connection slip, anchorage interaction, ground compliance, overturning capacity, dynamic seismic response and second-order column effects. Force paths and trial thresholds alone cannot qualify a collar, a thermal bridge detail or a shell system. No physical validation or novelty claim is made.
