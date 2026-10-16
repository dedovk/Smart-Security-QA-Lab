### MongoDB: відновлення після недоступності — 2026-10-13

Передумови: FastAPI і MongoDB запущені.
Створено Recovery Sensor, battery=75; увімкнено armed=true.

Кроки та результати:

1. Зупинити MongoDB.
2. GET пристрою → 503, Database temporarily unavailable.
3. Запустити MongoDB.
4. GET пристрою → 200; id, battery та armed збережені.
5. DELETE пристрою → 204.

Результат: Passed.
