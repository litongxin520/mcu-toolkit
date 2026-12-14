"""串口协议帧编解码: 帧头 0xAA 0x55 + 长度 + 命令 + 数据 + CRC16(Modbus)。"""
from dataclasses import dataclass

HEADER = bytes([0xAA, 0x55])


def crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


def crc8_dallas(data: bytes) -> int:
    """Dallas/Maxim CRC8 (x^8+x^5+x^4+1, 反射), DS18B20 使用。"""
    crc = 0
    for b in data:
        for _ in range(8):
            mix = (crc ^ b) & 1
            crc >>= 1
            if mix:
                crc ^= 0x8C
            b >>= 1
    return crc


@dataclass
class Frame:
    cmd: int
    payload: bytes


def encode_frame(cmd: int, payload: bytes = b"") -> bytes:
    if not 0 <= cmd <= 0xFF:
        raise ValueError("cmd must be a byte")
    if len(payload) > 250:
        raise ValueError("payload too long (max 250)")
    body = bytes([len(payload) + 1, cmd]) + payload
    crc = crc16_modbus(body)
    return HEADER + body + bytes([crc & 0xFF, crc >> 8])


class FrameDecoder:
    """流式解码器, 自动同步帧头、校验 CRC, 坏帧丢弃。"""

    def __init__(self):
        self._buf = bytearray()

    def feed(self, data: bytes) -> list:
        self._buf += data
        frames = []
        while True:
            idx = self._buf.find(HEADER)
            if idx < 0:
                self._buf = self._buf[-1:] if self._buf.endswith(b"\xaa") else bytearray()
                break
            if idx > 0:
                del self._buf[:idx]
            if len(self._buf) < 4:
                break
            length = self._buf[2]
            total = 2 + 1 + length + 2
            if len(self._buf) < total:
                break
            body = bytes(self._buf[2:2 + 1 + length])
            crc_rx = self._buf[total - 2] | (self._buf[total - 1] << 8)
            if crc16_modbus(body) == crc_rx and length >= 1:
                frames.append(Frame(cmd=body[1], payload=body[2:]))
                del self._buf[:total]
            else:
                del self._buf[:2]  # 丢弃假帧头, 重新同步
        return frames
