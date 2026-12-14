"""DS18B20 / DS1302 / LCD1602 驱动模板 (Keil C51)。"""

DS18B20 = r"""/* DS18B20 单总线温度传感器驱动 (Keil C51)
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
"""

DS1302 = r"""/* DS1302 实时时钟驱动 (Keil C51)
 * RST=P1^0 SCLK=P1^1 IO=P1^2。命令字 = 0x80|(寄存器<<1)|读/写。
 * 注意 CR2032 备份电池时涓流充电寄存器保持 0x00, 切勿开启充电。
 */
#include <reg52.h>
sbit DS_RST  = P1^0;
sbit DS_SCLK = P1^1;
sbit DS_IO   = P1^2;

static unsigned char BCD2Dec(unsigned char bcd) { return (bcd >> 4) * 10 + (bcd & 0x0F); }
static unsigned char Dec2BCD(unsigned char dec) { return ((dec / 10) << 4) | (dec % 10); }

static void WriteByte(unsigned char dat) {
    unsigned char i;
    for (i = 0; i < 8; i++) {
        DS_IO = dat & 1;
        DS_SCLK = 1; DS_SCLK = 0;
        dat >>= 1;
    }
}

static unsigned char ReadByte(void) {      /* 先采样再给时钟 */
    unsigned char i, dat = 0;
    for (i = 0; i < 8; i++) {
        dat >>= 1;
        if (DS_IO) dat |= 0x80;
        DS_SCLK = 1; DS_SCLK = 0;
    }
    return dat;
}

void DS1302_WriteReg(unsigned char reg, unsigned char dat) {
    DS_RST = 0; DS_SCLK = 0; DS_RST = 1;
    WriteByte(0x80 | (reg << 1));
    WriteByte(dat);
    DS_RST = 0;
}

unsigned char DS1302_ReadReg(unsigned char reg) {
    unsigned char v;
    DS_RST = 0; DS_SCLK = 0; DS_RST = 1;
    WriteByte(0x81 | (reg << 1));
    v = ReadByte();
    DS_RST = 0;
    return v;
}

typedef struct { unsigned char year, month, day, hour, min, sec, weekday; } DateTime;

void DS1302_SetTime(DateTime *t) {
    DS1302_WriteReg(7, 0x00);              /* 关闭写保护 */
    DS1302_WriteReg(0, Dec2BCD(t->sec) & 0x7F);  /* 清 CH 位启动振荡 */
    DS1302_WriteReg(1, Dec2BCD(t->min));
    DS1302_WriteReg(2, Dec2BCD(t->hour));  /* 24小时制 */
    DS1302_WriteReg(3, Dec2BCD(t->day));
    DS1302_WriteReg(4, Dec2BCD(t->month));
    DS1302_WriteReg(5, t->weekday);
    DS1302_WriteReg(6, Dec2BCD(t->year));
    DS1302_WriteReg(7, 0x80);              /* 开启写保护 */
}

void DS1302_GetTime(DateTime *t) {
    t->sec     = BCD2Dec(DS1302_ReadReg(0) & 0x7F);
    t->min     = BCD2Dec(DS1302_ReadReg(1));
    t->hour    = BCD2Dec(DS1302_ReadReg(2) & 0x3F);
    t->day     = BCD2Dec(DS1302_ReadReg(3));
    t->month   = BCD2Dec(DS1302_ReadReg(4));
    t->weekday = DS1302_ReadReg(5);
    t->year    = BCD2Dec(DS1302_ReadReg(6));
}
"""

LCD1602 = r"""/* LCD1602 并口驱动 (Keil C51)
 * 数据口 P0 (需上拉排阻), RS=P2^0 RW=P2^1 EN=P2^2。8位模式。
 */
#include <reg52.h>
sbit LCD_RS = P2^0;
sbit LCD_RW = P2^1;
sbit LCD_EN = P2^2;
#define LCD_DATA P0

static void Delay_ms(unsigned int ms) {
    unsigned int i, j;
    for (i = 0; i < ms; i++)
        for (j = 0; j < 114; j++);
}

static void LCD_WriteCmd(unsigned char cmd) {
    LCD_RS = 0; LCD_RW = 0;
    LCD_DATA = cmd;
    LCD_EN = 1; LCD_EN = 0;
    Delay_ms(2);
}

static void LCD_WriteData(unsigned char dat) {
    LCD_RS = 1; LCD_RW = 0;
    LCD_DATA = dat;
    LCD_EN = 1; LCD_EN = 0;
    Delay_ms(2);
}

void LCD_Init(void) {
    Delay_ms(40);                          /* 上电等待 */
    LCD_WriteCmd(0x38);                    /* 8位, 2行, 5x7 */
    LCD_WriteCmd(0x0C);                    /* 显示开, 光标关 */
    LCD_WriteCmd(0x06);                    /* 地址自动加1 */
    LCD_WriteCmd(0x01);                    /* 清屏 */
    Delay_ms(2);
}

void LCD_SetCursor(unsigned char row, unsigned char col) {
    LCD_WriteCmd(0x80 | (row ? 0x40 : 0x00) | col);
}

void LCD_Print(char *s) {
    while (*s) LCD_WriteData(*s++);
}

void LCD_PrintNum(unsigned int num, unsigned char digits) {
    unsigned char buf[6], i = 0;
    if (num == 0) buf[i++] = '0';
    while (num) { buf[i++] = '0' + num % 10; num /= 10; }
    while (i < digits) buf[i++] = '0';
    while (i) LCD_WriteData(buf[--i]);
}
"""

TEMPLATES = {"ds18b20": DS18B20, "ds1302": DS1302, "lcd1602": LCD1602}
