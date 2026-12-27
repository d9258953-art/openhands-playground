# Task: Fix three S10.2 issues in index.html

index.html is a single-file offline HTML5 civilization simulation game (《造物纪》 S10.2).
REVIEW.md (Chinese) documents three verified issues. Fix all three with minimal, targeted patches. Do not rewrite the game, do not change save keys, do not remove features.

## Issue 1: Buildings outside town tap radius cannot be tapped
Near-view tap first selects a town by center radius 4.4 tiles; buildings built farther out (~50% after 100 years) only trigger grass sound and never open the town panel. Relevant code: `tap`, `cityLayer`, `buildingFX102`.
Fix: record drawn building positions with their owning town; near-view tap should hit-test actual drawn buildings (front-to-back order), play the matching building sound once, and show building name / open the owning town panel. Tapping the city flag still opens town overview. Avoid mis-selecting nearby trees/empty ground; dragging/zooming must not trigger double sounds.

## Issue 2: Music stays off after upgrading from S10.1
Old version persisted music-off default when saving quality settings, so upgraded users get no music. Relevant code: `settings101`, `apply101`, `genesis.mix.v1`.
Fix: on migration, if music was never explicitly enabled, default era music ON once; preserve explicit mute / zero volume choices. Fresh install already defaults music on.

## Issue 3: Fast-forward edict rewards are lost
Fast-forward 100 years completes 22 edicts but pending list keeps only latest 12; earlier rewards vanish, and claiming fails when god power is capped.
Fix: separate completion records from claimable god power; overflow merges into a pending balance; claiming at cap must not lose rewards; no loss or double-claim across save/load or repeated clicks.

## Verification
- JS syntax check on extracted script.
- Headless smoke: page loads, new world starts, tap handler runs without errors.
- Write FIXES.md describing each change, exact functions touched, and how you verified.
- Commit all changes to this repository.
