"""mcu-toolkit 命令行入口。"""
import argparse
import sys

from .calc import baud_8051, timer_8051, prescaler_stm32, servo_pulse_us
from .generators import gen_8051, gen_stm32, PERIPHERALS
from .templates import TEMPLATES
from .pins import check_features, DEFAULT_ASSIGNMENTS
from .protocol import encode_frame, FrameDecoder, crc16_modbus, crc8_dallas


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="mcu-toolkit", description="单片机开发工具箱: 代码生成 / 参数计算 / 协议 / 引脚检查")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("gen", help="生成外设驱动代码")
    p.add_argument("platform", choices=["8051", "stm32"])
    p.add_argument("peripheral", choices=list(PERIPHERALS))
    p.add_argument("--fosc", type=float, default=11.0592, help="晶振 MHz (8051)")
    p.add_argument("--baud", type=int, default=9600)
    p.add_argument("--period-us", type=float, default=1000)
    p.add_argument("--freq", type=float, default=1000, help="目标频率 Hz (STM32 定时器/PWM)")
    p.add_argument("-o", "--output", help="输出文件, 缺省打印到终端")

    p = sub.add_parser("template", help="输出器件驱动模板")
    p.add_argument("name", choices=sorted(TEMPLATES))
    p.add_argument("-o", "--output")

    p = sub.add_parser("baud", help="8051 波特率计算")
    p.add_argument("--fosc", type=float, default=11.0592)
    p.add_argument("--baud", type=int, default=9600)
    p.add_argument("--smod", type=int, default=0, choices=[0, 1])

    p = sub.add_parser("timer", help="8051 定时器初值计算")
    p.add_argument("--fosc", type=float, default=11.0592)
    p.add_argument("--period-us", type=float, default=1000)

    p = sub.add_parser("prescaler", help="STM32 定时器 PSC/ARR 计算")
    p.add_argument("--clk", type=float, default=72e6)
    p.add_argument("--freq", type=float, default=1000)

    p = sub.add_parser("servo", help="舵机角度转脉宽")
    p.add_argument("angle", type=float)

    p = sub.add_parser("pins", help="引脚冲突检查 (按默认引脚表)")
    p.add_argument("features", nargs="+", help=f"可选: {', '.join(sorted(DEFAULT_ASSIGNMENTS))}")

    p = sub.add_parser("frame", help="串口协议帧编码")
    p.add_argument("--cmd", dest="frame_cmd", type=lambda x: int(x, 0), required=True)
    p.add_argument("--data", default="", help="十六进制数据, 如 01 02 FF")

    p = sub.add_parser("crc", help="CRC16-Modbus / CRC8-Dallas 计算")
    p.add_argument("hex", help="十六进制字节串, 如 91 01 4B")

    args = parser.parse_args(argv)

    if args.cmd == "gen":
        if args.platform == "8051":
            code = gen_8051(args.peripheral, fosc_hz=args.fosc * 1e6,
                            baud=args.baud, period_us=args.period_us)
        else:
            code = gen_stm32(args.peripheral, baud=args.baud, freq_hz=args.freq)
        _emit(code, args.output)
    elif args.cmd == "template":
        _emit(TEMPLATES[args.name], args.output)
    elif args.cmd == "baud":
        r = baud_8051(args.fosc * 1e6, args.baud, args.smod)
        print(f"TH1=TL1=0x{r.th1:02X}  实际波特率={r.actual_baud:.1f}bps  误差={r.error_percent:+.3f}%")
    elif args.cmd == "timer":
        r = timer_8051(args.fosc * 1e6, args.period_us)
        print(f"counts={r.counts}  重装值=0x{r.reload_value:04X} (TH=0x{r.th:02X} TL=0x{r.tl:02X})  "
              f"实际周期={r.actual_us:.2f}us  误差={r.error_percent:+.3f}%")
    elif args.cmd == "prescaler":
        r = prescaler_stm32(args.clk, args.freq)
        print(f"PSC={r.psc}  ARR={r.arr}  实际频率={r.actual_hz:.3f}Hz  误差={r.error_percent:+.4f}%")
    elif args.cmd == "servo":
        print(f"{args.angle:g} 度 -> 脉宽 {servo_pulse_us(args.angle):.0f}us (周期20ms)")
    elif args.cmd == "pins":
        conflicts = check_features(args.features)
        if not conflicts:
            print("无引脚冲突")
        else:
            for pin, funcs in conflicts:
                print(f"冲突: {pin} 被 {', '.join(funcs)} 同时占用")
            return 1
    elif args.cmd == "frame":
        payload = bytes(int(x, 16) for x in args.data.split()) if args.data else b""
        frame = encode_frame(args.frame_cmd, payload)
        print(" ".join(f"{b:02X}" for b in frame))
        decoded = FrameDecoder().feed(frame)
        print(f"自检解码: cmd=0x{decoded[0].cmd:02X} payload={decoded[0].payload.hex(' ').upper()}")
    elif args.cmd == "crc":
        data = bytes(int(x, 16) for x in args.hex.split())
        print(f"CRC16-Modbus = 0x{crc16_modbus(data):04X}")
        print(f"CRC8-Dallas  = 0x{crc8_dallas(data):02X}")
    return 0


def _emit(text: str, output):
    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"已写入 {output} ({len(text)} 字符)")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    raise SystemExit(main())
