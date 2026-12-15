# 600 Offline Inspection Implementation Plan

> **For agentic workers:** Use the executing-plans skill to implement and verify the checks below; the root is the independent reviewer. No Git writes.

**Goal:** Build a standalone Chinese offline HTML for sample-by-sample inspection of the two verified 600 logs, without asserting real mechanical movement or hold.

**Architecture:** Read verified .trace.json.gz by fixed digest and embed the gzip bytes unmodified in a single HTML. The browser opens one sample at a time, checks its SHA, and creates only two things from the actual values: a six-face mathematical preview and selected-axis sampled curves. The display uses stored integer/float data and one explicit predicted turn endpoint; no native model interpolation, network, or hardware API.

**Tech Stack:** Python 3 standard library packer, vanilla HTML/CSS/JS, browser DecompressionStream/Web Crypto, Python Playwright system Chromium.

**Spec:** parent approved input A/B; segment and exact sample scrub incl first/last/step; chart drag; mathematical faces and actual recorded whole orientation distinguished; sticky HOLD/stickers 0 and reason, no deployed site/source repo change.

- [ ] Verify the packed bytes match both original Git-published gzip files; reject altered/missing data.
- [ ] In file:// open one lazy case; show stage index, exact phase geometry and model coordinates, safe/unknown text kept separate from color prediction.
- [ ] In desktop and mobile Chromium with network disabled, check original A, actual D start/end, sample/scene drag, B with expected math, and top HOLD.
- [ ] Record checksums, timings, exact zero external requests and limitations; no Git commit here.
