# Funding

The plan is to build all ten projects with money from grants, scholarships, sponsorships and prizes, not out of pocket. This file lists the sources that fit, checked on their official sites on **2026-11-26**. Deadlines change: check the official page again before applying.

## What we ask for

- **The pitch**: an open-source, AI-ready electronics lab starter pack for universities, high schools and hobbyists. Ten instruments and tools for about €4,500 in parts, a fraction of the price of comparable commercial equipment.
- **What makes it different** (planned for every project):
  1. **Wireless link**: an ESP32 Wi-Fi module, so a PC reads and controls each instrument without a cable, next to the isolated USB-C link.
  2. **Lab hub**: one box that connects all ten tools and exposes them to the network.
  3. **AI integration**: an AI assistant that reads and drives the instruments, through the hub or the PC (open control protocol: SCPI over USB / Wi-Fi).
  4. **Two tiers**: the buildable v1 documented here, plus an "overkill" variant per project for builders with a bigger budget.
- **Two pitches from the same repository**: the *education starter pack* (foundations, schools, university funds) and the *pro / overkill lab* (semiconductor companies, manufacturer sponsorships).

## Budget

Full landed prototype costs in Romania (BNR `1 USD = 4.88 RON`, `1 EUR = 5.34 RON`, `21%` VAT, EU Nov 2026 import fees: `€3` duty + `€2` EU1 for IOSS ≤ €150, or `~2.5%` TARIC + `~140 RON` DHL/FedEx brokerage for > €150, 3D-printed shared enclosure + FR4 panels, wiring/consumables). Full per-project breakdowns are in each `<project>/<project>.md`.

| Group / Project | JLC+LCSC landed ($) | Ext+Enc+Wire landed ($) | Scenario A — v1 landed ($ / € / RON) | Scenario B — Worst-case / Re-spin (+25%) ($ / € / RON) |
|---|---:|---:|---:|---:|
| **`bench_psu`** | 454 | 201 | **$655** / €599 / 3,196 RON | **$819** / €748 / 3,997 RON |
| **`oscilloscope`** | 681 | 114 | **$795** / €727 / 3,880 RON | **$994** / €908 / 4,851 RON |
| **`electronic_load`** | 322 | 116 | **$438** / €400 / 2,137 RON | **$548** / €501 / 2,674 RON |
| **`battery_tester`** | 319 | 119 | **$438** / €400 / 2,137 RON | **$548** / €501 / 2,674 RON |
| **`component_tester`** | 356 | 110 | **$466** / €426 / 2,274 RON | **$582** / €532 / 2,840 RON |
| **`signal_generator`** | 574 | 111 | **$685** / €626 / 3,343 RON | **$856** / €782 / 4,177 RON |
| **`multimeter`** | 419 | 119 | **$538** / €492 / 2,625 RON | **$672** / €614 / 3,279 RON |
| **Subtotal — Bench Instruments (7)** | **3,125** | **890** | **$4,015** / **€3,669** / **19,593 RON** | **$5,019** / **€4,587** / **24,493 RON** |
| **`hot_plate`** | 150 | 133 | **$283** / €259 / 1,381 RON | **$354** / €324 / 1,728 RON |
| **`hot_air_gun`** | 163 | 103 | **$266** / €243 / 1,298 RON | **$332** / €303 / 1,620 RON |
| **`soldering_iron`** | 190 | 136 | **$326** / €298 / 1,591 RON | **$408** / €373 / 1,991 RON |
| **Subtotal — Soldering & Rework (3)** | **503** | **372** | **$875** / **€800** / **4,270 RON** | **$1,094** / **€1,000** / **5,339 RON** |
| **ALL 10 PROJECTS (ordered individually)** | **3,628** | **1,262** | **$4,890** / **€4,469** / **23,863 RON** | **$6,113** / **€5,586** / **29,831 RON** |
| **ALL 10 PROJECTS (batched orders, ~15% off)** | — | — | **~$4,156** / **~€3,798** / **~20,284 RON** | **~$5,196** / **~€4,748** / **~25,357 RON** |

- **Optional sheet-metal aluminum enclosure upgrade (JLCCNC, 10-unit shared family batch, incl. 6% Al TARIC duty + 21% VAT):** `+$655` (`~€599` / `~3,197 RON`) across all 10 units.
- **Note on spare boards:** Each prototype batch produces 5 bare PCBs and 2 assembled Mainboards (1 working unit + 1 spare board for testing/backup).

The lab hub and the Wi-Fi modules are not in this table yet.

## Sources

Status: **open** = accepting applications now, **next** = has a known next round, **in kind** = boards, parts or equipment instead of money, **check** = could not be confirmed online, confirm by email or in a browser.

### Grants and scholarships (money)

| Source | What it gives | Eligibility | Next deadline | Status | Link |
|---|---|---|---|---|---|
| Fondul de Burse pentru Robotică și Programare (Fundația Comunitară București, ING) | 5,000–10,000 RON individual; 10,000–25,000 RON for a team of 2–10 students | Students at a Romanian public university; no NGO needed | Round I Apr–Jun 2027 (Round II was 7 Sep – 5 Oct 2026) | next | https://fundatiacomunitarabucuresti.ro |
| NLnet open call (Open Internet Stack) | €5,000–50,000 per project | Individuals can apply; open-source license required | 3 Jan 2027, then the 3rd of every odd month | open | https://nlnet.nl/funding.html |
| Fondul Științescu (local community foundations) | typically 15,000–20,000 RON | Initiative groups of 3+ students allowed; beneficiaries must be pupils aged 6–19 (needs a partner high school) | per local foundation | check | https://stiintescu.ro |
| SAS (student entrepreneurial society) at the university, funded by FDI Domain 4 (CNFIS) | a few thousand RON for student prototypes / MVPs | Students of that university | internal calls, autumn and spring | check | ask the university SAS |
| Emergent Ventures (Mercatus Center) | flexible, from hundreds to tens of thousands of USD | Global, individuals; the application must be written by the applicant without AI | rolling | open | https://www.mercatus.org/emergent-ventures |
| IEEE student branch / SAC programmes | small grants for branch activities | IEEE student members, through the faculty branch | per programme | check | https://students.ieee.org/student-opportunities/sac-awards-programs/ |

NLnet funds open internet technology, so the application has to be about the open network control protocol and the hub, not about the instruments themselves. Treat it as a long shot.

### In-kind sponsorship (boards, parts, equipment)

| Source | What it gives | Eligibility | How | Status | Link |
|---|---|---|---|---|---|
| PCBWay Sponsorship ("Cool Projects") | free or discounted PCBs / PCBA | students and hobbyists with open projects | email sponsor@pcbway.com, one project at a time | open | https://www.pcbway.com/project/sponsor/sponsor.aspx |
| Eurocircuits Students & Teachers | PCBs for thesis and school projects | students; "Student team EU" needs a VAT number | application on the page | check | https://www.eurocircuits.com/for-students-teachers/ |
| element14 RoadTest | free products or eval boards in exchange for a review | community members | apply per RoadTest | check | https://community.element14.com/products/roadtest/ |
| NextPCB Creator Fund / Accelerator | not published | not published | contact through the site | check | https://www.nextpcb.com/ |
| TI, ST, ADI, Microchip university programmes | usually free samples and dev boards, not money | students through a professor | apply through the faculty | check | vendor sites |
| Würth Elektronik partner programme | sponsors student teams, details not published | student teams | contact | check | https://www.we-online.com |

### Companies and corporate foundations in Romania

These usually fund an NGO, a student association or a faculty, not a private person. Go through the company's university relations / campus manager together with a professor or the student association, with a one-page pitch and the sponsor's logo on the enclosure, the repository and the lab.

| Company / foundation | Fit |
|---|---|
| Infineon Romania (Bucharest, Iași, Brașov, Cluj) | power electronics: `bench_psu`, `electronic_load`, `hot_plate` |
| NXP Semiconductors Romania (Bucharest, Sibiu, Iași, Timișoara) | sponsors university labs |
| Bosch Romania (Cluj, Blaj) and Fundația Bosch | technical education |
| Continental Automotive (Timișoara, Iași, Sibiu, Brașov) | scholarships, lab equipment |
| Microchip, Emerson (Cluj) | parts, boards, instrumentation |
| Fundația Orange, Fundația Vodafone | digital labs, education kits |
| Raiffeisen Comunități, Start ONG (Kaufland) | community and education grants, through an NGO |
| BRD (BRD Hubs, Mindcraft) | university STEAM ecosystem |

### Competitions and prizes

| Competition | Fit | Deadline | Link |
|---|---|---|---|
| Hackster.io: Infineon contest | `bench_psu`, `electronic_load`, `hot_plate` | 4 Jan 2027 | https://www.hackster.io/contests |
| Hackster.io: Nordic "Sustain the System" | Wi-Fi / wireless angle | 26 Apr 2027 | https://www.hackster.io/contests |
| Hackster.io: Arduino / Renesas "Emotion in Motion" | — | 28 Jun 2027 | https://www.hackster.io/contests |
| Innovation Labs (Romania) | the hub + Wi-Fi + AI angle | check | https://www.innovationlabs.ro |
| TIE (PCB design), Hard & Soft Suceava, Digilent Design Contest | prizes and contact with industry sponsors | check | — |

## Checked and ruled out (2026-11-26)

| Source | Why not |
|---|---|
| Prototype Fund (DE) | German residents only, software only |
| Sovereign Tech Fund | organisations only, software infrastructure |
| Mozilla MOSS | on indefinite hiatus |
| Hackaday Prize | no edition since 2023 |
| GitHub Accelerator | no 2026 cohort announced |
| NGI Zero Commons Fund | final call closed 1 Jun 2026 (NLnet's general open call replaces it, see above) |
| Fundația eMAG "Nouă ne pasă" | grant programme closed in Nov 2025 |
| MOL "Pentru Comunitate" talent programme | sport and arts only, ages 8–18 |
| 1517 Fund Medici Project | US and Canada only |

## Timeline

| When | What |
|---|---|
| Dec 2026 | PCBWay and Eurocircuits requests; ask the university SAS and the IEEE branch about spring calls; find a professor / student association as partner |
| by 3 Jan 2027 | NLnet application (protocol + hub) |
| by 4 Jan 2027 | Hackster.io Infineon entry with `bench_psu` or `electronic_load` |
| Apr–Jun 2027 | Fondul de Burse pentru Robotică și Programare, ideally as a team for the 25,000 RON tier |
| any time | Emergent Ventures; corporate sponsors through the faculty |
