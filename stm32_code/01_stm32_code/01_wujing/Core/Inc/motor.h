/*
 * @Description: 
 * @Version: 1.0
 * @Autor: ysw
 * @Date: 2023-04-20 09:17:21
 * @LastEditors: ysw
 * @LastEditTime: 2023-04-20 09:22:59
 */
#ifndef __MOTOR_H
#define __MOTOR_H

#include "stm32f1xx_hal.h"


void set_motor1_Zero(void);
void set_motor1_Position(uint32_t position);

void set_motor2_Zero(void);
void set_motor2_Position(uint32_t position);

void set_motor1_en(uint8_t enable);
void set_motor1_dir(uint8_t DIR);
void set_motor1_step(uint32_t step);

void set_motor2_en(uint8_t enable);
void set_motor2_dir(uint8_t DIR);
void set_motor2_step(uint32_t step);





#endif /* __MAIN_H */




