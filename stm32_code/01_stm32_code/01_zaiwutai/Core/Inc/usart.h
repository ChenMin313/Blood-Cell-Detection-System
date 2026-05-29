/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file    usart.h
  * @brief   This file contains all the function prototypes for
  *          the usart.c file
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
/* Define to prevent recursive inclusion -------------------------------------*/
#ifndef __USART_H__
#define __USART_H__

#ifdef __cplusplus
extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/
#include "main.h"

/* USER CODE BEGIN Includes */

/* USER CODE END Includes */

extern UART_HandleTypeDef huart1;

extern UART_HandleTypeDef huart2;

/* USER CODE BEGIN Private defines */
#define USART1_REC_LEN  			200  		//定义最大接收字节数 200

	  	
extern u8  USART1_RX_BUF[USART1_REC_LEN]; 	//接收缓冲,最大USART_REC_LEN个字节.末字节为换行符 
extern u16 USART1_RX_STA;         			//接收状态标记	

#define RX1BUFFERSIZE   1 					//缓存大小
extern u8 aRx1Buffer[RX1BUFFERSIZE];			//HAL库USART接收Buffer
//###################################
#define USART2_REC_LEN  			200  		//定义最大接收字节数 200

	  	
extern u8  USART2_RX_BUF[USART2_REC_LEN]; 	//接收缓冲,最大USART_REC_LEN个字节.末字节为换行符 
extern u16 USART2_RX_STA;         			//接收状态标记	

#define RX2BUFFERSIZE   1 					//缓存大小
extern u8 aRx2Buffer[RX2BUFFERSIZE];			//HAL库USART接收Buffer

/* USER CODE END Private defines */

void MX_USART1_UART_Init(void);
void MX_USART2_UART_Init(void);

/* USER CODE BEGIN Prototypes */
void Usart_SendString(UART_HandleTypeDef huart, unsigned char *str, unsigned short len);
void UsartPrintf(UART_HandleTypeDef huart, char *fmt,...);
void USART1_RX_BUF_Clear(void);
void USART2_RX_BUF_Clear(void);
/* USER CODE END Prototypes */

#ifdef __cplusplus
}
#endif

#endif /* __USART_H__ */

