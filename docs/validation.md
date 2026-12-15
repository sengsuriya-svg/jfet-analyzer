# Lab 05 — Validation (JFET Analyzer)

## วิธีตรวจ
- รันโปรแกรมจริงด้วยคำสั่งใน `README.md` / ด้านล่าง
- คำนวณอ้างอิงด้วยสมการมือ (แสดงการแทนค่า)
- เทียบ `Expected` vs `Observed` แล้วระบุ `PASS/FAIL`
- กรณีที่โมเดลไม่ครอบคลุมต้องแสดง Warning/Invalid (ไม่ใช่ผลสำเร็จ)

## คำสั่งที่ใช้รันจริง
```bash
python main.py demo --out outputs/transfer_curve.png
python main.py self-bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
python main.py self-bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

## Manual Reference Calculations

### Transfer (J3) — Shockley equation
กำหนด `IDSS = 8 mA`, `VP = -4 V`, `VGS = -2 V` (อยู่ในช่วง `VP <= VGS <= 0`)

สูตร: `ID = IDSS * (1 - VGS/VP)^2`

แทนค่า:
- `VGS/VP = (-2) / (-4) = 0.5`
- `1 - VGS/VP = 1 - 0.5 = 0.5`
- `(0.5)^2 = 0.25`
- `ID = 8 * 0.25 = 2 mA`

ผลอ้างอิง: `ID = 2 mA`

### Self-Bias (J4) — เลือก Physical Root
กำหนด `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V`, `VG≈0`

สมการ:
- `VGS = -ID*RS`
- `ID = IDSS * (1 - VGS/VP)^2`
- `VDS = VDD - ID*(RD+RS)`

แทน `VGS = -ID*RS = -ID*1 = -ID` (หน่วย mA*kΩ = V):
- `ID = 8 * (1 - (-ID)/(-4))^2 = 8 * (1 - ID/4)^2`
- `1 - ID/4)^2 = 1 - ID/2 + ID^2/16`
- `ID = 8 - 4*ID + ID^2/2`
- คูณ 2 ทั้งสมการ: `2*ID = 16 - 8*ID + ID^2`
- จัดรูป: `ID^2 - 10*ID + 16 = 0`
- แยกตัวประกอบ: `(ID - 2)(ID - 8) = 0`
- รากคณิตศาสตร์: `ID = 2 mA` หรือ `ID = 8 mA`

ตรวจ Physical Root:
- ถ้า `ID=8 mA` => `VGS = -8 V` ซึ่งน้อยกว่า `VP (-4 V)` (อยู่นอกช่วง `VP <= VGS <= 0`) **ไม่ใช่ Physical Root**
- ถ้า `ID=2 mA` => `VGS = -2 V` ซึ่งอยู่ในช่วง `-4 <= -2 <= 0` **เป็น Physical Root**

คำนวณต่อที่รากที่ถูกต้อง:
- `VGSQ = -2 V`
- `VDSQ = VDD - IDQ*(RD+RS) = 15 - 2*(2+1) = 15 - 6 = 9 V`
- เงื่อนไข Saturation (N-channel): `VDS >= VGS - VP`
- `VGS - VP = -2 - (-4) = 2 V`
- ตรวจ: `9 V >= 2 V` => ผ่าน (Saturation)

ผลอ้างอิง: `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V`, status ควรเป็น OK/valid saturation

## Test Cases (Observed from actual run)

| Case | Input / Condition | Expected | Observed (from program) | PASS/FAIL |
|---|---|---|---|---|
| J1 | `IDSS=8 mA, VP=-4 V, VGS=0 V` | `ID = IDSS = 8 mA` | `ID=8.0 mA`, status `OK` | PASS |
| J2 | `IDSS=8 mA, VP=-4 V, VGS=-4 V (=VP)` | Cutoff boundary, `ID ~ 0 mA` | `ID=0.0 mA`, status `CUTOFF` | PASS |
| J3 | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID = 2 mA` (Shockley) | `ID=2.0 mA`, status `OK` | PASS |
| J4 | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | Physical Q-point: `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V`, ผ่าน Saturation (`9 >= 2`) | `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, VDS(min)=2 V`, status `OK_SATURATION`; roots: `8mA/-8V` (ไม่ physical), `2mA/-2V` (physical) | PASS |
| J5 | Same as J4 but `VDD=6 V` | คำนวณ Q-point ได้แต่ต้อง Warning เพราะ `VDS = 0 V < 2 V` (ไม่เข้า Saturation) | `IDQ=2 mA, VGSQ=-2 V, VDSQ=0 V, VDS(min)=2 V`, status `MODEL_NOT_APPLICABLE`, message แจ้งว่า Shockley saturation model ไม่เชื่อถือได้ | PASS |
| J6 | Invalid input: `VGS=+1 V` และ `VP=+4 V` | ต้อง reject/แจ้งขอบเขตโมเดล ไม่คำนวณต่อแบบผิดเงื่อนไข | `VGS=+1 V -> OUT_OF_MODEL_SCOPE` ("outside this lab scope"); `VP=+4 V -> ValueError: VP ... must be < 0 V ...` | PASS |

## สรุปผล
- Transfer model ให้ผลตรงกับสมการ Shockley ในกรณี J1/J3 และจัดการ cutoff ใน J2
- Self-bias solver เลือกรากที่ถูกต้อง (J4) โดยตัดราก `ID=8mA, VGS=-8V` ที่อยู่นอกช่วงทางฟิสิกส์
- กรณี VDD ต่ำ (J5) โปรแกรมไม่รายงานว่าเป็น Q-point ที่เชื่อถือได้ แต่แสดง `MODEL_NOT_APPLICABLE` พร้อมเหตุผล
- กรณี Input ผิด/นอกขอบเขต (J6) โปรแกรมแจ้งข้อผิดพลาด/ขอบเขตโมเดลอย่างชัดเจน
