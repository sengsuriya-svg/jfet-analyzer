# JFET Analyzer (Lab 05)

โปรแกรม Python สำหรับวิเคราะห์ **N-channel JFET (DC)** แบบรายบุคคล  
ครอบคลุม: Transfer Characteristic (Shockley) + Self-Bias Q-point + Validation/Warning

## Scope
- N-channel JFET, DC only
- Transfer: `ID = IDSS * (1 - VGS/VP)^2` ในช่วง `VP <= VGS <= 0`
- Self-bias: `VG ≈ 0`, `VGS = -ID*RS`, `VDS = VDD - ID*(RD+RS)`
- Saturation check: `VDS >= VGS - VP`

> หน่วยที่ใช้ทั้งระบบ: **mA, kΩ, V** (ห้ามผสมหน่วย)

## Project Structure
```text
jfet-analyzer/
├── README.md
├── main.py
├── src/
│   ├── __init__.py
│   ├── jfet_model.py    # Shockley transfer model + curve samples
│   └── self_bias.py     # Self-bias solver + physical root/region checks
├── docs/
│   ├── ideas.md         # Before AI + AI review
│   ├── design.md        # Requirements, contract, architecture
│   └── validation.md    # Manual reference comparison (4+ cases)
└── outputs/
    └── transfer_curve.png
```

## Requirements
- Python 3.10+ (tested with Python 3.x)
- `matplotlib` (สำหรับสร้างกราฟ)

ติดตั้ง dependency:
```bash
python -m pip install matplotlib
```

## How to Run

### 1) Transfer characteristic (Step 5)
```bash
python main.py transfer --idss 8 --vp -4 --step 0.5 --out outputs/transfer_curve.png
```

### 2) Self-bias Q-point (Step 6, J4)
```bash
python main.py self-bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

### 3) Warning case (J5, VDD reduced)
```bash
python main.py self-bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

### 4) Run demo (transfer + J4 + J5)
```bash
python main.py demo --out outputs/transfer_curve.png
```

## Example Output (summary)
- Transfer: `VGS=0 V -> ID=8 mA`, `VGS=-2 V -> ID=2 mA`, `VGS=-4 V -> ID=0 mA` (cutoff boundary)
- Self-bias J4 (`VDD=15V, RD=2k, RS=1k, IDSS=8mA, VP=-4V`): `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V`, status `OK_SATURATION`
- Self-bias J5 (`VDD=6V` same others): same Q-point math but status `MODEL_NOT_APPLICABLE` because `VDS < VGS-VP`

## Notes / Model Limits
- โปรแกรมใช้สมการ Shockley เฉพาะช่วง `VP <= VGS <= 0`
- `VGS <= VP` ถือเป็น cutoff (`ID ~ 0`)
- `VGS > 0` หรือ `VP >= 0` จะถูกปฏิเสธ/แจ้งว่าอยู่นอกขอบเขตโมเดลของ Lab นี้
- ถ้าผล Q-point ไม่ผ่านเงื่อนไข Saturation จะขึ้น `WARNING/MODEL_NOT_APPLICABLE` ไม่ใช่ผลสำเร็จ

## Evidence
- Design: `docs/ideas.md`, `docs/design.md`
- Validation: `docs/validation.md`
- Plot: `outputs/transfer_curve.png`
