# Synthetic example: design

Everything in `sdco-synthetic.xml` is invented: no value comes from the DWA M 150 example file or from real networks. Only the tag structure (record types HG/KG/HI/KI/HZ/KZ/GO/GP, `FD`, `RT`) follows DWA M 150 type B. Designations are `SYN-H01`..`SYN-H07` (pipes) and `SYN-N01`..`SYN-N08` (nodes); street `Musterweg`, district `Beispielhausen`. Coordinates are UTM zone 32 (`GP002` = `UTM`) around E 460100 to 460160, N 5400421 to 5400500, laid out on a plain grid so every pipe's geometric length equals its `HG310` length. Station 0 is the top node (`HG003`) of each pipe.

## Network

| Pipe | Top -> bottom | Material | DN | Length (m) | Inspection |
|---|---|---|---|---|---|
| SYN-H01 | SYN-N01 -> SYN-N02 | B | 300 | 20.00 | 12.03.2024 09:00:00 |
| SYN-H02 | SYN-N02 -> SYN-N03 | STZ | 400 | 25.00 | 12.03.2024 10:30:00 |
| SYN-H03 | SYN-N03 -> SYN-N04 | PVCU | 250 | 18.00 | 13.03.2024 08:15:00 |
| SYN-H04 | SYN-N04 -> SYN-N05 | B | 600 | 30.00 | 14.03.2024 11:00:00 |
| SYN-H05 | SYN-N06 -> SYN-N03 | STZ | 200 | 15.00 | none |
| SYN-H06 | SYN-N05 -> SYN-N07 | B | 500 | 22.00 | none |
| SYN-H07 | SYN-N07 -> SYN-N08 | PE | 300 | 24.00 | none |

| Node | Inspection |
|---|---|
| SYN-N01 | 12.03.2024 13:00:00 |
| SYN-N02 | 12.03.2024 13:40:00 |
| SYN-N03 | 13.03.2024 09:30:00 |
| SYN-N04 | 13.03.2024 10:10:00 |
| SYN-N05 | none |
| SYN-N06 | none |
| SYN-N07 | none |
| SYN-N08 | none |

## Condition reports and what they test

Report id = `PARSED_Condition_SYN_<id>` as the parser names it (component, station or depth with `.` as `_`, code). Coverage: all 8 SDCO code families (PipeFabric, PipeOperation, PipeInventory, PipeOther, NodeFabric, NodeOperation, NodeInventory, NodeOther), every BAB and DAF row of `severity/rules_illustrative.csv`, the crack-length pairs, one point BAB, four `make validate` violations, two severity input gaps.

| Component | Station/depth | Code | Char 1 | Char 2 | Other | Purpose |
|---|---|---|---|---|---|---|
| SYN-H01 | 0.0 | BDB |  |  |  | Station 0 = top node; remark without characterization |
| SYN-H01 | 2.5 | BCA | A | A |  | two characterizations whose fillers are incomparable siblings (both materialized, parent Connection dropped) |
| SYN-H01 | 4.0 | BAB | A | A |  | ILL-BAB-01 (c1 A, requirement S, any c2) |
| SYN-H01 | 6.0 | BAB | B | A | q=12 | point BAB without continuous code: no crack length, so the general rows ILL-BAB-03a fire; ILL-BAB-02a (w>=10) |
| SYN-H01 | 8.0 | BAB | B | A | q=12, linear A1 | numbered pair A1 start; length 4.0 m >= 3: ILL-BAB-04a replaces general 03a |
| SYN-H01 | 12.0 | BAB | B | A | q=12, linear B1 | numbered pair B1 finish; gets the same length 4.0 m |
| SYN-H01 | 15.0 | BBA | B |  |  | family PipeOperation: Roots |
| SYN-H01 | 18.0 | BBC | A |  |  | family PipeOperation: Settled Deposit |
| SYN-H01 | 19.0 | BDD | C |  |  | family PipeOther: Water Level |
| SYN-H02 | 0.0 | BDB |  |  |  | family PipeOther: General Remark |
| SYN-H02 | 3.0 | BAB | C | A | q=6, linear A1 | numbered pair A1 start; length 2.5 m < 3: general row 03b stays, 04 not applicable |
| SYN-H02 | 5.5 | BAB | C | A | q=6, linear B1 | numbered pair B1 finish (2.5 m) |
| SYN-H02 | 9.0 | BAB | B | A | q=8, linear A | unnumbered pair A start; length exactly 3.0 m (boundary >=): ILL-BAB-04b |
| SYN-H02 | 12.0 | BAB | B | A | q=8, linear B | unnumbered pair B finish (3.0 m) |
| SYN-H02 | 14.0 | BAB | B | B | q=4 | ILL-BAB-05: no class defined for S (c2 B); D via 02b (w<10) |
| SYN-H02 | 16.0 | BAB | C | C | q=15 | ILL-BAB-06: case-by-case for S (c2 C); D via 02a |
| SYN-H02 | 18.0 | BAB | B | D | q=10 | ILL-BAB-06 with c2 D; w=10 exactly (boundary >=10): 02a |
| SYN-H02 | 20.0 | BAB | C |  | q=2 | no characterization 2: only the D row fires, no S rule applies |
| SYN-H02 | 22.0 | BAA | A |  |  | family PipeFabric: Deformation |
| SYN-H02 | 24.0 | BAC | B |  |  | family PipeFabric: Break Or Collapse |
| SYN-H03 | 1.0 | BAD | A | B |  | invalid on purpose: char 2 B (nothing visible) only goes with char 1 B, so this is the deliberate 4th `make validate` violation; 2.0 shows the corrected coding |
| SYN-H03 | 2.0 | BAD | B | B |  | valid counterpart of 1.0: char 2 depends on char 1 B (bricks missing, nothing visible) |
| SYN-H03 | 3.0 | BAF | C | A |  | family PipeFabric: Surface |
| SYN-H03 | 5.0 | BAH | A |  |  | family PipeFabric: Defective Connection |
| SYN-H03 | 7.0 | BAJ | B |  |  | family PipeFabric: Displaced Joint |
| SYN-H03 | 9.0 | BAK | A | B |  | family PipeFabric: Lining |
| SYN-H03 | 10.0 | BAN |  |  |  | family PipeFabric: Porous Pipe |
| SYN-H03 | 11.0 | BAB | A | E |  | ILL-BAB-01 with c2 E: S only, no D row for c1 A |
| SYN-H03 | 12.0 | BBH | A | B |  | family PipeOperation: Vermin |
| SYN-H03 | 13.0 | BBG |  |  |  | family PipeOperation: Exfiltration |
| SYN-H03 | 14.0 | BBF | B |  |  | family PipeOperation: Infiltration |
| SYN-H03 | 15.0 | BCC | A | B |  | family PipeInventory: Sewer Curvature |
| SYN-H03 | 16.0 | BCB | B |  |  | family PipeInventory: Point Repair |
| SYN-H03 | 17.0 | BDC | A | B |  | family PipeOther: Inspection Termination |
| SYN-H04 | 2.0 | BAB | Q |  |  | VIOLATION: characterization 1 'Q' is not a BAB value (sh:in); still classified as BAB |
| SYN-H04 | 4.0 | BBG | A |  |  | VIOLATION: BBG has no characterization, char 1 'A' given (sh:maxCount 0) |
| SYN-H04 | 6.0 | XYZ |  |  |  | VIOLATION: code XYZ not in DIN EN 13508-2; no class, no fillers |
| SYN-H04 | 8.0 | BAB | B | A |  | severity input gap: BAB 1 B without quantification; no severity rule can fire |
| SYN-N01 | 0.0 | DDB |  |  |  | family NodeOther: General Remark |
| SYN-N01 | 0.5 | DAF | A |  | zone C | ILL-DAF-01 (c1 A-D, zone B-F) |
| SYN-N01 | 0.9 | DAF | B |  | zone I | ILL-DAF-03 (zone I/J, requirement B) |
| SYN-N01 | 1.2 | DAF | D |  | zone F | ILL-DAF-01, zone F (upper edge of B-F) |
| SYN-N01 | 1.5 | DAF | E |  | zone D | ILL-DAF-02 (c1 E-H) |
| SYN-N01 | 1.8 | DAF | H |  | zone J | ILL-DAF-03, zone J |
| SYN-N01 | 2.1 | DAF | I |  | zone C | ILL-DAF-04 (c1 I, zone C-F, requirement D) |
| SYN-N02 | 0.0 | DDB |  |  |  | family NodeOther: General Remark |
| SYN-N02 | 0.6 | DAF | I |  | zone B | c1 I in zone B: outside ILL-DAF-04 zones, no assessment |
| SYN-N02 | 0.9 | DAF | Z |  | zone E | ILL-DAF-05: case-by-case (c1 Z) |
| SYN-N02 | 1.2 | DAF | K | A | zone C | ILL-DAF-06: no class defined (c1 K, c2 A); second characterization with a different property |
| SYN-N02 | 1.5 | DAF | K | C | zone C | c1 K with c2 C: outside ILL-DAF-06 (c2 A/B), no assessment |
| SYN-N02 | 1.8 | DAF | K | B | zone I | c1 K c2 B but zone I: outside ILL-DAF-06 zones, no assessment |
| SYN-N02 | 2.1 | DAF | J |  |  | ILL-DAF-07 without a zone (c1 J needs none) |
| SYN-N02 | 2.4 | DAF | J |  | zone C | ILL-DAF-07 with zone C |
| SYN-N02 | 2.7 | DAF | C |  | zone H | zone H is in no rule: no assessment |
| SYN-N02 | 3.0 | DAF | F |  | zone A | zone A is in no rule: no assessment |
| SYN-N02 | 3.3 | DAF | G |  | zone B | ILL-DAF-02, zone B (lower edge) |
| SYN-N03 | 0.0 | DDA |  |  |  | family NodeOther: General Photograph |
| SYN-N03 | 0.3 | DAF | B |  |  | severity input gap: DAF other than J without zone |
| SYN-N03 | 0.6 | DAB | B | A |  | family NodeFabric: Fissure |
| SYN-N03 | 0.9 | DAC | A |  |  | family NodeFabric: Break Or Collapse |
| SYN-N03 | 1.2 | DAQ | B |  |  | family NodeFabric: Defective Step Or Ladder |
| SYN-N03 | 1.5 | DAR | C |  |  | family NodeFabric: Defective Cover Or Frame |
| SYN-N03 | 1.8 | DAN |  |  |  | family NodeFabric: Porous Wall |
| SYN-N04 | 0.0 | DBA | A |  |  | family NodeOperation: Roots |
| SYN-N04 | 0.4 | DBC | B |  |  | family NodeOperation: Settled Deposit |
| SYN-N04 | 0.8 | DBF | A | B |  | two characterizations, incomparable fillers under Infiltration (both materialized) |
| SYN-N04 | 1.2 | DCA | A | B |  | BenchingConnection subsumes NodeConnection; second filler under Benching is kept |
| SYN-N04 | 1.6 | DCG | B | A |  | family NodeInventory: Connecting Pipeline |
| SYN-N04 | 2.0 | DCH | B |  |  | family NodeInventory: Benching |
| SYN-N04 | 2.4 | DCI | A | B |  | family NodeInventory: Channel |
| SYN-N04 | 2.8 | DCN | A |  |  | family NodeInventory: Silt Pit |
| SYN-N04 | 3.2 | DDC | A |  |  | family NodeOther: Inspection Termination |
| SYN-N04 | 3.6 | DDD |  |  |  | family NodeOther: Water Level |

## Notes from running the parser

- The parser accepted the file as written: 119 items, no warnings, no placeholder references (all `RT` codes used exist in m150-onto).
- The CoordinateSystem individual for `GP002 = UTM` is `PARSED_CoordinateSystem_UTM` with label `UTM`; `severity/build_map.py` maps that label to EPSG:25832.
- Coordinates are written to `GP003`/`GP004` (`hasEasting`/`hasNorthing`), which `build_map.py` reads. `build_map.py` also accepts `GP005`/`GP006` (`hasEastCoordinate`/`hasNorthCoordinate`) as a fallback.
- Node geometry (`GO` under `KG`) is not parsed. Node positions come from the pipe end points whose `GP001` starts with the node designation, hence `GP001 = <node>_<pipe>`.
- Condition individuals are named from component, station and code only: two reports with the same code at the same station of one pipe would collapse into one individual. Every (station, code) here is unique.
- Running the parser writes a log into `../m150-onto/logs/` (ignored by that repo's git).
