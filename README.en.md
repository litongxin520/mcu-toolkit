# mcu-toolkit

[中文](README.md) | [English](README.en.md)

[![CI](https://github.com/litongxin520/mcu-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/litongxin520/mcu-toolkit/actions/workflows/ci.yml) [![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![GitHub stars](https://img.shields.io/github/stars/litongxin520/mcu-toolkit?style=social)](https://github.com/litongxin520/mcu-toolkit/stargazers)

![mcu-toolkit CLI demo](docs/demo.png)

A Python CLI + C code library for 8051 (STC89C52) and STM32 (F103) learning: generate peripheral driver code, compute timer/baud parameters, encode/decode serial protocol frames, and check pin conflicts — one command each. Zero third-party dependencies, Python ≥ 3.9.

## Features

- **Driver code generators**: GPIO / timer / UART / PWM / ADC / I2C / SPI for both Keil C51 and STM32 HAL, with initial values auto-computed and error-annotated
- **Device driver templates**: DS18B20 one-wire temperature, DS1302 RTC, LCD1602 parallel display
- **Parameter calculators**: 8051 baud rate (TH1), timer reload values, STM32 PSC/ARR, servo pulse width, ADC voltage conversion
- **Serial protocol**: `AA 55 + len + cmd + data + CRC16-Modbus` framing with streaming resync and bad-frame rejection; CRC8-Dallas included
- **Pin conflict checker**: validates function assignments against a generic 51-board pin map

## Quick Start

```bash
git clone https://github.com/litongxin520/mcu-toolkit.git
cd mcu-toolkit
pip install -e .        # or run as: python -m mcu_toolkit
python -m mcu_toolkit gen 8051 uart --baud 9600
python -m mcu_toolkit gen stm32 pwm --freq 50
python -m mcu_toolkit baud --baud 9600
python -m unittest discover -s tests -v
```

## Architecture

```
mcu_toolkit/
├── calc.py        # baud / timer / PSC-ARR / servo / ADC calculators
├── generators.py  # 8051 (Keil C51) & STM32 (HAL) driver generators
├── templates.py   # DS18B20 / DS1302 / LCD1602 driver templates
├── protocol.py    # AA55 framing + CRC16-Modbus + CRC8-Dallas
├── pins.py        # pin conflict checking
└── cli.py         # gen/template/baud/timer/prescaler/servo/pins/frame/crc
```

## Examples

```bash
$ python -m mcu_toolkit baud --baud 9600
  TH1=TL1=0xFD  actual=9600.0bps  error=+0.000%
$ python -m mcu_toolkit timer --period-us 1000
  counts=922  reload=0xFC66  actual period=1000.43us
$ python -m mcu_toolkit frame --cmd 0x10 --data "01 02 FF"
```

Generated C samples live in [`examples/`](examples/) (`uart_8051.c`, `pwm_stm32.c`, `ds18b20.c`).

## Contributing

Issues and PRs are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
