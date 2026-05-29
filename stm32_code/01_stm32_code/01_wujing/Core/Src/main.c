/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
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
#include "main.h"
#include "i2c.h"
#include "tim.h"
#include "usart.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include "motor.h"
//C库
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */
u8 len1;
char *dataPtr1 = NULL;
char numBuf1[10];
int num1 = 0;

u8 len2;
char *dataPtr2 = NULL;
char numBuf2[10];
int num2 = 0;

extern char x_sw_status;
/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/

/* USER CODE BEGIN PV */

/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
void SystemClock_Config(void);
/* USER CODE BEGIN PFP */
void HAL_Delay_us(uint16_t Delay);
/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */
void uart1_test(void);
/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{
  /* USER CODE BEGIN 1 */
    int status=0;
	
  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* Configure the system clock */
  SystemClock_Config();

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_USART1_UART_Init();
  MX_USART2_UART_Init();
  MX_TIM4_Init();
  MX_I2C2_Init();
  /* USER CODE BEGIN 2 */
	UsartPrintf(huart1,"系统启动\r\n");
	set_motor1_en(0);
	set_motor2_en(0);
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
    while (1)
    {
		
//		set_motor1_en(1);
//        set_motor1_dir(1);
//        set_motor1_step(12800);//1280->1mm
//        HAL_Delay(1000);
//	
//        set_motor1_dir(0);
//        set_motor1_step(12800);
//        HAL_Delay(1000);
//		set_motor1_en(0);
		uart1_test();

    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */

		HAL_Delay(10);
		

    }
  /* USER CODE END 3 */
}

/**
  * @brief System Clock Configuration
  * @retval None
  */
void SystemClock_Config(void)
{
  RCC_OscInitTypeDef RCC_OscInitStruct = {0};
  RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

  /** Initializes the RCC Oscillators according to the specified parameters
  * in the RCC_OscInitTypeDef structure.
  */
  RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
  RCC_OscInitStruct.HSEState = RCC_HSE_ON;
  RCC_OscInitStruct.HSEPredivValue = RCC_HSE_PREDIV_DIV1;
  RCC_OscInitStruct.HSIState = RCC_HSI_ON;
  RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
  RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
  RCC_OscInitStruct.PLL.PLLMUL = RCC_PLL_MUL9;
  if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK)
  {
    Error_Handler();
  }

  /** Initializes the CPU, AHB and APB buses clocks
  */
  RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK
                              |RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
  RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
  RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;
  RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV2;
  RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV1;

  if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_2) != HAL_OK)
  {
    Error_Handler();
  }
}

/* USER CODE BEGIN 4 */
void uart1_test()
{
	if(USART1_RX_STA&0x8000)
		{	
			//USART1_RX_STA=0;
			num1=0;
			memset(numBuf1, 0, strlen(numBuf1));
			
			len1=USART1_RX_STA&0x3fff;//得到此次接收到的数据长度
			//printf("\r\n您发送的消息为:\r\n");
			//UsartPrintf(huart1,"\r\n您发送的消息为:\r\n");
			//HAL_UART_Transmit(&huart1,(uint8_t*)USART1_RX_BUF,len1,1000);	//发送接收到的数据
			while(__HAL_UART_GET_FLAG(&huart1,UART_FLAG_TC)!=SET);		//等待发送结束
			
			//解析串口1数据 WJX:1000um Y:1000um （0-40000um） WJXEN启动电机 WJXDN关闭电机 WJXRST回原点
			
			dataPtr1 = strchr((const char *)USART1_RX_BUF, ':');							//搜索':'
			
			x_sw_status=0;//中断标志清除
			
			if(dataPtr1 != NULL)									//如果找到了
			{
				dataPtr1++;
				
				while(*dataPtr1 >= '0' && *dataPtr1 <= '9')		//判断是否是下发的命令控制数据
				{
					numBuf1[num1++] = *dataPtr1++;
				}
				
				num1 = atoi((const char *)numBuf1);				//转为数值形式
				
				if(strstr((char *)USART1_RX_BUF, "WJX"))				//搜索"redled"
				{
					
					UsartPrintf(huart1, "WJX=%d\r\n",num1);
					set_motor1_Position(num1);
//					set_motor1_dir(0);
//					set_motor1_step(2560);

				}
				if(strstr((char *)USART1_RX_BUF, "WJY"))				//搜索"redled"
				{
					
					UsartPrintf(huart1, "WJY=%d\r\n",num1);
					//set_motor2_Position(num1);
//					set_motor2_dir(0);
//					set_motor2_step(2560);

				}
			}
			if(strstr((char *)USART1_RX_BUF, "WJXEN"))				//搜索"redled"
			{
				
				UsartPrintf(huart1, "启动电机\r\n");
				set_motor1_en(1);
				//set_motor2_en(1);

			}
			if(strstr((char *)USART1_RX_BUF, "WJXDN"))				//搜索"redled"
			{
				
				UsartPrintf(huart1, "关闭电机\r\n");
				set_motor1_en(0);
				//set_motor2_en(0);

			}
			if(strstr((char *)USART1_RX_BUF, "WJXRST"))				//搜索"redled"
			{
				
				UsartPrintf(huart1, "归零\r\n");
				set_motor1_Zero();
			}
			
			num1=0;
			memset(numBuf1, 0, strlen(numBuf1));
			USART1_RX_BUF_Clear();
			//UsartPrintf(huart1,"\r\n\r\n");
		}
}
/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
    /* User can add his own implementation to report the HAL error return state */
    __disable_irq();
    while (1)
    {
    }
  /* USER CODE END Error_Handler_Debug */
}

#ifdef  USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
    /* User can add his own implementation to report the file name and line number,
       ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
