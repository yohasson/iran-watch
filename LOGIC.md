# Iran Strike-Risk Watch – Prediction Logic (complete reference)

Saved 1 Jan 2027 for Yossi Hasson. This is every rule the watch used to produce its numbers between 20 Nov 2026 and 1 Jan 2027, in one place, so the model can be rebuilt or run by hand without any automation. Nothing private (flight details, secrets) is included.

---

## 1. What is being predicted

| Symbol | Question | Alert line |
|---|---|---|
| **F** | Chance that a **major** US and/or Israeli strike campaign on Iran begins in the **next 24 hours** (headline number) | **7%** |
| **E** | Evidence (news-based) part of F | – |
| **M** | Market (betting-price) part of F, as a 24-hour hazard | – |
| **L** | Chance of **any** US/Israeli strike on Iranian soil in the next 24 h, including limited "defensive" single-site strikes | – |
| **F7** | Rough chance of a major campaign within **7 days** | – |

**"Major campaign"** = a sustained, multi-target US and/or Israeli air/missile campaign against Iranian territory, like 13 Jun 2025 ("Rising Lion") or 28 Feb 2026. It does **not** include limited single-site retaliatory strikes (e.g. the Nov 2026 strikes on Qeshm/Sirik).

**Why 7%:** it is the lower of the estimates this method produced on the eves of the last two real attacks (12 Jun 2025 → 14%; 27 Feb 2026 → 7%).

---

## 2. Where the starting point came from (20 Nov 2026 multi-model baseline)

The watch started from a one-off deep assessment (20 Nov 2026, 19:50 Israel time) that combined independent model "clusters", stress-tested each, and merged them with a weighted geometric mean and 30,000 Monte-Carlo runs.

| Model | Major campaign (24 h) | Any strike (24 h) | Verdict after stress test |
|---|---|---|---|
| Base rate / survival (hazard after "being considered" leaks: 2–4%/day; 0 of 6 leak episodes led to a strike within 24 h) | 2.5% | ~21% (merged with escalation model) | Stands for major; any-strike slightly high |
| Prediction markets (Iran & Israel airspace closure, 14-day pause contract) | 1.6–1.8% | 7.6–8.7% | Stands; was under-weighted for "any strike" |
| Metaculus crowd ("return to war before December") | 3.1% | – | Low weight (wording not exact) |
| Bayesian update (likelihood ratios, section 4) | 1.6% | ~17% | Stands, 8 ratios corrected, 3 added |
| Mutual escalation (Hawkes process) | 3% | 26% | Merged into base rate (same data – double counting) |
| Game theory / closing window | 3% | – | Used for timing only (fed in as LR 0.6) |
| Analysis of competing hypotheses (ACH) | 2% | 20% | Stands |
| Red team "too low" / "too high" | 5% / 1.5% | 23% / 12% | Partly; folded into the evidence cluster |
| Early-warning checklist | input only | – | Too arbitrary as a stand-alone model |

**Merged result:** major campaign **2.2%** (80% range 1.4–3.4%); any strike **13.6%** (80% range 8.5–21.2%). These are the starting values of E/F and L.

Lesson kept from that work: *the answer is most sensitive to the starting point, not to individual signals.* Historically, surprise attacks looked normal until the last hours; "being considered" leaks appeared before 7 of 9 strikes **and** before 3 of 3 near-misses, so they barely discriminate.

---

## 3. The hourly cycle

1. Read the saved state (last E, L, market prices, signals already counted).
2. Check sources **only for items newer than the last check** (max 24 h look-back).
3. For every **new** signal, multiply E's odds (and L's, by judgment) by its likelihood ratio.
4. Read the market price and compute M.
5. Combine: F = log-odds average of E and M. Compute F7.
6. Decide on alerts (section 8). Publish. Save state.

Every number is computed in code, never mentally.

---

## 4. Evidence part E – Bayesian update with likelihood ratios

Start from the previous E. Convert to odds, multiply by the ratio of each **new** signal, convert back:

```
odds = E/(100−E);  odds ×= LR1 × LR2 × …;  E = 100·odds/(1+odds)
```

| Signal | Likelihood ratio (×odds) | Checklist sign |
|---|---|---|
| Credible report of a strike go-order, Situation Room convened on Iran, or tankers/AWACS massing over Iraq–Jordan–Gulf | **×8 – 15** | order / tankers |
| US embassy ordered/authorized departure, or a "leave today" message | **×4 – 6** | embassy |
| Home Front Command guideline change; Ben Gurion closure or mass foreign-airline cancellations; airspace closure/NOTAM closing Iran, Iraq, Israel or Jordan | **×6 – 10** | homefront / airlines / airspace |
| US casualties or a downed US aircraft | **×3 – 5** | casualties |
| Iranian attack on US bases or ships (confirmed) | **×1.5 – 2** | iranfire |
| Confirmed US/Israeli strike on Iran – large-scale | **set F to at least 25%** | – |
| Confirmed US/Israeli strike on Iran – limited | **×1.5** | – |
| Leaks that strikes are merely "being considered" | **×1.05** | call / order |
| Official calming statement or newly announced talks | **×0.7 – 0.9** each | null |
| Quiet period: no Iranian fire and no new escalation in the past 24 h | **×0.7 – 0.9**, at most once per Israel calendar day | null |
| Small items in practice (single-outlet reports, Iranian claims, minor incidents at sea) | ×0.98 – 1.03 | by topic |

**Guard rails**
- Within one check, E may rise by at most **×20** in odds unless a strike has actually begun.
- Iranian state media (Tasnim, IRNA, Fars, Press TV), OSINT and social posts are **claims** until a second independent source confirms them: they move E only slightly (×0.99–1.03) and can never fire a hard trigger.
- **Count each signal once.** Every applied signal is logged with time, source, summary, factor and sign; re-reports, rewrites and later analyses of the same event are logged ×1.0.
- CENTCOM denials of Iranian claims = no change (not calming).
- Never count AI-written summaries (Polymarket "market context", conflict-tracker digests) – leads only, verify first.

**Sign tags (which warning-sign row a signal belongs to)**
order = go-order / Situation Room / CENTCOM readiness / strike-option reports · embassy = US embassy/State Dept security alerts · homefront · airspace · tankers · airlines · deadline = US timing and delay signals (new-year deadline, options lists) · call = Israeli leaders pressing for or preparing a strike · casualties = US casualties, drone/aircraft shoot-downs · iranfire = Iranian fire on ships or US bases (mines, UKMTO, Hormuz, Bahrain, Kuwait) · null = quiet days and talks.

**Weight of a sign (weight_pts)** = E minus what E would be without that sign's signals:
`sign_logsum[s] = Σ ln(LR_E)` over all signals with sign s; `weight_pts[s] = E − inv(logit(E) − sign_logsum[s])`.

Latest sign log-sums (1 Jan 2027): order +2.38, iranfire +2.49, casualties +0.49, embassy +0.26, tankers +0.19, call +0.12, airspace +0.04, homefront 0, airlines 0, deadline −1.51.

---

## 5. Market part M – betting-price hazard

Primary market: **Polymarket "Iran full airspace closure by …?"** (a full Iranian airspace closure is the most reliable observable sign that a major campaign is under way).

```
P = Yes price of the nearest-dated outcome that has not expired (mid of Yes and 1 − No)
d = days until that outcome's deadline (minimum 1)
M = 1 − (1 − P)^(1/d)
```

- When an outcome expires or resolves, roll to the next later outcome of the same market, or to the follow-on event (e.g. `iran-full-airspace-closure-byptptpt-20261127`, outcomes 15 Jan and 31 Jan 2027).
- **Market switch rule:** if the price is clearly driven by something other than strike risk (e.g. a scheduled Tehran-FIR maintenance closure priced in on 11–14 Dec 2026), switch M **off** and set F = E until the price falls back below about 10%; record the switch.
- If no usable price exists, F = E.
- Thin markets (under ~$50k volume) are cross-checked against the next outcome.

Context only (not in the formula): Israeli airspace closure, Israel–Iran ceasefire, US–Iran two-week pause, US–Iran effective ceasefire, Brent crude.

---

## 6. Combining: F, L and F7

```
logit(p) = ln(p/(1−p));  inv(x) = 1/(1+e^(−x))
F  = inv( (logit(E) + logit(M)) / 2 )                          (50/50 log-odds average)
E7 = 1 − (1 − E)^7;  M7 = 1 − (1 − M)^7
F7 = inv( (logit(E7) + logit(M7)) / 2 )
```

- If a large-scale strike is confirmed, F ≥ 25%.
- **L** (any strike) is updated from its previous value with the same evidence, by judgment, and always stays well above F. Starting value 13.6%; it rose to ~81% by 1 Jan 2027 because limited US strikes near Hormuz had become almost daily.

---

## 7. Warning-sign checklist (ten rows, green / amber / red)

| Key | Label | Red when… |
|---|---|---|
| order | Strike go-order / Situation Room on Iran | credible go-order or Situation Room on Iran |
| embassy | US embassy departure order | ordered/authorized departure |
| homefront | Home Front Command guideline change | any restrictive change |
| airspace | Airspace closure (Israel / Iran / Jordan / Iraq) | a closure / NOTAM |
| tankers | Tankers / AWACS massing over the region | massing over Iraq–Jordan–Gulf |
| airlines | Foreign airlines suspending Israel flights | 2+ major airlines suspend |
| deadline | Fixed diplomatic deadline (IAEA vote, ultimatum) | a deadline expires |
| call | Direct Trump–Netanyahu call on Iran | call + strike preparation reports |
| casualties | US casualties or downed US aircraft | casualties or confirmed shoot-down |
| iranfire | Iranian attacks on US bases or ships | confirmed attacks |

Each row shows its latest source, time, and weight_pts (section 4).

---

## 8. Alert rules

**Hard triggers** (need an official source or two independent credible outlets): a go-order report; an embassy departure order; a Home Front Command guideline change; an airspace closure; US casualties; a confirmed large-scale strike. A downed US aircraft with no casualties is a strong signal (×3) but **not** a hard trigger.

- No alert active → send ALERT if **F ≥ 7%**, or a new hard trigger occurs.
- Alert active → send again only if F rises **≥ 3 points** above the last alerted value, or a new hard trigger appears.
- Alert active and **F < 5%** → send one ALL CLEAR, reset.
- Otherwise send nothing.

---

## 9. Sources checked (priority order)

Official: Home Front Command (oref.org.il), IDF Spokesperson, US Embassy Jerusalem alerts, travel.state.gov, CENTCOM, White House.
News: Times of Israel day liveblog (`liveblog-<month>-<DD>-<year>`, zero-padded day; fallback /live/), ynet 3082 (read the top story too), Iran International (iranintl.com – beware look-alike lranintl.com), Al Jazeera live (English and Arabic – the Arabic day blog starts 21:00 UTC), Reuters, AP, CBS, Axios, WSJ, NYT, Walla military desk (one Hebrew IDF-readiness search per day), UKMTO advisories (count only once Iranian involvement is shown).
Markets: Polymarket pages/API for the markets in section 5; Brent.
Once every few checks: one search on tanker/AWACS movements.

**Known traps:** Roya News writes dates day/month; Polymarket AI "context" text can describe old events as current; conflict-tracker digests mix old items; Times Now header bullets are undated; the same event rewritten the next day is not new.

---

## 10. Betting-market predictions (predict.py)

For each tracked Polymarket outcome the watch kept its own probability, a paper $100 ticket per day on the favoured side, and a track record.

- **Event markets** (airspace closures, airline suspensions, ceasefires):
  `x = logit(base) + 0.6·[logit(k·f7eff(F7,D)) − logit(k·f7eff(F7₀,D₀))] + 0.3·[logit(market) − logit(market₀)]`
  with `f7eff(F7,D) = 1 − (1 − F7)^(min(D,7)/7 + 0.85·max(D−7,0)/7)` and k per kind: Iran airspace 0.40, Israel airspace 0.42, ceasefire 0.8 (inverse), airlines 0.6, Saudi 0.12, invasion 0.2, major 1.0, other 0.3.
- **New markets** start at the log-odds average of a default formula and the market price. Default formulas (P_major = f7eff): major P; Iran airspace 0.40P; Israel airspace 0.55P+0.02; airlines 0.6P+0.03; Gulf/Saudi airspace 0.12P+0.01; any strike 1−(1−L)^D; Iran strikes a Gulf state 1−(1−0.5L)^D; Hormuz closure 0.25P; invasion 0.2P+0.005.
- If F ≥ 25%: Iran airspace ≥ 85%, Israel airspace/airlines ≥ 60%, ceasefire ≤ 40%, pause ≤ 20%.
- **Trade call:** EV per $1 including a ~1-point spread; "Buy" if EV ≥ 3%, gap ≥ 2 points and the market is outside our range; "Lean" if EV > 0 and gap ≥ 1; else "Stay out".
- Discovery: add a market only if it concerns strikes/airspace/airlines/Gulf/Hormuz, volume ≥ $50k, resolves by 31 Mar 2027.

Full code: `predict.py` in the private repository yohasson/iran-watch-state.

---

## 11. Track record (forecast review, 1 Dec 2026)

| Forecast | Brier (lower is better) | vs flat 2.2% |
|---|---|---|
| F (published) | 0.000295 | +39% better |
| E alone | 0.001486 | 207% worse |
| M alone | 0.000061 | 87% better |

- No major campaign began 21–30 Nov; the daily forecasts implied an 86% chance of none, so the result was consistent.
- Paper bets settled by 30 Nov: 21 tickets, 21 won, +$117 on $2,100 (+5.6%). The watch beat the market's Brier score on all four settled markets.
- Weak spots: the two-week-pause bets (watch 8–26 points below the market); and **Iranian fire** signals ratcheting E upward (E ran 4–13× above M).

**Proposed, never applied (decide before reusing the model):**
1. Let Iranian-fire factors fade (3–4 day half-life) or cap their combined effect at ×1.5 on E's odds.
2. Let "being considered" leaks expire after ~72 h without a go-order, Situation Room meeting or tanker build-up.
3. Keep the 50/50 E/M blend; re-test after 30 days or after the next real escalation.
4. Review the pause formula before new pause bets.

---

## 12. Last values (1 Jan 2027, 11:39 Israel time)

F 5.49% (below the 7% line, no alert) · E 18.64% · M 1.45% (Iran airspace closure by 15 Jan at 19.5%, 14.8 days) · L 81.0% · F7 37.15%. An all-clear was sent at 04:37 Israel time on 1 Jan.

---

## 13. Worked example (reproduces the last check)

```
E = 18.64%  → logit = −1.4738
M = 1 − (1 − 0.195)^(1/14.805) = 1.454%  → logit = −4.2159
F = inv((−1.4738 − 4.2159)/2) = inv(−2.8448) = 5.49%
E7 = 1 − 0.8136^7 = 76.4%;  M7 = 1 − 0.98545^7 = 9.75%
F7 = inv((1.174 − 2.226)/2) = 37.15%
```
