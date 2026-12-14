# mcu-toolkit 单片机开发工具箱

[中文](README.md) | [English](README.en.md)

[![CI](https://github.com/litongxin520/mcu-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/litongxin520/mcu-toolkit/actions/workflows/ci.yml) [![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![GitHub stars](https://img.shields.io/github/stars/litongxin520/mcu-toolkit?style=social)](https://github.com/litongxin520/mcu-toolkit/stargazers)

![mcu-toolkit CLI demo](docs/demo.png)


面向 51（STC89C52 等）与 STM32（F103 等）学习的 Python CLI + C 代码库：一条命令生成外设驱动代码、算定时器/波特率参数、编解码串口协议帧、检查引脚冲突。零第三方依赖，Python ≥ 3.9。

## 功能

- **驱动代码生成器**：GPIO / 定时器 / UART / PWM / ADC / I2C / SPI，分别生成 Keil C51 与 STM32 HAL 风格 C 代码，参数（波特率、周期、频率）自动算好初值并注释误差
- **器件驱动模板**：DS18B20 单总线温度、DS1302 实时时钟、LCD1602 并口显示
- **参数计算器**：8051 波特率（TH1）、定时器重装值、STM32 定时器 PSC/ARR、舵机脉宽、ADC 电压换算
- **串口协议**：`AA 55 + 长度 + 命令 + 数据 + CRC16-Modbus` 帧编解码，流式解码自动同步帧头、丢弃坏帧；附 CRC8-Dallas（DS18B20 校验）
- **引脚冲突检查**：按通用 51 板默认引脚表检查一组功能是否抢同一引脚

## 安装

```bash
git clone https://github.com/litongxin520/mcu-toolkit.git
cd mcu-toolkit
pip install -e .        # 或直接用 python -m mcu_toolkit 运行，无需安装
```

## 运行示例

```bash
# 生成 51 串口驱动（9600bps，自动算 TH1=0xFD）
python -m mcu_toolkit gen 8051 uart --baud 9600 -o uart.c

# 生成 STM32 PWM 驱动（50Hz 舵机）
python -m mcu_toolkit gen stm32 pwm --freq 50

# 输出 DS18B20 驱动模板
python -m mcu_toolkit template ds18b20 -o ds18b20.c

# 参数计算
python -m mcu_toolkit baud --baud 9600
# TH1=TL1=0xFD  实际波特率=9600.0bps  误差=+0.000%

python -m mcu_toolkit timer --period-us 1000
# counts=922  重装值=0xFC66 (TH=0xFC TL=0x66)  实际周期=1000.43us  误差=+0.043%

python -m mcu_toolkit prescaler --freq 50
# PSC=23  ARR=59999  实际频率=50.000Hz  误差=+0.0000%

python -m mcu_toolkit servo 90
# 90 度 -> 脉宽 1500us (周期20ms)

# 串口协议帧
python -m mcu_toolkit frame --cmd 0x10 --data "01 02 FF"
# AA 55 04 10 01 02 FF C1 E0

python -m mcu_toolkit crc "91 01 4B 46 7F FF 0C 10"
# CRC16-Modbus = 0x3733
# CRC8-Dallas  = 0x70

# 引脚冲突检查
python -m mcu_toolkit pins ds18b20_dq led
# 冲突: P1.0 被 ds18b20_dq, led 同时占用
```

也可以当库用：

```python
from mcu_toolkit import baud_8051, timer_8051, encode_frame, FrameDecoder

print(baud_8051(11_059_200, 9600).th1)        # 253 (0xFD)
print(hex(timer_8051(11_059_200, 1000).reload_value))  # 0xfc66
frame = encode_frame(0x10, b"\x01\x02")
print(FrameDecoder().feed(frame))             # [Frame(cmd=16, payload=b'\x01\x02')]
```

## 目录结构

```
mcu_toolkit/
  calc.py        参数计算器（波特率/定时器/分频/舵机/ADC）
  generators.py  8051 与 STM32 外设驱动代码生成器
  templates.py   DS18B20 / DS1302 / LCD1602 驱动模板
  protocol.py    串口帧编解码 + CRC16/CRC8
  pins.py        引脚冲突检查
  cli.py         命令行入口
tests/           unittest 测试（25 个，含 CRC 标准向量与经典初值验证）
examples/        生成的示例 C 代码
```

## 测试

```bash
python -m unittest discover -s tests -v
```

## 说明

- 生成的 C 代码按通用开发板接线，引脚以自己板子的丝印和原理图为准；上板前请在 Keil/STM32CubeIDE 中编译到 0 Error(s)。
- 51 延时函数为粗略延时，精确时序请用定时器；DS18B20 采样时序已按数据手册留裕量。
- DS1302 使用 CR2032 备份电池时切勿开启涓流充电。

## License

MIT
