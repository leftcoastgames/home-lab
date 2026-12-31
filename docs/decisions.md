# decisions.md — home-lab

Rulings with dates and the why. Append-only; supersessions noted inline.

| Date | Decision | Why |
|:---|:---|:---|
| 2026-12-15 | Adopt the shared LCG standards | one law across every repo; the portfolio goes public |
| 2026-12-30 | RuntimeWatchdogSec=30 on the lab | a kernel hang self-reboots into the unlock prompt instead of sitting dark for days; recovery needs only the unlock, not hands |
| 2026-12-30 | Blacklist nouveau on the lab | headless GT 710; the prime suspect for the 2026-12-26 zero-warning freeze; the console rides simpledrm |
| 2026-12-30 | Away-resilience is the cloud failover wave | the workstation is always off when away, so Job 3 covers at-home recovery only; public traffic shifts to a cloud mirror during lab death while the lab stays authoritative and private services ride tailscale |
