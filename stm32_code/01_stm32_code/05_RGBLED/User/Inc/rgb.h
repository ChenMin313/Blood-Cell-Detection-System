#ifndef RGB_RGB_H_
#define RGB_RGB_H_

#include "stm32f1xx_hal.h"
#include "main.h" 
#include "stdlib.h" 
#include "delay.h"

void f_0_TTL(void);
void f_1_TTL(void);
void f_TTL(uint8_t k);
void URGB_ZT1(uint8_t RR,uint8_t GG,uint8_t BB);//RGB颜色自定义
void URGB_ZT2(uint8_t RR1, uint8_t GG1 , uint8_t BB1, uint8_t RR2, uint8_t GG2 , uint8_t BB2);
void RGB_suiji(void);

void RGB_LED_flashing(void);//RGB闪烁
void RGB_LED(uint16_t s);//RGB缓慢变化
//RGB缓慢变化状态
void RGB_BR(uint16_t s);
void RGB_RB(uint16_t s);
void RGB_BG(uint16_t s);
void RGB_GB(uint16_t s);
void RGB_GR(uint16_t s);
void RGB_RG(uint16_t s);
void RGB_OFF(void);


#endif /* RGB_RGB_H_ */

