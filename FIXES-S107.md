# 造物纪 · 山海同盟 S10.7

Ported the gameplay changes from `4bd8e16` onto S10.6 (`22b3ede`) in **`index-s106.html`**. The original `index.html` is untouched. No new storage keys or runtime dependencies. The title, home brand, credits, guide and save screen now say S10.7.

## Integration

- **Building taps** — `hitPlot103` and `tap` use S10.6's `cityLayer` draw order, alpha masks and owner-specific `plotInfo103` cards, including the link to the town overview. A direct resident hit takes precedence, but the larger touch radius no longer intercepts a nearby building. The hall pennant and town label open the overview. Empty near-view ground no longer falls through to the broad town radius. Landmark and distant-view handling remain available.
- **Edicts** — `tally101` credits a completed edict once (8 power outside creation mode). `startYear101` keeps 12 recent unfiled entries and counts older entries as filed without changing the balance. `reward101`, `claimable107` and `decreeBox101` allow filing at cap, partial payment and independent withdrawal of the full remaining balance. Filing a year can pay up to 8 from that balance, never add another reward.
- **Save migration** — `annualValid101` and `migrateLedger103` accept v1 and both v2 layouts. S10.5's `balance` already includes unfiled rewards; S10.6's `carry` does not, so only the latter needs those rewards added. The v3 ledger keeps `balance`, `home` and `filed`. For older saves lacking a filed count, only the minimum provable count is available. New saves require a reader that supports v3.
- **First goal** — `home103`, `firstGoal105`, `grainLesson105`, `visitTown`, `page`, `cradle99State`, `cradle99Page`, `practice101` and `decreeBox101` point to one granary. `drawScene`, `fieldMark103` and `doAction` support locating the marked farm or switching to free observation. `s97CityExecute`, `s97CityDo` and `s97CityPage` show the actual inventory changes. Depositing 12 grain completes the first lesson as well as the first edict.
- **Map** — The 浩瀚群陆 preset describes its 4× area and suggested play. `s105TitlePref`, `s100StarterSelection`, `s98Screen`, `s98Click`, `createWorld` and `chooseGrid` remember validated terrain, size and rules, not the seed. The existing S10.6 preference takes precedence over S10.5's `genesis.prefs.lastMap105` fallback.
- **Eras** — `hud` and `timePage` use the surviving-era calculation shared with `epoch102`, `startLeap` and `reachedLeap`. `topTech` and `annualMetric101` use surviving research. `histEra103` and `peakTech105` retain historical progress for the chronicle, achievements and unlocks.
- **Fast-forward** — `leapMark103`, `learn`, `endMark103`, `recapBox103` and `validRecap103` preserve S10.6's saved recap and add individual breakthroughs alongside total technology growth (which can include inherited knowledge). The recap reports towns, wars, edicts and the outstanding balance, with links to claim rewards, read history or resume observation. Older recaps without a breakthrough count remain valid.

## Verification

- Extracted the inline script and ran `node --check` (Node 24). `git diff --check` passed. Compared the audio section from the audio graph comment through the end of the file byte-for-byte with `22b3ede`: unchanged.
- Headless Chromium 156, Playwright, 390 × 844 touch viewport: loaded the local file, restored a previous map choice, persisted preset and custom selections through reload, and started classic seed 12345. Followed 新手实战 to the marked 赤月 farm; one tap dispatched one farm sound and opened its plot. Built the granary and deposited 12 grain (wood 16 → 8 → 7). Checked a single reward, flag overview, drag and pinch.
- Confirmed fresh/default-on music, v1 default-off migration, v2 explicit off, and adaptive score selection for day, night, war, disaster and victory (IDs 0, 12, 23, 24, 25). This checks routing, not subjective listening quality.
- Imported partial-claim saves produced by both original builds. Each retained exactly 5 unpaid power after conversion, manual save and reload; a second withdrawal paid nothing. Removed the sole 古典 civilization's residents and advanced one year: current era/music 石器, next target 青铜, historical peak 古典.

### 100-year regression

Standard rules, seven civilizations, `startLeap(100)`, 4,000 `tick()` calls, `reachedLeap()` then `stopLeap(true)`. Each run checked the saved recap, 15 central/peripheral building examples (all eight types, seven outside all 4.4-tile radii), matching sound and owner, filing at 150, partial payment at 147, repeated clicks, manual reload and withdrawal to zero.

| Map / seed | Population | Buildings | New towns | Wars | Breakthroughs | Edicts | Power earned / paid |
|---|---:|---:|---:|---:|---:|---:|---:|
| 经典 12345 | 675 | 409 | 15 | 25 | 261 | 18 | 144 / 144 |
| 浩瀚 12345 | 1,161 | 658 | 31 | 29 | 297 | 23 | 184 / 184 |
| 浩瀚 14322 | 1,162 | 602 | 24 | 14 | 281 | 23 | 184 / 184 |

The 浩瀚 12345 baseline on unmodified S10.6 also had 1,161 residents, 658 buildings, 31 new towns, 29 wars, 332 total technology additions and 23 completed edicts. S10.7 matched those figures. No browser page errors or in-game diagnostics were recorded. No Android hardware tests were performed.
