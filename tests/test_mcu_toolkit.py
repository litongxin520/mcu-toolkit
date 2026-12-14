import unittest

from mcu_toolkit.calc import baud_8051, timer_8051, prescaler_stm32, servo_pulse_us, adc_voltage, pwm_duty_counts
from mcu_toolkit.protocol import crc16_modbus, crc8_dallas, encode_frame, FrameDecoder
from mcu_toolkit.generators import gen_8051, gen_stm32, PERIPHERALS
from mcu_toolkit.templates import TEMPLATES
from mcu_toolkit.pins import check_conflicts, check_features

FOSC = 11_059_200


class TestCalc(unittest.TestCase):
    def test_baud_9600(self):
        r = baud_8051(FOSC, 9600)
        self.assertEqual(r.th1, 0xFD)
        self.assertAlmostEqual(r.error_percent, 0.0, places=6)

    def test_baud_4800(self):
        self.assertEqual(baud_8051(FOSC, 4800).th1, 0xFA)

    def test_baud_smod(self):
        # SMOD=1 时 19200 与 SMOD=0 时 9600 同初值
        self.assertEqual(baud_8051(FOSC, 19200, smod=1).th1, 0xFD)

    def test_timer_1ms(self):
        r = timer_8051(FOSC, 1000)
        self.assertEqual(r.counts, 922)
        self.assertEqual(r.reload_value, 0xFC66)

    def test_timer_10ms(self):
        self.assertEqual(timer_8051(FOSC, 10000).reload_value, 0xDC00)

    def test_timer_100us(self):
        r = timer_8051(FOSC, 100)
        self.assertEqual(r.counts, 92)
        self.assertEqual(r.reload_value, 0xFFA4)

    def test_timer_out_of_range(self):
        with self.assertRaises(ValueError):
            timer_8051(FOSC, 100_000)

    def test_prescaler_exact(self):
        r = prescaler_stm32(72e6, 1000)
        self.assertAlmostEqual(r.actual_hz, 1000.0, places=6)
        self.assertEqual((r.psc + 1) * (r.arr + 1), 72000)

    def test_prescaler_servo_50hz(self):
        r = prescaler_stm32(72e6, 50)
        self.assertAlmostEqual(r.error_percent, 0.0, places=6)

    def test_servo(self):
        self.assertEqual(servo_pulse_us(0), 500)
        self.assertAlmostEqual(servo_pulse_us(90), 1500)
        self.assertEqual(servo_pulse_us(180), 2500)

    def test_adc_and_pwm(self):
        self.assertAlmostEqual(adc_voltage(128), 2.5)
        self.assertEqual(pwm_duty_counts(100, 25), 25)


class TestProtocol(unittest.TestCase):
    def test_crc16_check_value(self):
        self.assertEqual(crc16_modbus(b"123456789"), 0x4B37)

    def test_crc8_dallas_ds18b20_vector(self):
        # DS18B20 暂存器示例: 温度 0x0191 等 8 字节 CRC 应为 0x70
        data = bytes([0x91, 0x01, 0x4B, 0x46, 0x7F, 0xFF, 0x0C, 0x10])
        self.assertEqual(crc8_dallas(data), 0x70)

    def test_frame_roundtrip(self):
        frame = encode_frame(0x10, bytes([1, 2, 3]))
        out = FrameDecoder().feed(frame)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].cmd, 0x10)
        self.assertEqual(out[0].payload, bytes([1, 2, 3]))

    def test_decoder_noise_and_split(self):
        frame = encode_frame(0x20, b"hello")
        dec = FrameDecoder()
        self.assertEqual(dec.feed(b"\x00\xff\xaa"), [])
        out = dec.feed(frame[:3]) + dec.feed(frame[3:])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].payload, b"hello")

    def test_decoder_rejects_bad_crc(self):
        frame = bytearray(encode_frame(0x10, b"\x01"))
        frame[-1] ^= 0xFF
        self.assertEqual(FrameDecoder().feed(bytes(frame)), [])


class TestGenerators(unittest.TestCase):
    def test_all_8051(self):
        for p in PERIPHERALS:
            code = gen_8051(p)
            self.assertIn("#include <reg52.h>", code, p)

    def test_all_stm32(self):
        for p in PERIPHERALS:
            code = gen_stm32(p)
            self.assertIn('#include "main.h"', code, p)

    def test_uart_8051_contains_th1(self):
        self.assertIn("TH1 = 0xFD", gen_8051("uart", baud=9600))

    def test_timer_8051_contains_reload(self):
        code = gen_8051("timer", period_us=1000)
        self.assertIn("TH0 = 0xFC", code)
        self.assertIn("TL0 = 0x66", code)

    def test_unknown_peripheral(self):
        with self.assertRaises(ValueError):
            gen_8051("can")


class TestTemplatesAndPins(unittest.TestCase):
    def test_templates(self):
        self.assertIn("DS18B20_ReadTemp100", TEMPLATES["ds18b20"])
        self.assertIn("DS1302_GetTime", TEMPLATES["ds1302"])
        self.assertIn("LCD_Init", TEMPLATES["lcd1602"])

    def test_pin_conflict(self):
        conflicts = check_features(["ds18b20_dq", "led"])
        self.assertEqual(conflicts, [("P1.0", ["ds18b20_dq", "led"])])

    def test_pin_no_conflict(self):
        self.assertEqual(check_features(["uart_tx", "uart_rx", "lcd_rs", "lcd_en"]), [])

    def test_custom_assignments(self):
        self.assertEqual(check_conflicts({"a": "P1.0", "b": "P1.1"}), [])
        self.assertEqual(len(check_conflicts({"a": "P1.0", "b": "p1.0"})), 1)


if __name__ == "__main__":
    unittest.main()
