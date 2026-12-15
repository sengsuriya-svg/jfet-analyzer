# Lab 05 — JFET Analyzer Design

## Design Decision / Approval
Design reviewed and approved by me.  
เหตุผลที่อนุมัติ: โครงสร้างนี้ครอบคลุมโจทย์ Lab 5 (Transfer + Self-Bias) โดยแยกโมดูลคำนวณออกจาก CLI ทำให้ตรวจสมการได้ง่าย, หน่วยเป็นระบบเดียว (mA, kΩ, V), และมี Validation/Warning ตามข้อจำกัดของโมเดล Shockley จึงเหมาะกับการทำและตรวจภายในคาบเดียว

## 1) Problem Statement
โปรแกรมนี้มีไว้สำหรับนักศึกษาวิศวกรรมไฟฟ้าที่ต้องการวิเคราะห์ N-channel JFET ในโหมด DC เพื่อดูความสัมพันธ์ `ID-VGS` (Transfer Characteristic) และคำนวณจุดทำงาน Self-Bias (Q-point) จากพารามิเตอร์ที่กำหนด ปัญหาหลักคือการคำนวณมือเสี่ยงผิดหน่วยและเลือกคำตอบผิดจากรากที่ไม่ใช่ทางฟิสิกส์ โปรแกรมจะช่วยคำนวณ แสดงกราฟ และแจ้งเตือนเมื่ออินพุตหรือผลลัพธ์อยู่นอกช่วงที่โมเดลใช้ได้ เพื่อให้ผู้ใช้ตรวจสอบคำตอบได้อย่างมีหลักฐาน

## 2) Scope
### In-Scope
- N-channel JFET 1 ตัว (DC)
- Shockley Transfer Characteristic: `ID = IDSS * (1 - VGS/VP)^2`
- Self-Bias DC: `VGS = -ID*RS`, `VDS = VDD - ID*(RD + RS)`
- Python CLI + ตารางผลลัพธ์ + กราฟ PNG
- Validation และ Warning ตามขอบเขตโมเดล

### Out-of-Scope
- AC small-signal/gain analysis
- MOSFET, BJT, multi-stage amplifier
- Web UI/Flask/GUI, SPICE/ngspice, Playwright
- Temperature effects, manufacturing variation, transient simulation

## 3) Functional Requirements (FR)
- **FR-01 (Transfer Data):** ระบบต้องรับ `IDSS` (mA), `VP` (V, < 0) และช่วง `VGS` แล้วคำนวณค่า `ID` (mA) ตามสมการ Shockley ในช่วง `VP <= VGS <= 0` เพื่อสร้างชุดข้อมูล Transfer Curve ได้
- **FR-02 (Transfer Plot):** ระบบต้องสร้างกราฟ `ID (mA)` vs `VGS (V)` พร้อมชื่อแกนและหน่วย และบันทึกไฟล์กราฟได้
- **FR-03 (Self-Bias Q-point):** ระบบต้องรับ `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS` (mA), `VP` (V) แล้วคำนวณ `IDQ`, `VGSQ`, `VDSQ` โดยเลือกเฉพาะ Physical Root ที่สอดคล้องกับ Self-Bias และช่วง `VP <= VGS <= 0`
- **FR-04 (Validation/Warning):** ระบบต้องตรวจ Input/Model validity และแสดงข้อความ Error หรือ Warning ที่เหมาะสมเมื่อค่าอยู่นอกช่วง (เช่น `VP >= 0`, `VGS > 0`, `VDS < VGS - VP`) โดยไม่รายงานผลเป็น Q-point ที่เชื่อถือได้

## 4) Non-Functional Requirements (NFR)
- **NFR-01 (Unit Consistency):** ระบบต้องใช้หน่วยสอดคล้องกันทั้งโปรแกรมเป็น `mA, kΩ, V` และแสดงหน่วยในผลลัพธ์/กราฟอย่างชัดเจน
- **NFR-02 (Reproducibility):** ผู้ใช้สามารถรันโปรแกรมซ้ำด้วยคำสั่งที่ระบุใน README และได้ผลลัพธ์รูปแบบเดียวกันจาก Input เดิม
- **NFR-03 (Transparency):** ผลลัพธ์ต้องแยกสถานะชัดเจน (`OK`, `CUTOFF`, `INVALID_INPUT`, `MODEL_NOT_APPLICABLE`) เพื่อให้ผู้ใช้ตรวจสอบย้อนหลังได้

## 5) Acceptance Criteria
| Case | Input / Condition | Expected Behavior |
|---|---|---|
| AC-01 (J1) | `IDSS=8 mA, VP=-4 V, VGS=0 V` | โปรแกรมคำนวณได้ `ID = 8 mA` |
| AC-02 (J3) | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | โปรแกรมคำนวณได้ `ID = 2 mA` ตาม Shockley |
| AC-03 (J4) | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | ได้ Physical Q-point: `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V` และสถานะผ่านเงื่อนไข Saturation |
| AC-04 (J5) | เปลี่ยนจาก J4 เป็น `VDD=6 V` | คำนวณ Q-point จากสมการได้ แต่ต้องแสดง `WARNING/MODEL_NOT_APPLICABLE` เพราะ `VDS < VGS - VP` |
| AC-05 (J6) | `VP >= 0` หรือ `VGS > 0` | โปรแกรมปฏิเสธอินพุต/แจ้งขอบเขตโมเดล พร้อมข้อความที่เหมาะสม ไม่คำนวณต่อแบบผิดเงื่อนไข |

## 6) Input / Output Contract
### Input Contract
| Name | Meaning | Unit | Valid Range / Rule |
|---|---|---:|---|
| `IDSS` | Drain current at `VGS=0` | mA | `IDSS > 0` |
| `VP` | Pinch-off voltage (`VGS(off)`) | V | `VP < 0` (N-channel convention in this lab) |
| `VGS` | Gate-to-source voltage | V | สำหรับ Shockley: `VP <= VGS <= 0`; `VGS < VP` = cutoff; `VGS > 0` = outside lab scope |
| `VDD` | Drain supply voltage | V | `VDD > 0` |
| `RD` | Drain resistor | kΩ | `RD >= 0` |
| `RS` | Source resistor | kΩ | `RS > 0` (Self-Bias ต้องมี RS) |

หน่วยที่ใช้ทั้งระบบ: **mA, kΩ, V** เท่านั้น (เพราะ `mA * kΩ = V`) ห้ามผสม A/Ω กับ mA/kΩ โดยไม่แปลง

### Output Contract
| Name | Meaning | Unit |
|---|---|---:|
| `ID` | Drain current (transfer point) | mA |
| `IDQ`, `VGSQ`, `VDSQ` | Self-bias operating point | mA, V, V |
| `status` | Result status | text |
| `message` | Human-readable reason/warning | text |
| `transfer_curve.png` | Plot of `ID vs VGS` | image file |

### Error / Warning Cases
- `INVALID_INPUT`: ค่าหน่วย/ช่วงผิด (เช่น `IDSS <= 0`, `VP >= 0`, `RS <= 0`)
- `CUTOFF`: `VGS <= VP` ให้ `ID ≈ 0 mA` (ตามนิยาม cutoff ของแบบจำลองนี้)
- `OUT_OF_MODEL_SCOPE`: `VGS > 0` สำหรับ N-channel ใน Lab นี้ (ไม่ใช้สมการ Shockley ต่อ)
- `MODEL_NOT_APPLICABLE`: ได้รากทางคณิตศาสตร์แต่ไม่ผ่านเงื่อนไข Saturation `VDS >= VGS - VP`

## 7) Architecture / Data Flow
```mermaid
flowchart LR
    A[User Input\nCLI args] --> B[Validate Inputs\nunits/ranges]
    B -->|valid| C[Transfer Model\njfet_model.py]
    B -->|valid| D[Self-Bias Solver\nself_bias.py]
    B -->|invalid| E[Error / Warning Output]
    C --> F[ID-VGS samples]
    F --> G[Plot + Table\nmain.py]
    D --> H{Physical Root?\nVP <= VGS <= 0}
    H -->|no| E
    H -->|yes| I{Saturation?\nVDS >= VGS-VP}
    I -->|yes| J[Q-point Result\nOK]
    I -->|no| K[Warning\nMODEL_NOT_APPLICABLE]
    J --> G
    K --> G
    G --> L[Student Verification\ndocs/validation.md]
```

### Module Responsibilities
- `src/jfet_model.py` — คำนวณ `ID` จาก Shockley, ตรวจช่วง `VGS/VP/IDSS`, สร้างชุดข้อมูล transfer curve
  - Input: `idss_mA`, `vp_V`, `vgs_V` หรือช่วง VGS
  - Output: `ID` (mA) หรือ list ของจุด `(VGS, ID, status)`
- `src/self_bias.py` — คำนวณ Q-point Self-Bias, เลือก Physical Root, ตรวจ Saturation
  - Input: `vdd_V`, `rd_kohm`, `rs_kohm`, `idss_mA`, `vp_V`
  - Output: dict `{idq_mA, vgsq_V, vdsq_V, vds_min_V, status, message, roots}`
- `main.py` — CLI entry point, เรียกโมดูล, แสดงตาราง, สร้างกราฟ, คืน exit code ที่เหมาะสม

## 8) Design Notes (My Decisions)
- เลือก Python CLI เพราะเล็ก ง่ายต่อการรันซ้ำ และตรงกับ Out-of-Scope ที่ไม่ใช้ Web/GUI
- เลือกหน่วย mA/kΩ/V เพื่อให้คำนวณตรงกับค่าที่โจทย์ให้โดยไม่ต้องแปลงหน่วยในใจ
- ใช้การแก้สมการกำลังสองเชิงวิเคราะห์สำหรับ Self-Bias (เพราะสมการปิดได้) แต่ยังคงกรองรากด้วยเงื่อนไขทางฟิสิกส์ ไม่เชื่อรากแรกโดยอัตโนมัติ
- แยก Transfer กับ Self-Bias เป็นคนละโมดูลเพื่อทดสอบทีละส่วนตาม Step 5–6
