# Funding

The plan is to build all ten projects with money from grants, scholarships, sponsorships and prizes, not out of pocket. This file lists the sources that fit, checked on their official sites on **2026-11-26** (Burse@E.ON, Siemens and the E.ON Energy Challenge added on 2026-12-04 from faculty announcements). Deadlines change: check the official page again before applying.

## Who we are

A team of **three students in the same year**: Stefan Ciprian Jipa, Cosmin Marian Rosu and Alexandru Mihai Iordache, Automation and Applied Informatics, Faculty of Electrical Engineering and Computer Science, Transilvania University of Brașov, Romania. Being a team matters for several sources below: the team tier of the Fondul de Burse pentru Robotică și Programare, and the 3-student minimum of the Fondul Științescu.

## What we ask for

- **The pitch**: an open-source, AI-ready electronics lab starter pack for universities, high schools and hobbyists. Ten instruments and tools plus the shared frame for about €6,097 landed (prototype estimate of 2026-11-28, see Budget), a fraction of the price of comparable commercial equipment.
- **What makes it different** (planned for every project):
  1. **Wireless link**: an ESP32 Wi-Fi module, so a PC reads and controls each instrument without a cable, next to the isolated USB-C link.
  2. **Lab hub**: one box that connects all ten tools and exposes them to the network.
  3. **AI integration**: an AI assistant that reads and drives the instruments, through the hub or the PC (open control protocol: SCPI over USB / Wi-Fi).
  4. **Two tiers**: the buildable v1 documented here, plus an "overkill" variant per project for builders with a bigger budget.
- **Two pitches from the same repository**: the *education starter pack* (foundations, schools, university funds) and the *pro / overkill lab* (semiconductor companies, manufacturer sponsorships).
- **Pro modules for the pro pitch** (phase 3 of the [roadmap](ROADMAP.md#phase-3-pro-modules-third-row), ideas only, not in the budget below): a third 84 HP row with four 21 HP modules:
  - `smu`: four-quadrant source-measure unit, the standard semiconductor characterisation instrument;
  - `lcr_meter`: LCR / impedance analyzer, 20 Hz – 100 kHz;
  - `logic_analyzer`: 16-channel logic and protocol analyzer (I²C, SPI, UART, CAN);
  - `vna`: vector network / spectrum analyzer for the RF bench;
  - plus an OCXO / GPS-disciplined 10 MHz reference in the hub, shared by every instrument in the frame.
- **Order of work**: one working `bench_psu` first, then the frame and hub, then the other modules (see [ROADMAP.md](ROADMAP.md)). Sponsors get a tested board to show, not only plans.

## Budget

Full landed prototype costs in Romania (BNR `1 USD = 4.88 RON`, `1 EUR = 5.34 RON`, `21%` VAT, EU Nov 2026 import fees: `€3` duty + `€2` EU1 for IOSS ≤ €150, or `~2.5%` TARIC + `~140 RON` DHL/FedEx brokerage for > €150, wiring/consumables). Bench instruments and the frame were re-priced on `2026-11-28` for the [Open Lab Frame](FRAME.md) (own DC-DC converter, DIN 41612 type F connector and `3U` aluminium front panel per module; no mains parts); the three rework tools keep their `2026-11-25` figures (3D-printed shell + FR4 panels, on mains in the rework dock). Every row is copied from the cost section of the project's `<project>/<project>.md` or from `FRAME.md`. Lines marked *rough estimate, not price-checked* there (front panels; frame outer case, guide rails, backplane PCB) are included.

| Group / Project | JLC+LCSC landed ($) | Ext+Panel+Wire landed ($) | Scenario A — v1 landed ($ / € / RON) | Scenario B — Worst-case / Re-spin (+25%) ($ / € / RON) |
|---|---:|---:|---:|---:|
| **`bench_psu`** | 454 | 247 | **$701** / €641 / 3,421 RON | **$876** / €801 / 4,276 RON |
| **`oscilloscope`** | 681 | 141 | **$822** / €751 / 4,011 RON | **$1,028** / €939 / 5,017 RON |
| **`electronic_load`** | 322 | 144 | **$466** / €426 / 2,274 RON | **$583** / €532 / 2,843 RON |
| **`battery_tester`** | 319 | 257 | **$576** / €526 / 2,811 RON | **$720** / €658 / 3,514 RON |
| **`component_tester`** | 356 | 141 | **$497** / €454 / 2,425 RON | **$621** / €568 / 3,030 RON |
| **`signal_generator`** | 574 | 135 | **$709** / €648 / 3,460 RON | **$886** / €810 / 4,324 RON |
| **`multimeter`** | 419 | 196 | **$615** / €562 / 3,001 RON | **$769** / €703 / 3,752 RON |
| **Subtotal — Bench Instruments (7)** | **3,125** | **1,261** | **$4,386** / **€4,008** / **21,404 RON** | **$5,483** / **€5,011** / **26,757 RON** |
| **Open Lab Frame** (`FRAME.md`: 48 V supply, mains entry, subracks, backplane, 8 eFuses) | — | — | **$1,411** / €1,289 / 6,886 RON | **$1,764** / €1,612 / 8,608 RON |
| **Subtotal — Bench Instruments + Frame** | — | — | **$5,797** / **€5,298** / **28,289 RON** | **$7,247** / **€6,623** / **35,365 RON** |
| **`hot_plate`** | 150 | 133 | **$283** / €259 / 1,381 RON | **$354** / €324 / 1,728 RON |
| **`hot_air_gun`** | 163 | 103 | **$266** / €243 / 1,298 RON | **$332** / €303 / 1,620 RON |
| **`soldering_iron`** | 190 | 136 | **$326** / €298 / 1,591 RON | **$408** / €373 / 1,991 RON |
| **Subtotal — Soldering & Rework (3)** | **503** | **372** | **$875** / **€800** / **4,270 RON** | **$1,094** / **€1,000** / **5,339 RON** |
| **ALL 10 PROJECTS + FRAME (ordered individually)** | — | — | **$6,672** / **€6,097** / **32,559 RON** | **$8,341** / **€7,622** / **40,704 RON** |
| **ALL 10 PROJECTS + FRAME (batched orders, ~15% off, *rough estimate, not price-checked*)** | — | — | **~$5,671** / **~€5,183** / **~27,675 RON** | **~$7,090** / **~€6,479** / **~34,598 RON** |

- **Not included yet:** `lab_hub` (14 HP hub module, no BOM yet) and the ESP32 Wi-Fi modules (`+$3–6` per instrument, *rough estimate, not price-checked*).
- **Note on spare boards:** Each prototype batch produces 5 bare PCBs and 2 assembled Mainboards (1 working unit + 1 spare board for testing/backup).

## Sources

Status: **open** = accepting applications now, **next** = has a known next round, **in kind** = boards, parts or equipment instead of money, **check** = could not be confirmed online, confirm by email or in a browser.

### Grants and scholarships (money)

| Source | What it gives | Eligibility | Next deadline | Status | Link |
|---|---|---|---|---|---|
| Fondul de Burse pentru Robotică și Programare (Fundația Comunitară București, ING) | 5,000–10,000 RON individual; 10,000–25,000 RON for a team of 2–10 students | Students at a Romanian public university; no NGO needed. **We qualify for the team tier (3 students)** | Round I Apr–Jun 2027 (Round II was 7 Sep – 5 Oct 2026) | next | https://fundatiacomunitarabucuresti.ro |
| NLnet open call (Open Internet Stack) | €5,000–50,000 per project | Individuals can apply; open-source license required | 3 Jan 2027, then the 3rd of every odd month | open | https://nlnet.nl/funding.html |
| Fondul Științescu (local community foundations) | typically 15,000–20,000 RON | Initiative groups of 3+ students allowed (**our team of 3 meets the minimum**); beneficiaries must be pupils aged 6–19 (needs a partner high school) | per local foundation | check | https://stiintescu.ro |
| SAS (student entrepreneurial society) at the university, funded by FDI Domain 4 (CNFIS) | a few thousand RON for student prototypes / MVPs | Students of that university | internal calls, autumn and spring | check | ask the university SAS |
| Emergent Ventures (Mercatus Center) | flexible, from hundreds to tens of thousands of USD | Global, individuals; the application must be written by the applicant without AI | rolling | open | https://www.mercatus.org/emergent-ventures |
| Burse@E.ON (E.ON / Delgaz Grid) | 1,500 RON / month, internships with mentors, support for the bachelor thesis | Female students in years II–IV of partner faculties, including the Faculty of Electrical Engineering and Computer Science at UniTBv; individual, not for the project | 11 Dec 2026 (applications 2 Nov – 11 Dec 2026) | open | https://www.eon-romania.ro/ro/cariera/burse-eon.html |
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
| Infineon Romania (Bucharest, Iași, Brașov, Cluj) | power electronics: `bench_psu`, `electronic_load`, `hot_plate`; the pro `smu` (semiconductor characterisation) |
| NXP Semiconductors Romania (Bucharest, Sibiu, Iași, Timișoara) | sponsors university labs; the pro `smu` and `logic_analyzer` |
| Bosch Romania (Cluj, Blaj) and Fundația Bosch | technical education |
| Continental Automotive (Timișoara, Iași, Sibiu, Brașov) | scholarships, lab equipment |
| Microchip, Emerson (Cluj) | parts, boards, instrumentation |
| Fundația Orange, Fundația Vodafone | digital labs, education kits |
| Raiffeisen Comunități, Start ONG (Kaufland) | community and education grants, through an NGO |
| BRD (BRD Hubs, Mindcraft) | university STEAM ecosystem |
| Siemens SRL Brașov | already co-organises the IESC Students @ Code the Future hackathon with our faculty; a local partner the professor can approach |

### Competitions and prizes

| Competition | Fit | Deadline | Link |
|---|---|---|---|
| Hackster.io: Infineon contest | `bench_psu`, `electronic_load`, `hot_plate` | 4 Jan 2027 | https://www.hackster.io/contests |
| Hackster.io: Nordic "Sustain the System" | Wi-Fi / wireless angle | 26 Apr 2027 | https://www.hackster.io/contests |
| Hackster.io: Arduino / Renesas "Emotion in Motion" | — | 28 Jun 2027 | https://www.hackster.io/contests |
| Innovation Labs (Romania) | the hub + Wi-Fi + AI angle | check | https://www.innovationlabs.ro |
| IESC Students @ Code the Future Hackathon (faculty + Siemens SRL Brașov) | teams of exactly 3 students, which is our team; 2nd edition was 23–25 Apr 2026 | next edition not announced (2026 deadline was 15 Apr) | https://iesc.unitbv.ro/ro/stiri-si-evenimente/668-iesc-students-code-the-future-hackathon-2026-powered-by-siemens.html |
| E.ON Energy Challenge, 13th edition (E.ON Energie România / Delgaz Grid) | student competition open to IESC Brașov; the power instruments fit an energy theme | online presentation 10 Dec 2026, then check | announced by the faculty |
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
| 10 Dec 2026 | E.ON Energy Challenge online presentation |
| by 11 Dec 2026 | Burse@E.ON, for any team member it applies to (female students, years II–IV) |
| Dec 2026 | PCBWay and Eurocircuits requests; ask the university SAS and the IEEE branch about spring calls; find a professor / student association as partner |
| by 3 Jan 2027 | NLnet application (protocol + hub) |
| by 4 Jan 2027 | Hackster.io Infineon entry with `bench_psu` or `electronic_load` |
| Apr–Jun 2027 | Fondul de Burse pentru Robotică și Programare, as our team of three, for the team tier (up to 25,000 RON) |
| any time | Emergent Ventures; corporate sponsors through the faculty |
