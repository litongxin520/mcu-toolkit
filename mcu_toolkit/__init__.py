"""mcu-toolkit: 单片机开发工具箱。"""
from .calc import baud_8051, timer_8051, prescaler_stm32, servo_pulse_us, adc_voltage
from .protocol import crc16_modbus, crc8_dallas, encode_frame, FrameDecoder, Frame
from .generators import gen_8051, gen_stm32, PERIPHERALS
from .templates import TEMPLATES
from .pins import check_conflicts, check_features

__version__ = "1.0.0"
__all__ = ["baud_8051", "timer_8051", "prescaler_stm32", "servo_pulse_us", "adc_voltage",
           "crc16_modbus", "crc8_dallas", "encode_frame", "FrameDecoder", "Frame",
           "gen_8051", "gen_stm32", "PERIPHERALS", "TEMPLATES",
           "check_conflicts", "check_features", "__version__"]
