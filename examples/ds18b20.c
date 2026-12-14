/* DS18B20 单总线温度传感器驱动 (Keil C51)
 * DQ 接 P1^0, 需 4.7k 上拉电阻。12位分辨率, 转换最长 750ms。
 * 温度原始值单位 1/16 度, 例 0x0191=401 -> 25.06C。
 */
#include <reg52.h>
#include <intrins.h>
sbit DQ = P1^0;

static void Delay_us(unsigned int us) {   /* 粗略延时, 约 10us/单位 */
    while (us--) { _nop_(); _nop_(); _nop_(); _nop_(); }
}

unsigned char DS18B20_Reset(void) {        /* 返回1=有器件应答 */
    unsigned char presence;
    DQ = 0; Delay_us(60);                  /* 拉低 >=480us */
    DQ = 1; Delay_us(6);
    presence = !DQ;
    Delay_us(50);
    return presence;
}

static void WriteBit(unsigned char bit_) {
    DQ = 0;
    if (bit_) { _nop_(); DQ = 1; Delay_us(9); }
    else { Delay_us(10); DQ = 1; Delay_us(1); }
}

static unsigned char ReadBit(void) {
    unsigned char b;
    DQ = 0; _nop_(); _nop_();
    DQ = 1;
    _nop_(); _nop_(); _nop_(); _nop_();
    _nop_(); _nop_(); _nop_(); _nop_();    /* 约13us处采样 */
    b = DQ;
    Delay_us(8);
    return b;
}

static void WriteByte(unsigned char dat) {
    unsigned char i;
    for (i = 0; i < 8; i++) { WriteBit(dat & 1); dat >>= 1; }
}

static unsigned char ReadByte(void) {
    unsigned char i, dat = 0;
    for (i = 0; i < 8; i++) { dat >>= 1; if (ReadBit()) dat |= 0x80; }
    return dat;
}

/* 返回温度*100 (如2506=25.06C), 无传感器返回 -32768 */
int DS18B20_ReadTemp100(void) {
    unsigned char lo, hi;
    int raw;
    if (!DS18B20_Reset()) return -32768;
    WriteByte(0xCC);                       /* Skip ROM (单器件) */
    WriteByte(0x44);                       /* 启动转换 */
    /* 等待转换完成: 读时隙返回1表示完成, 超时约1.2s */
    { unsigned int t = 0; while (!ReadBit() && ++t < 120000); }
    if (!DS18B20_Reset()) return -32768;
    WriteByte(0xCC);
    WriteByte(0xBE);                       /* 读暂存器 */
    lo = ReadByte(); hi = ReadByte();
    raw = (int)((hi << 8) | lo);
    return (int)(((long)raw * 625 + (raw >= 0 ? 50 : -50)) / 100);
}
