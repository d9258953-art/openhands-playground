# 造物纪 · S10.5

All gameplay changes are in `index.html`. No storage keys, external assets or runtime dependencies were added.

## Fixes

- **Building taps** — `cityLayer` retains the main terrain layer's sorted sprites and their owning buildings and towns. `buildingHit105` walks them front to back using the sprite bounds and cached alpha masks. `tap` no longer gates near-view building selection on distance to a town. It dispatches one sound via `buildingFX102` and one town route with the building kind. Flags still open the overview; direct resident hits retain priority. `page` and `buildingCard105` show the name, farm stores and granary link, school research, or clinic patient count.
- **Music migration** — The `mix101` initializer reads `genesis.mix.v2` first. Only when migrating v1 does it treat an unmuted, nonzero-volume `remember:false` as the old default. V1 cannot distinguish that default from an intentional music-only switch-off. `s98Screen` and `s98Click` offer a one-time home opt-out. The result is stored in v2, which the existing `settings101` and `apply101` controls continue to use. Master mute, zero levels, effects preferences and subsequent music choices are retained.
- **Edict rewards** — `annualValid101`, `startYear101`, `tally101`, `reward101` and `decreeBox101` separate the 12 recent unfiled records from the saved `annual101.balance`. Completion credits 8 once (zero in creation mode). Filing at cap leaves the balance intact. Claims transfer only whole points that fit; the balance can also be claimed independently. V1 migration counts surviving unclaimed entries and an unfiled completed current year once. Records already discarded by older versions cannot be reconstructed. `startLeap`, `learn`, `tally101`, `stopLeap` and `page` report new towns, wars, discoveries, completed edicts and remaining power after timed or era leaps.

## Review improvements

- **First goal** — `firstTown105`, `firstGoal105`, `grainLesson105`, `visitTown`, `drawScene`, `restore`, `page` and `doAction` align the opening camera, optional farm marker and free observation. `startYear101`, `decreeBox101`, `practice101`, `cradle99State`, `cradle99Town` and `cradle99Page` guide players to the same granary. `s97CityExecute`, `s97CityDo` and `s97CityPage` show actual wood and grain changes using the existing orders and costs.
- **Map choice** — `s100StarterPresets`, `s100StarterSelection`, `s98Screen`, `s98Click`, `createWorld`, `chooseGrid`, `validMap105`, `rememberMap105`, `prefsWrite` and the preferences reader add 浩瀚群陆 (4× area) and remember validated shape, size and rules in `genesis.prefs`, not the seed.
- **Eras** — `topAgeNow`, `topTech`, `epoch102`, `hud`, `annualMetric101` and `timePage` use surviving civilizations, preserving the space-only music fallback. `startLeap` and the existing `reachedLeap` use the same current-era helper. `peakEra105` and `page` show 历史最高时代 in 史书 from retained civilization records, including extinct ones. `peakTech105`, `goalDefs`, `badges` and `progression` keep historical milestones separate from current research.
- **Version** — Updated the title, home brand, credits (`page`), guide (`endPages`) and save menu (`saveExtra`) to S10.5.

## Verification

Syntax and whitespace checks passed:

```sh
python -c "print(open('index.html').read().split('<script>')[1].split('</script>')[0])" | node --check
git diff --check
```

Ran Playwright against local `index.html` in headless Chromium 156, 390 × 844 with touch. No page errors or in-game diagnostics. Before the fix, 浩瀚 12345 reproduced a grass-only peripheral farm tap, 22 completions but only 12 records and a rejected capped claim; a quality-only v1 setting left music off.

After the fix, started standard seven-civilization worlds, called `startLeap(100)`, advanced 4,000 `tick()` calls, checked `reachedLeap()` and finished with `stopLeap(true)`:

| Map / seed | Buildings at 20 / 60 / 100 years | Edicts | Power retained |
|---|---:|---:|---:|
| 经典 12345 | 171 / 292 / 400 | 17 | 136 |
| 浩瀚 12345 | 170 / 372 / 622 | 22 | 176 |
| 浩瀚 14322 | 180 / 412 / 665 | 24 | 192 |

- For each run, centered and tapped visible examples of all eight building kinds and the seven kinds present outside all 4.4-tile radii. Checked sound dispatch, owner and title. Where a trade unit or another building covered a target, checked single dispatch and selected another example. Also tested flag, foreground resident, tree, grass, drag and pinch.
- Checked leap-slot balances, filing at 150, partial payment at 147, duplicate clicks, manual save/reload, withdrawal to zero, v1 migration and creation mode. Total paid equaled total earned in every run.
- Checked fresh music, legacy off/on, mute, zero master/music volume, effects off, opt-out and restart. Verified preset and custom selection after reload. Created classic 12345 via home, touched the marked 赤月 farm, built the granary and deposited 12 grain (wood 16 → 8 → 7). Verified lesson, edict and single reward.
- Advanced one civilization to 古典, removed its residents, recounted and advanced one year. Current era and music returned to 石器, the next target was 青铜, and 史书 retained 古典 through save/reload.

These are browser checks of game state, interactions and audio dispatch, not Android device or listening tests.
