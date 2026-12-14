"""引脚分配冲突检查。"""
from collections import defaultdict

# 常见功能占用的默认引脚 (51 通用板)
DEFAULT_ASSIGNMENTS = {
    "uart_tx": "P3.1", "uart_rx": "P3.0",
    "int0": "P3.2", "int1": "P3.3",
    "timer0": "P3.4", "timer1": "P3.5",
    "wr": "P3.6", "rd": "P3.7",
    "lcd_data": "P0", "lcd_rs": "P2.0", "lcd_rw": "P2.1", "lcd_en": "P2.2",
    "ds18b20_dq": "P1.0",
    "ds1302_rst": "P1.0", "ds1302_sclk": "P1.1", "ds1302_io": "P1.2",
    "i2c_scl": "P1.0", "i2c_sda": "P1.1",
    "spi_sck": "P1.0", "spi_mosi": "P1.1", "spi_miso": "P1.2", "spi_cs": "P1.3",
    "led": "P1.0", "pwm_out": "P1.0", "servo": "P1.0",
}

# 可共享总线的功能组 (同组共用引脚不算冲突)
SHARED_GROUPS = [
    {"i2c_scl", "i2c_sda"},
]


def check_conflicts(assignments: dict) -> list:
    """assignments: {功能名: 引脚}; 返回冲突列表 [(引脚, [功能...]), ...]。"""
    by_pin = defaultdict(list)
    for func, pin in assignments.items():
        by_pin[pin.strip().upper()].append(func)
    conflicts = []
    for pin, funcs in sorted(by_pin.items()):
        if len(funcs) > 1:
            if any(set(funcs) <= group for group in SHARED_GROUPS):
                continue
            conflicts.append((pin, sorted(funcs)))
    return conflicts


def check_features(features: list) -> list:
    """按默认引脚表检查一组功能是否冲突。"""
    unknown = [f for f in features if f not in DEFAULT_ASSIGNMENTS]
    if unknown:
        raise ValueError(f"unknown features {unknown}, known: {sorted(DEFAULT_ASSIGNMENTS)}")
    return check_conflicts({f: DEFAULT_ASSIGNMENTS[f] for f in features})
