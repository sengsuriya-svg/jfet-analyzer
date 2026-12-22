# FET Bias & Q-Point Analyzer (Lab 06)

ต่อยอดจากโปรเจกต์ `jfet-analyzer` (Lab 05) เพื่อรองรับ **N-channel JFET, d-MOSFET, e-MOSFET** และวงจรไบอัสทั้ง 9 กรณี (**EE01–EE09**) พร้อม Web UI แสดงกราฟจุดตัด Transfer × Bias Line และ DC Drain Load Line

## วิธีรัน Web UI
```bash
python main.py serve
```
จากนั้นเปิดเบราว์เซอร์ไปที่ `http://127.0.0.1:8000`

## วิธีรันผ่าน CLI
```bash
python main.py lab06 --case EE02
python main.py lab06 --case EE07
python main.py lab06 --case EE09
```

## โครงสร้างไฟล์
- `src/fet_engine.py` — สมการอุปกรณ์, ตัวแก้จุด Q, การตรวจ Region/Cutoff, และข้อมูลกราฟ
- `web/index.html` — หน้า Web UI เลือก EE01–EE09 และปรับค่าพารามิเตอร์
- `server.py` — Local HTTP server (`/api/presets`, `/api/solve`)
- `main.py` — CLI entry point
