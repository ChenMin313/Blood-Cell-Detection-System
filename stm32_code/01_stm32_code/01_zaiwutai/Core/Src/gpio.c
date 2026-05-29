/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file    gpio.c
  * @brief   This file provides code for the configuration
  *          of all used GPIO pins.
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2023 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */

/* Includes ------------------------------------------------------------------*/
#include "gpio.h"

/* USER CODE BEGIN 0 */
#include "usart.h"
#include "motor.h"
#include "tim.h"
/* USER CODE END 0 */

/*----------------------------------------------------------------------------*/
/* Configure GPIO                                                             */
/*----------------------------------------------------------------------------*/
/* USER CODE BEGIN 1 */
extern char numBuf1[10];
extern int num1;
extern char x_sw_status;
extern char y_sw_status;
/* USER CODE END 1 */

/** Configure pins as
        * Analog
        * Input
        * Output
        * EVENT_OUT
        * EXTI
*/
void MX_GPIO_Init(void)
{

  GPIO_InitTypeDef GPIO_InitStruct = {0};

  /* GPIO Ports Clock Enable */
  __HAL_RCC_GPIOC_CLK_ENABLE();
  __HAL_RCC_GPIOD_CLK_ENABLE();
  __HAL_RCC_GPIOA_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(LED0_GPIO_Port, LED0_Pin, GPIO_PIN_SET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOA, MOTOR2_DIR_Pin|MOTOR2_STEP_Pin, GPIO_PIN_RESET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(MOTOR2_EN_GPIO_Port, MOTOR2_EN_Pin, GPIO_PIN_SET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOB, LED1_Pin|LED2_Pin|MOTOR1_STEP_Pin|MOTOR1_DIR_Pin, GPIO_PIN_RESET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(MOTOR1_EN_GPIO_Port, MOTOR1_EN_Pin, GPIO_PIN_SET);

  /*Configure GPIO pin : PtPin */
  GPIO_InitStruct.Pin = LED0_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_HIGH;
  HAL_GPIO_Init(LED0_GPIO_Port, &GPIO_InitStruct);

  /*Configure GPIO pins : PAPin PAPin PAPin PAPin */
  GPIO_InitStruct.Pin = MOTOR2_SW1_Pin|MOTOR2_SW2_Pin|MOTOR1_SW1_Pin|MOTOR1_SW2_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_IT_FALLING;
  GPIO_InitStruct.Pull = GPIO_PULLUP;
  HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

  /*Configure GPIO pins : PAPin PAPin PAPin */
  GPIO_InitStruct.Pin = MOTOR2_DIR_Pin|MOTOR2_EN_Pin|MOTOR2_STEP_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_HIGH;
  HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);

  /*Configure GPIO pins : PBPin PBPin PBPin PBPin
                           PBPin */
  GPIO_InitStruct.Pin = LED1_Pin|LED2_Pin|MOTOR1_STEP_Pin|MOTOR1_EN_Pin
                          |MOTOR1_DIR_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_HIGH;
  HAL_GPIO_Init(GPIOB, &GPIO_InitStruct);

  /* EXTI interrupt init*/
  HAL_NVIC_SetPriority(EXTI0_IRQn, 3, 0);
  HAL_NVIC_EnableIRQ(EXTI0_IRQn);

  HAL_NVIC_SetPriority(EXTI1_IRQn, 3, 0);
  HAL_NVIC_EnableIRQ(EXTI1_IRQn);

  HAL_NVIC_SetPriority(EXTI15_10_IRQn, 3, 0);
  HAL_NVIC_EnableIRQ(EXTI15_10_IRQn);

}

/* USER CODE BEGIN 2 */
/**
  * 函数功能: 电机1(PB)限位开关 电机2(PA)限位开关 外部中断回调函数
  * 输入参数: GPIO_Pin：中断引脚
  * 返 回 值: 无
  * 说    明: 无
  */
void HAL_GPIO_EXTI_Callback(uint16_t GPIO_Pin)
{
	
	
  if(GPIO_Pin==MOTOR1_SW2_Pin)
  {
	  HAL_Delay(10);    /*用于消抖*/
  
    if(HAL_GPIO_ReadPin(MOTOR1_SW2_GPIO_Port,MOTOR1_SW2_Pin)==0)
    {
		//回归原点，关闭X电机使能
		
		set_motor1_en(0);
		
		set_motor1_dir(1);
		set_motor1_en(1);
		set_motor1_step(2560);
		set_motor1_en(0);
		x_sw_status=1;//回位时清除剩余脉冲
		
		//触发外部中断后 之前控制电机归零的脉冲没有走完，也就是定时器4开启关闭出现问题
		HAL_TIM_Base_Start (&htim4);
		
		UsartPrintf(huart1,"\r\n回归原点，关闭X电机使能\r\n");
		
    }
    __HAL_GPIO_EXTI_CLEAR_IT(MOTOR1_SW2_Pin);
  }

  if(GPIO_Pin==MOTOR2_SW1_Pin)
  {
	HAL_Delay(10);     /*用于消抖*/
    if(HAL_GPIO_ReadPin(MOTOR2_SW1_GPIO_Port,MOTOR2_SW1_Pin)==0)
    {
		//回归原点，关闭Y电机使能
		set_motor2_en(0);
		
		set_motor2_dir(0);
		set_motor2_en(1);
		set_motor2_step(2560);
		set_motor2_en(0);
		y_sw_status=1;//回位时清除剩余脉冲
		
		HAL_TIM_Base_Start (&htim4);
		UsartPrintf(huart1,"\r\n回归原点，关闭Y电机使能\r\n");
		
		
    }
    __HAL_GPIO_EXTI_CLEAR_IT(MOTOR2_SW1_Pin);
  }
  

}



/* USER CODE END 2 */
