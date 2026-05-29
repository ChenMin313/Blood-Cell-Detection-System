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
#include "tim.h"
#include "usart.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
//OLED_U8G2_MODE=1:U8G2支持   OLED_U8G2_MODE=0:传统OLED函数
#define OLED_U8G2_MODE 1  //用来切换传统OLED函数操作或者U8G2支持

#include "LED.h"
#include "key.h"
#include "RGBLED.h"
//#include "motor.h"
//#include "encoder.h"
//#include "control.h"


#if OLED_U8G2_MODE==0
#include "oled.h"
#include "i2c.h"
#else
//#include "stm32_u8g2.h"
//#include "u8g2_test.h"
#endif

#include "uart.h"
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
void keytest(void);
void beep_test(void);
void RGBLED_test(void);
int Get_RandnomRange(int min, int max);
void oled_u8g2_test(void);

/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */
uint8_t beep_state=0;

#if OLED_U8G2_MODE!=0
//u8g2_t u8g2; // 它将包含一个显示器的所有数据
#endif


static float min(float a, float b, float c)
{
    float m;
    m = a < b ? a : b;
    return (m < c ? m : c);
}

static float max(float a, float b, float c)
{
    float m;
    m = a > b ? a : b;
    return (m > c ? m : c);
}

void rgb2hsv(uint8_t g, uint8_t r, uint8_t b, float *h, float *s, float *v)
{
    float red, green,blue;
    float cmax, cmin, delta;

    red =   (float)r / 255;
    green = (float)g / 255;
    blue =  (float)b / 255;

    cmax = max(red, green, blue);
    cmin = min(red, green, blue);
    delta = cmax - cmin;

    /* H */
    if(delta == 0)
    {
        *h = 0;
    }
    else
    {
        if(cmax == red)
        {
            if(green >= blue)
            {
                *h = 60 * ((green - blue) / delta);
            }
            else
            {
                *h = 60 * ((green - blue) / delta) + 360;
            }
        }
        else if(cmax == green)
        {
            *h = 60 * ((blue - red) / delta + 2);
        }
        else if(cmax == blue)
        {
            *h = 60 * ((red - green) / delta + 4);
        }
    }

    /* S */
    if(cmax == 0)
    {
        *s = 0;
    }
    else
    {
        *s = delta / cmax;
    }

    /* V */
    *v = cmax;
}
void hsv2rgb(float h, float s, float v, uint8_t *g, uint8_t *r, uint8_t *b)
{
    if(s == 0)
    {
        *r=*g=*b=v;
    }
    else
    {
        float H = h / 60;
        int hi = (int)H;
        float f = H - hi;
        float p = v * (1 - s);
        float q = v * (1 - f * s);
        float t = v * (1- (1 - f) * s);
        switch (hi) {
        case 0:
            *r = (int)(v * 255.0 + 0.5);
            *g = (int)(t * 255.0 + 0.5);
            *b = (int)(p * 255.0 + 0.5);
            break;
        case 1:
            *r = (int)(q * 255.0 + 0.5);
            *g = (int)(v * 255.0 + 0.5);
            *b = (int)(p * 255.0 + 0.5);
            break;
        case 2:
            *r = (int)(p * 255.0 + 0.5);
            *g = (int)(v * 255.0 + 0.5);
            *b = (int)(t * 255.0 + 0.5);
            break;
        case 3:
            *r = (int)(p * 255.0 + 0.5);
            *g = (int)(q * 255.0 + 0.5);
            *b = (int)(v * 255.0 + 0.5);
            break;
        case 4:
            *r = (int)(t * 255.0 + 0.5);
            *g = (int)(p * 255.0 + 0.5);
            *b = (int)(v * 255.0 + 0.5);
            break;
        case 5:
            *r = (int)(v * 255.0 + 0.5);
            *g = (int)(p * 255.0 + 0.5);
            *b = (int)(q * 255.0 + 0.5);
            break;
        default:
            break;
        }
    }
}


/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{
  /* USER CODE BEGIN 1 */
    int Speed_L,Speed_R;
//	u8 len;
    char *dataPtr = NULL;
    char numBuf[10];
    int num = 0;

    uint16_t led_count=0;

    //DelayUs(2000);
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
  MX_TIM1_Init();
  MX_TIM2_Init();
  MX_TIM3_Init();
  MX_TIM4_Init();
  /* USER CODE BEGIN 2 */
#if OLED_U8G2_MODE == 0
    IIC_Init();											//I2C总线初始化
    OLED_ClearScreen();
    OLED_DisChar16x16(0, 24, zhong);
    OLED_DisChar16x16(0, 40, yi);
    OLED_DisChar16x16(0, 56, wu);
    OLED_DisChar16x16(0, 72, lian);
    OLED_DisChar16x16(0, 88, wang);
    OLED_DisString8x16(2, 0, "China Mobile");
    OLED_DisString6x8(5, 0, "open.iot.10086.cn");
#else
//    u8g2Init(&u8g2);
//    u8g2_SetFont(&u8g2,u8g2_font_ncenB12_tf);
//    u8g2_DrawStr(&u8g2,10,32,"STM32 U8g2");//当前进度显示
//    u8g2_SendBuffer(&u8g2);//很重要
#endif

//    HAL_TIM_PWM_Start(&htim1, TIM_CHANNEL_4);//右轮电机
//    HAL_TIM_PWM_Start(&htim1, TIM_CHANNEL_1);//左轮电机

//    HAL_TIM_Encoder_Start(&htim2, TIM_CHANNEL_1); // 开启右轮编码器B
//    HAL_TIM_Encoder_Start(&htim2, TIM_CHANNEL_2); // 开启右轮编码器A

//    HAL_TIM_Encoder_Start(&htim3, TIM_CHANNEL_1); // 开启左轮编码器B
//    HAL_TIM_Encoder_Start(&htim3, TIM_CHANNEL_2); // 开启左轮编码器A

//    HAL_TIM_Base_Start_IT(&htim4);                // 使能定时器4中断

    //Set_index_RGB_LED(2,CORLOR_index[4],CORLOR_index[3]);
	uint8_t r=0XFF,g=0XFF,b=0XFF;
	uint8_t r1=0XFF,g1=0XFF,b1=0XFF;
	float h,s,v;
	
    //RGB转HSV
	rgb2hsv(g,r,b,&h,&s,&v);
	v=2000;    
	//HSV转RGB
	hsv2rgb(h,s,v,&g,&r,&b);
	
    //Set_index_RGB_LED(1,r1*256*256+g1*256+b1,r*256*256+g*256+b);
	
	Set_index_RGB_LED(1,0x000000,0xffffff);
	//HAL_GPIO_WritePin(GPIOB, RGBLED_Pin, GPIO_PIN_SET);
						  
  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
    while (1)
    {


        //ledtoggle(1000);
        //UsartPrintf(huart1,"中文code=%d\r\n",12);

        //u8g2测试
        //oled_u8g2_test();

        //按键扫描测试
        //keytest();

        //串口接收测试
//        if(USART_RX_STA&0x8000)
//        {
////			len=USART_RX_STA&0x3fff;//得到此次接收到的数据长度
////			UsartPrintf(huart1,"\r\n您发送的消息为:\r\n");
////			HAL_UART_Transmit(&huart1,(uint8_t*)USART_RX_BUF,len,1000);	//发送接收到的数据
////			while(__HAL_UART_GET_FLAG(&huart1,UART_FLAG_TC)!=SET);		//等待发送结束
////			UsartPrintf(huart1,"\r\n\r\n");//插入换行
////

//            dataPtr = strchr((const char *)USART_RX_BUF, '=');							//搜索':'

//            if(dataPtr != NULL)									//如果找到了
//            {
//                dataPtr++;

//                while(*dataPtr >= '0' && *dataPtr <= '9')		//判断是否是下发的命令控制数据
//                {
//                    numBuf[num++] = *dataPtr++;
//                }

//                num = atoi((const char *)numBuf);				//转为数值形式

//                if(strstr((char *)USART_RX_BUF, "PWM1"))				//搜索"redled"
//                {
//                    UsartPrintf(huart1,"PWM1:%d\r\n",num);//插入换行
//                    MotorControl(0,0,0);
//                    SetPointL=num;
//                    SetPointR=num;

//                }
//                if(strstr((char *)USART_RX_BUF, "PWM2"))				//搜索"redled"
//                {
//                    UsartPrintf(huart1,"PWM2:%d\r\n",num);//插入换行
//                    MotorControl(0,0,num);

//                }


//            }
//            if(strstr((char *)USART_RX_BUF, "STOP"))				//搜索"redled"
//            {
//                UsartPrintf(huart1,"STOP\r\n");//插入换行
//                MotorControl(2,0,0);
//            }


//            num=0;
//            memset(numBuf, 0, sizeof(numBuf));
//            USART_RX_STA=0;
//            memset(USART_RX_BUF, 0, sizeof(USART_RX_BUF));
//        }



		
        HAL_Delay(10);
        led_count++;
        if(led_count==50)
        {
				//Set_index_RGB_LED(1,0xffffff,0xffffff);
            //Set_index_RGB_LED(1,CORLOR_index[Get_RandnomRange(0,7)],CORLOR_index[Get_RandnomRange(0,7)]);

            //beep_test();
            led_count=0;
        }

    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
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

//获取指定范围[min, max]的随机数

void oled_u8g2_test()
{
#if OLED_U8G2_MODE!=0

//    u8g2_FirstPage(&u8g2);
//    do
//    {
//        draw(&u8g2);

//        u8g2DrawTest(&u8g2);
//    } while (u8g2_NextPage(&u8g2));

#endif
}

int Get_RandnomRange(int min, int max)
{
    return min +  rand()%(max-min+1);   //使数据位于某个范围
}

void RGBLED_test()
{
    Set_index_RGB_LED(2,0xff0000,0x00ffff);
    HAL_Delay(500);
    Set_index_RGB_LED(2,0x00ff00,0xffff00);
    HAL_Delay(500);
    Set_index_RGB_LED(2,0xffffff,0x000000);
    HAL_Delay(500);
    Set_index_RGB_LED(2,0x000000,0xffffff);
    HAL_Delay(500);
}

void beep_test()
{
    beep_state = PAin(12);
    PAout(12)=~beep_state;
}
void keytest()
{
    switch(Keyboard())
    {
    case KEY0DOWN:
        UsartPrintf(huart1, "按键0--单击\r\n");
        break;
    case KEY0DOUBLE:
        UsartPrintf(huart1, "按键0--双击\r\n");
        break;
    case KEY0DOWNLONG:
        UsartPrintf(huart1, "按键0--长按\r\n");
        break;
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
