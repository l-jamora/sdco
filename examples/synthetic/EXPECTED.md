# Synthetic example: expected results

Written by hand from DESIGN.md, the axioms in `SDCO.rdf` (read as text) and `severity/rules_illustrative.csv` before the pipeline was run on the file. The same values are in `check_synthetic.py`, which asserts them. Where a first estimate of mine was wrong (see the end), the pipeline was right and the arithmetic, not the rule logic, was corrected.

## Counts

- 7 pipe sections, 8 nodes, 8 inspection reports (4 pipes, 4 nodes), 73 condition reports (38 pipe, 35 node).
- Classification: every report gets its code class and the class of each characterization that SDCO defines (`CODE`, `CODE1_x`/`CODE2_x`, or `CODE_x` when the code has only characterization 1). XYZ gets none.
- Materialization (most specific filler per property, via `someValuesFrom` restrictions): **106 findings (212 triples)**: each finding is a link `report prop node` plus `node a Filler`; 124 on pipe reports, 88 on node reports) on 72 reports.
- `make validate`: **73 condition reports checked, 4 violations**: `H03 1.0 BAD` (SPARQLConstraint on `hasCharacterization2`: char 2 only allowed with char 1 B; deliberate), `H04 6.0 XYZ` (InConstraint on `hasConditionCode`), `H04 2.0 BAB` (InConstraint on `hasCharacterization1`, value Q), `H04 4.0 BBG` (MaxCount on `hasCharacterization1`). DIN EN 13508-2 quantification and clock requirements (`scripts/authoring/code_requirements.csv`; `00` in HZ006 counts as no position, and every pipe report has `00`, node reports have none): **20 warnings** (required, missing): quantification on H01 15.0 BBA, 18.0 BBC, 19.0 BDD, 2.5 BCA, 4.0 BAB, H02 22.0 BAA, H03 11.0 BAB, 12.0 BBH, 15.0 BCC, 7.0 BAJ, 9.0 BAK (char 1 A), H04 2.0 BAB, 8.0 BAB, N03 DAB, DAQ, N04 DBC, DCG, DCI; clock on H03 7.0 BAJ (char 1 B) and N03 DDA. **57 infos** (recommended, missing): quantification on H02 24.0 BAC and N03 DAC; clock on the other 55 reports whose code has a recommended clock row (all 30 such pipe reports, the 17 DAF and N03 DAB, DAC, DAN, N04 DBA, DBC, DBF, DCA, DCG). Not flagged: BAD (quantification only for char 1 C), DAR C (only G/H), BDB, BDC, XYZ and node codes without a row.
- Severity (illustrative rules): **34 assessments on 24 reports** (23 on 13 BAB reports, 11 on 11 DAF reports), crack length on 6 reports, output **176 triples** (34 x 5 + 6). Two input gaps: BAB 1 B without quantification (`H04 8.0 BAB`) and DAF without zone (`N03 0.3 DAF`).
- Crack lengths (m): H01 8.0/12.0 = 4.0; H02 3.0/5.5 = 2.5; H02 9.0/12.0 = 3.0. The point BAB at H01 6.0 has none.
- Competency questions (`make cq DATA=examples/synthetic/sdco-synthetic-parsed.rdf`), from the per-report table below: CQ6 pipe sections with any fissure (BAB) **4** (H01-H04); CQ7 with a crack fissure (BAB char 1 B) **3** (H01, H02, H04); CQ8 nodes with a vertical crack fissure (DAB B/A) **1** (N03); CQ9 reports with an operational defect **9** (H01 15.0 BBA, H01 18.0 BBC, H03 12.0 BBH, 13.0 BBG, 14.0 BBF, H04 4.0 BBG, N04 DBA, DBC, DBF); CQ10 inspections with structural and operational defects **3** (H01, H03, H04; N04 has no DA* code); CQ11 reports with a cross-section reduction of at least 10% **0** (every quantification in the file is a crack width in mm). Each SDCO answer must equal its literal baseline.
- Map: CRS EPSG:25832, 7 pipes, 8 nodes, 73 reports; H02 12.0 BAB at (460120.000, 5400488.000), H01 6.0 BAB at (460106.000, 5400500.000), H03 9.0 BAK at (460129.000, 5400475.000).

Note: the synthetic file deliberately contains an invalid char 1/char 2 combination (`H03 1.0 BAD`: char 1 A with char 2 B; `H03 2.0 BAD` is the valid coding B/B). A DL reasoner (`--reason`) therefore reports the file as inconsistent; the fast path and SHACL handle it (the latter flags it).

## Per report

Severity column: requirement = class (rule id); C = case by case, N = no class defined; `-` = no assessment.

| Report | SDCO classes | Materialized fillers | Severity |
|---|---|---|---|
| H01 0.0 BDB | BDB | hasPipeFeature=GeneralRemark | - |
| H01 2.5 BCA | BCA BCA1_A BCA2_A | hasPipeInventoryFeature=Junction,OpenConnection | - |
| H01 4.0 BAB | BAB BAB1_A BAB2_A | hasPipeFabricDamage=SurfaceCrackFissure; hasDamageOrientation=Longitudinal | S = 3 (ILL-BAB-01) |
| H01 6.0 BAB | BAB BAB1_B BAB2_A | hasPipeFabricDamage=CrackFissure; hasDamageOrientation=Longitudinal | D = 1 (ILL-BAB-02a), S = 1 (ILL-BAB-03a) |
| H01 8.0 BAB | BAB BAB1_B BAB2_A | hasPipeFabricDamage=CrackFissure; hasDamageOrientation=Longitudinal | D = 1 (ILL-BAB-02a), S = 0 (ILL-BAB-04a); length 4.0 |
| H01 12.0 BAB | BAB BAB1_B BAB2_A | hasPipeFabricDamage=CrackFissure; hasDamageOrientation=Longitudinal | D = 1 (ILL-BAB-02a), S = 0 (ILL-BAB-04a); length 4.0 |
| H01 15.0 BBA | BBA BBA_B | hasPipeOperationDamage=IndependentFineRoots | - |
| H01 18.0 BBC | BBC BBC_A | hasPipeOperationDamage=FineSettledDeposit | - |
| H01 19.0 BDD | BDD BDD_C | hasPipeFeature=WaterLevel; hasWater=TurbidWastewater | - |
| H02 0.0 BDB | BDB | hasPipeFeature=GeneralRemark | - |
| H02 3.0 BAB | BAB BAB1_C BAB2_A | hasPipeFabricDamage=FractureFissure; hasDamageOrientation=Longitudinal | D = 3 (ILL-BAB-02b), S = 3 (ILL-BAB-03b); length 2.5 |
| H02 5.5 BAB | BAB BAB1_C BAB2_A | hasPipeFabricDamage=FractureFissure; hasDamageOrientation=Longitudinal | D = 3 (ILL-BAB-02b), S = 3 (ILL-BAB-03b); length 2.5 |
| H02 9.0 BAB | BAB BAB1_B BAB2_A | hasPipeFabricDamage=CrackFissure; hasDamageOrientation=Longitudinal | D = 3 (ILL-BAB-02b), S = 2 (ILL-BAB-04b); length 3.0 |
| H02 12.0 BAB | BAB BAB1_B BAB2_A | hasPipeFabricDamage=CrackFissure; hasDamageOrientation=Longitudinal | D = 3 (ILL-BAB-02b), S = 2 (ILL-BAB-04b); length 3.0 |
| H02 14.0 BAB | BAB BAB1_B BAB2_B | hasPipeFabricDamage=CrackFissure; hasDamageOrientation=Circumferential | D = 3 (ILL-BAB-02b), S = N (ILL-BAB-05) |
| H02 16.0 BAB | BAB BAB1_C BAB2_C | hasPipeFabricDamage=FractureFissure; hasDamageOrientation=Complex | D = 1 (ILL-BAB-02a), S = C (ILL-BAB-06) |
| H02 18.0 BAB | BAB BAB1_B BAB2_D | hasPipeFabricDamage=CrackFissure; hasDamageOrientation=Helical | D = 1 (ILL-BAB-02a), S = C (ILL-BAB-06) |
| H02 20.0 BAB | BAB BAB1_C | hasPipeFabricDamage=FractureFissure | D = 3 (ILL-BAB-02b) |
| H02 22.0 BAA | BAA BAA_A | hasPipeFabricDamage=Deformation; hasDamageOrientation=Vertical | - |
| H02 24.0 BAC | BAC BAC_B | hasPipeFabricDamage=MissingWallBreakOrCollapse | - |
| H03 1.0 BAD | BAD BAD1_A BAD2_B | hasPipeFabricDamage=DisplacedBrickworkOrMasonry,NothingVisible | - |
| H03 2.0 BAD | BAD BAD1_B BAD2_B | hasPipeFabricDamage=NothingVisible | - |
| H03 3.0 BAF | BAF BAF1_C BAF2_A | hasPipeFabricDamage=VisibleAggregate; hasDamageCause=Mechanical | - |
| H03 5.0 BAH | BAH BAH_A | hasPipeFabricDamage=IncorrectPositionConnection | - |
| H03 7.0 BAJ | BAJ BAJ_B | hasPipeFabricDamage=DisplacedJoint; hasDamageOrientation=Radial | - |
| H03 9.0 BAK | BAK BAK1_A BAK2_B | hasPipeFabricDamage=DetachedLining; hasDamageOrientation=Circumferential | - |
| H03 10.0 BAN | BAN | hasPipeFabricDamage=PorousPipe | - |
| H03 11.0 BAB | BAB BAB1_A BAB2_E | hasPipeFabricDamage=SurfaceCrackFissure; hasDamageOrientation=StarFissure | S = 3 (ILL-BAB-01) |
| H03 12.0 BBH | BBH BBH1_A BBH2_B | hasPipeOperationDamage=RatVermin; hasLocation=InConnection | - |
| H03 13.0 BBG | BBG | hasPipeOperationDamage=Exfiltration | - |
| H03 14.0 BBF | BBF BBF_B | hasPipeOperationDamage=DrippingInfiltration | - |
| H03 15.0 BCC | BCC BCC1_A BCC2_B | hasPipeInventoryFeature=SewerCurvature; hasHorizontalCurvatureDirection=Left; hasVerticalCurvatureDirection=Down | - |
| H03 16.0 BCB | BCB BCB_B | hasPipeInventoryFeature=LocalisedLiningOfPipeRepair | - |
| H03 17.0 BDC | BDC BDC1_A BDC2_B | hasPipeFeature=InspectionTermination; hasTerminationReason=Obstruction,AuthorityInstruction | - |
| H04 2.0 BAB | BAB | hasPipeFabricDamage=Fissure | - |
| H04 4.0 BBG | BBG | hasPipeOperationDamage=Exfiltration | - |
| H04 6.0 XYZ | - | - | - |
| H04 8.0 BAB | BAB BAB1_B BAB2_A | hasPipeFabricDamage=CrackFissure; hasDamageOrientation=Longitudinal | - |
| N01 0.0 DDB | DDB | hasNodeFeature=GeneralRemark | - |
| N01 0.5 DAF | DAF DAF1_A | hasNodeFabricDamage=IncreasedRoughness | S = 2 (ILL-DAF-01) |
| N01 0.9 DAF | DAF DAF1_B | hasNodeFabricDamage=Spalling | B = 3 (ILL-DAF-03) |
| N01 1.2 DAF | DAF DAF1_D | hasNodeFabricDamage=AggregateProjectingFromSurface | S = 2 (ILL-DAF-01) |
| N01 1.5 DAF | DAF DAF1_E | hasNodeFabricDamage=MissingAggregate | S = 1 (ILL-DAF-02) |
| N01 1.8 DAF | DAF DAF1_H | hasNodeFabricDamage=CorrodedReinforcement | B = 3 (ILL-DAF-03) |
| N01 2.1 DAF | DAF DAF1_I | hasNodeFabricDamage=MissingWallSurface | D = 2 (ILL-DAF-04) |
| N02 0.0 DDB | DDB | hasNodeFeature=GeneralRemark | - |
| N02 0.6 DAF | DAF DAF1_I | hasNodeFabricDamage=MissingWallSurface | - |
| N02 0.9 DAF | DAF DAF1_Z | hasNodeFabricDamage=OtherSurfaceDamage | S = C (ILL-DAF-05) |
| N02 1.2 DAF | DAF DAF1_K DAF2_A | hasNodeFabricDamage=Blistering; hasDamageCause=Mechanical | B = N (ILL-DAF-06) |
| N02 1.5 DAF | DAF DAF1_K DAF2_C | hasNodeFabricDamage=Blistering; hasDamageCause=ChemicalUpperPart | - |
| N02 1.8 DAF | DAF DAF1_K DAF2_B | hasNodeFabricDamage=Blistering; hasDamageCause=Chemical | - |
| N02 2.1 DAF | DAF DAF1_J | hasNodeFabricDamage=CorrosionProductsOnSurface | B = 1 (ILL-DAF-07) |
| N02 2.4 DAF | DAF DAF1_J | hasNodeFabricDamage=CorrosionProductsOnSurface | B = 1 (ILL-DAF-07) |
| N02 2.7 DAF | DAF DAF1_C | hasNodeFabricDamage=VisibleAggregate | - |
| N02 3.0 DAF | DAF DAF1_F | hasNodeFabricDamage=VisibleReinforcement | - |
| N02 3.3 DAF | DAF DAF1_G | hasNodeFabricDamage=ReinforcementProjectingFromSurface | S = 1 (ILL-DAF-02) |
| N03 0.0 DDA | DDA | hasNodeFeature=GeneralPhotograph | - |
| N03 0.3 DAF | DAF DAF1_B | hasNodeFabricDamage=Spalling | - |
| N03 0.6 DAB | DAB DAB1_B DAB2_A | hasNodeFabricDamage=CrackFissure; hasDamageOrientation=Vertical | - |
| N03 0.9 DAC | DAC DAC_A | hasNodeFabricDamage=Break | - |
| N03 1.2 DAQ | DAQ DAQ_B | hasNodeFabricDamage=MissingStep | - |
| N03 1.5 DAR | DAR DAR_C | hasNodeFabricDamage=MissingCover | - |
| N03 1.8 DAN | DAN | hasNodeFabricDamage=PorousWall | - |
| N04 0.0 DBA | DBA DBA_A | hasNodeOperationDamage=TapRoot | - |
| N04 0.4 DBC | DBC DBC_B | hasNodeOperationDamage=CoarseSettledDeposit | - |
| N04 0.8 DBF | DBF DBF1_A DBF2_B | hasNodeOperationDamage=SweatingInfiltration,InvertConnectionInfiltration | - |
| N04 1.2 DCA | DCA DCA1_A DCA2_B | hasNodeInventoryFeature=BenchingConnection,ConnectionDischargeBenching | - |
| N04 1.6 DCG | DCG DCG1_B DCG2_A | hasNodeInventoryFeature=RectangularConnectingPipeline; hasConnectionDischargeDirection=ConnectionDischargeIntoNode | - |
| N04 2.0 DCH | DCH DCH_B | hasNodeInventoryFeature=WorkingBenching | - |
| N04 2.4 DCI | DCI DCI1_A DCI2_B | hasNodeInventoryFeature=DefectiveChannel,WidensChannel | - |
| N04 2.8 DCN | DCN DCN_A | hasNodeInventoryFeature=WorkingSiltPit | - |
| N04 3.2 DDC | DDC DDC1_A | hasNodeFeature=InspectionTermination; hasTerminationReason=UnableToLiftCover | - |
| N04 3.6 DDD | DDD | hasNodeFeature=WaterLevel | - |

## Corrections of my own estimates

- First tally of severity assessments was 32 (176 triples would then have been 166). Recounting the per-report table gives 34 (23 BAB + 11 DAF), which the pipeline reproduces; the per-report values themselves needed no change.
