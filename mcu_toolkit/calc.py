"""波特率 / 定时器初值 / 分频计算器。"""
from dataclasses import dataclass


@dataclass
class BaudResult:
    th1: int
    actual_baud: float
    error_percent: float
    smod: int


def baud_8051(fosc_hz: float, baud: int, smod: int = 0) -> BaudResult:
    """8051 定时器1方式2波特率: baud = 2^SMOD/32 * fosc/(12*(256-TH1))。"""
    if fosc_hz <= 0 or baud <= 0:
        raise ValueError("fosc and baud must be positive")
    divisor = round((2 ** smod) * fosc_hz / (32 * 12 * baud))
    if not 1 <= divisor <= 256:
        raise ValueError(f"baud {baud} unreachable at fosc={fosc_hz}")
    th1 = 256 - divisor
    actual = (2 ** smod) * fosc_hz / (32 * 12 * divisor)
    return BaudResult(th1=th1, actual_baud=actual,
                      error_percent=(actual - baud) / baud * 100, smod=smod)


@dataclass
class TimerResult:
    counts: int
    reload_value: int
    th: int
    tl: int
    actual_us: float
    error_percent: float


def timer_8051(fosc_hz: float, period_us: float, bits: int = 16) -> TimerResult:
    """8051 定时器方式1(16位)初值: counts = period / (12/fosc)。"""
    if bits not in (13, 16):
        raise ValueError("bits must be 13 or 16")
    machine_cycle_us = 12 / fosc_hz * 1e6
    counts = round(period_us / machine_cycle_us)
    max_counts = 2 ** bits
    if not 1 <= counts <= max_counts:
        raise ValueError(f"period {period_us}us out of range for {bits}-bit timer")
    reload_value = max_counts - counts
    actual = counts * machine_cycle_us
    return TimerResult(counts=counts, reload_value=reload_value,
                       th=(reload_value >> 8) & 0xFF, tl=reload_value & 0xFF,
                       actual_us=actual,
                       error_percent=(actual - period_us) / period_us * 100)


@dataclass
class PrescalerResult:
    psc: int
    arr: int
    actual_hz: float
    error_percent: float


def prescaler_stm32(timer_clk_hz: float, target_hz: float) -> PrescalerResult:
    """STM32 定时器 PSC/ARR 求解: f = clk/((PSC+1)*(ARR+1)), 16位寄存器。"""
    if timer_clk_hz <= 0 or target_hz <= 0:
        raise ValueError("frequencies must be positive")
    total = timer_clk_hz / target_hz
    best = None
    for psc_plus in range(1, 65537):
        arr_plus = round(total / psc_plus)
        if arr_plus < 1:
            break
        if arr_plus > 65536:
            continue
        actual = timer_clk_hz / (psc_plus * arr_plus)
        err = abs(actual - target_hz) / target_hz
        # 误差相同时优先 ARR 更大(分辨率更高)
        if best is None or err < best[0] - 1e-12 or (abs(err - best[0]) <= 1e-12 and arr_plus > best[2]):
            best = (err, psc_plus - 1, arr_plus - 1, actual)
        if err == 0 and arr_plus <= 65536 and psc_plus > total / 100:
            pass
    if best is None:
        raise ValueError(f"target {target_hz}Hz unreachable")
    err, psc, arr, actual = best
    return PrescalerResult(psc=psc, arr=arr, actual_hz=actual,
                           error_percent=(actual - target_hz) / target_hz * 100)


def pwm_duty_counts(period_counts: int, duty_percent: float) -> int:
    if not 0 <= duty_percent <= 100:
        raise ValueError("duty must be 0..100")
    return round(period_counts * duty_percent / 100)


def adc_voltage(code: int, bits: int = 8, vref: float = 5.0) -> float:
    if not 0 <= code < 2 ** bits:
        raise ValueError("code out of range")
    return code * vref / (2 ** bits)


def servo_pulse_us(angle_deg: float) -> float:
    """SG90 舵机: 0~180 度对应 500~2500us。"""
    if not 0 <= angle_deg <= 180:
        raise ValueError("angle must be 0..180")
    return 500 + angle_deg * 2000 / 180
