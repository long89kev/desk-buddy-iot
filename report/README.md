# Desk Buddy report

English working draft following the six required sections of the Semester 261 IoT announcement. Build from the workspace root with `./report/build.ps1`. The resulting PDF is `output/pdf/DeskBuddy-IoT-Report-Draft.pdf`.

Edit `metadata.tex` for the cover. The confirmed course is CO3037 - Internet of Things (IoT), class CC01, taught by Dr. Nguyễn Hòa Hưng. Complete the group identifier, members, student IDs, actual task assignments, repository URL and demo URL in `main.tex` and the user guide. Names and student IDs were supplied on December 9. Actual contributions must be recorded in the report task table and supported by evidence.

This draft uses the **unofficial community HCMUT Report Template** by hoang-himself, distributed under LPPL 1.3c. The class and logo were downloaded unchanged from commit `aff8ba117445a38edc28d6b925b41f08808be18c` of <https://github.com/hoang-himself/hcmut-report>. License: `TEMPLATE-LICENSE`. Gallery: <https://www.overleaf.com/latex/templates/hcmut-report-template/mkwzqtzmkzdj>. It has not been compared with the lecturer's separately attached report template, which is not present in this workspace.

Use pdfLaTeX and BibTeX, without shell escape. Overleaf can compile `main.tex` after uploading this directory. MiKTeX packages needed by the class and report must already be installed; the build disables automatic package installation to avoid interactive prompts.

The report deliberately separates software simulation, real inference on a constructed video, user-confirmed cloud observations and outstanding physical tests. Historical test counts are attributed to the existing verification log and are not presented as a fresh run. The configuration is now two YD-ESP32-S3 boards and an external 5 V relay module, jumper H, GPIO4--7; physical acceptance remains pending.

`evidence/summary.json` is a sanitized extract with source hashes, generated from existing local records by `python report/extract_evidence.py`. Raw records under `data/` are ignored by the project and do not accompany a clean GitHub checkout. Export selected sanitized evidence and screenshots before submission; do not include tokens, credentials or webcam recordings.

December 17 update: current firmware and report sources use DHT22 DATA GPIO11, CdS AO GPIO4. The December 2 DHT20 tests remain historical. Existing report PDFs and archived hardware drawings have not been rebuilt for this change. DHT22 hardware acceptance results of December 17 are in `docs/hardware-acceptance.md`.
