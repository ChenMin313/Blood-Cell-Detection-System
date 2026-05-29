#include "rgb.h"

// T_D       dato       clko
void f_0_TTL(void)
{
  // T_D=dato=clko=1;
  // T_D=dato=clko=0;
  HAL_GPIO_WritePin(RGB_LED_GPIO_Port, RGB_LED_Pin, GPIO_PIN_SET);
  HAL_GPIO_WritePin(RGB_LED_GPIO_Port, RGB_LED_Pin, GPIO_PIN_RESET);

  __nop();
  __nop();
}
void f_1_TTL(void)
{
  // T_D=dato=clko=1;
  HAL_GPIO_WritePin(RGB_LED_GPIO_Port, RGB_LED_Pin, GPIO_PIN_SET);
  __nop();
  __nop();
  __nop();
  __nop();
  __nop();
  __nop();
  __nop();
  __nop();
  __nop();
  __nop();
  // T_D=dato=clko=0;
  HAL_GPIO_WritePin(RGB_LED_GPIO_Port, RGB_LED_Pin, GPIO_PIN_RESET);
}

void f_TTL(uint8_t k)
{
  // uchar i;
  uint8_t i;
  for (i = 0x80; i != 0; i >>= 1)
  {
    if (k & i) // 相同为1,不同为0

      f_1_TTL();
    else
      f_0_TTL();
  }
}
void URGB_ZT1(uint8_t RR, uint8_t GG, uint8_t BB)
{
  // uint i;
  uint32_t i;
  // Delay350us();
  delay_us(350);
  for (i = 0; i < 200; i++)
  {
    // 顺序为GRB，G->R,数据手册上写的，所以此处调换了RRGG
    f_TTL(GG);
    f_TTL(RR);
    f_TTL(BB);
  }
}
//
void URGB_ZT2(uint8_t RR1, uint8_t GG1, uint8_t BB1, uint8_t RR2, uint8_t GG2, uint8_t BB2)
{
  // uint i;
  uint32_t i;
  // Delay350us();
  delay_us(350);
  for (i = 0; i < 200; i++)
  {
    // 顺序为GRB，G->R,数据手册上写的，所以此处调换了RRGG
    f_TTL(GG1);
    f_TTL(RR1);
    f_TTL(BB1);
    f_TTL(GG2);
    f_TTL(RR2);
    f_TTL(BB2);
  }
}
//RGB随机变化
void RGB_suiji(void)
{
  int a1 = rand() % 10;
  int b1 = rand() % 10;
  int c1 = rand() % 10;
  int a2 = rand() % 10;
  int b2 = rand() % 10;
  int c2 = rand() % 10;
  URGB_ZT2(a1, b1, c1, a2, b2, c2);
  delay_ms(100);
  // RGB 颜色平滑变化
}

// 填写顺序R G B 数值
// B->R
// uint16_t s = 5 ;
// s: 变化速度,必须整除255.  [ 1,3,5,15,17,   <--MAX     51,85,255 ]
void RGB_LED(uint16_t s)
{
  RGB_RB(s);
  RGB_BG(s);
  RGB_GR(s);
}

void RGB_BR(uint16_t s)
{
  uint8_t r = 0, g = 0, b = 0;
  b = 255;
  // r (0->255)
  for (r = 0; r <= 255; r += s)
  {
    b -= s;
    URGB_ZT1(r, g, b);
    // 结束for循环
    if (b == 0)
    {
      return;
    }
  }
}
void RGB_RB(uint16_t s)
{
  uint8_t r = 255, g = 0, b = 0;
  for (b = 0; b <= 255; b += s)
  {
    r -= s;
    URGB_ZT1(r, g, b);
    // 结束for循环
    if (r == 0)
    {
      return;
    }
  }
}
void RGB_BG(uint16_t s)
{
  uint8_t r = 0, g = 0, b = 255;
  for (g = 0; g <= 255; g += s)
  {
    b -= s;
    URGB_ZT1(r, g, b);
    // 结束for循环
    if (b == 0)
    {
      return;
    }
  }
}
void RGB_GB(uint16_t s)
{
  uint8_t r = 0, g = 255, b = 0;
  for (b = 0; b <= 255; b += s)
  {
    g -= s;
    URGB_ZT1(r, g, b);
    // 结束for循环
    if (g == 0)
    {
      return;
    }
  }
}
void RGB_GR(uint16_t s)
{
  uint8_t r = 0, g = 255, b = 0;
  for (r = 0; r <= 255; r += s)
  {
    g -= s;
    URGB_ZT1(r, g, b);
    // 结束for循环
    if (g == 0)
    {
      return;
    }
  }
}
void RGB_RG(uint16_t s)
{

  {
    uint8_t r = 255, g = 0, b = 0;
    for (g = 0; g <= 255; g += s)
    {
      r -= s;
      URGB_ZT1(r, g, b);
      // 结束for循环
      if (r == 0)
      {
        return;
      }
    }
  }
}

void RGB_LED_flashing(void)
{
  URGB_ZT1(255, 0, 0);
  delay_ms(100);
  URGB_ZT1(0, 255, 0);
  delay_ms(100);
  URGB_ZT1(0, 0, 255);
  delay_ms(100);
}
void RGB_OFF(void)
{

  URGB_ZT1(13, 13, 13);
}
