# Creative directions explored

### industrial-documentation  (forge-industrial-documentation)
- concept: A machine's service manual: part numbers, spec tables, dimension lines and a signal colour on soot.
- personality: engineering
- palette: ground 191511, ink F2EEE9, accent FB784F (text-safe FB784F), secondary 84BCF6, tint 2E1C17, rule 59544F
- type: Archivo Expanded ExtraBold / Fira Sans / JetBrains Mono Medium (grotesk-widths display + humanist text + mono labels); case upper, tracking 0.0
- scale: base 21.5px, ratio 1.333, baseline unit 16px; sizes {'micro': 15.2, 'caption': 18.6, 'body': 21.5, 'lead': 26.7, 'h3': 28.7, 'h2': 53.9, 'statement': 71.9, 'display': 101.5}
- grid: 12 cols x 109.33px, gutter 32, margins 128/64/80
- graphic: {'rules': 'heavy', 'frame': 'spec', 'markers': 'part-numbers', 'texture': 'ticks', 'corner': 0}; diagrams: {'card': 'spec', 'connector': 'hairline', 'node_fill': 'raised'}; highlight: color
- images: framed like a plate, with a reference number and corner ticks
- layout: spec-sheet tables; part numbers on every figure; dimension ticks on rules; dense but ordered: everything sits on the column grid
- originality: ok

### technical-journalism  (forge-technical-journalism)
- concept: A long-read in a serious technology magazine: serif headlines, sans body, numbered evidence, pull quotes.
- personality: critical, honest, investigative, technical
- palette: ground F9F2EB, ink 1A1510, accent 0E8FA6 (text-safe 147689), secondary 278461, tint D2EDF4, rule BCB6B1
- type: Lora / Fira Sans / JetBrains Mono Medium (contemporary-serif display + humanist text + mono labels); case sentence, tracking -0.02
- scale: base 22.0px, ratio 1.414, baseline unit 16px; sizes {'micro': 14.5, 'caption': 18.5, 'body': 22.0, 'lead': 28.5, 'h3': 31.1, 'h2': 66.7, 'statement': 94.3, 'display': 142.8}
- grid: 12 cols x 109.33px, gutter 32, margins 128/64/80
- graphic: {'rules': 'double', 'frame': 'plain', 'markers': 'evidence', 'texture': None, 'corner': 0}; diagrams: {'card': 'spec', 'connector': 'hairline', 'node_fill': 'paper'}; highlight: italic
- images: inset with a thin keyline and a numbered caption
- layout: standfirst under every headline; two-column body with margin notes; pull quotes break the grid; figures numbered and captioned
- originality: ok

### diagrammatic  (forge-diagrammatic)
- concept: Visual storytelling through schematics: the system's own structure is the art.
- personality: technical
- palette: ground F5F6EE, ink 161710, accent 858615 (text-safe 73740A), secondary 81629D, tint EAECD5, rule B7B8B1
- type: Space Grotesk Bold / Inter / JetBrains Mono Medium (techno-grotesk display + neo-grotesk text + mono labels); case sentence, tracking -0.025
- scale: base 22.0px, ratio 1.414, baseline unit 16px; sizes {'micro': 14.5, 'caption': 18.5, 'body': 22.0, 'lead': 28.5, 'h3': 31.1, 'h2': 66.7, 'statement': 94.3, 'display': 142.8}
- grid: 12 cols x 109.33px, gutter 32, margins 128/64/80
- graphic: {'rules': 'hairline', 'frame': 'spec', 'markers': 'node-ids', 'texture': 'dots', 'corner': 6}; diagrams: {'card': 'spec', 'connector': 'hairline', 'node_fill': 'paper'}; highlight: underline
- images: screenshots set inside schematic frames
- layout: diagram-first pages; text in a narrow lead column; node ids in captions
- originality: ok

## Measured against the reference craft bands

| direction | affinity | whitespace (min) | accent coverage (max) | display:body | originality |
|---|---|---|---|---|---|
| industrial-documentation | 5.5 | 0.90 ok | 0.038 ok | 4.7 ok | ok |
| technical-journalism | 4 | 0.91 ok | 0.007 ok | 6.5 ok | ok |
| diagrammatic | 3 | 0.91 ok | 0.004 ok | 6.5 ok | ok |
