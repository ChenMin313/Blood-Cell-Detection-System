#include "main.h"
#include "usart.h"
#include "gpio.h"
#include "motor.h"
#include "tim.h"

char x_sw_status=0;
char y_sw_status=0;

int startx = 0;//um
int endx = 28500;//um

int starty = 0;//um
int endy = 10000;//um

int stepx;
int stepy;

int local_x = 0;
int local_y = 0;

float umtostepx=1.28;//移动1微米需要1.28个脉冲
float umtostepy=1.28;


/**
  * @brief  步进电机1归零
  * @note   1——使能   0——关闭
  * @retval None
  */

void set_motor1_Zero()
{
	set_motor1_en(1);
	local_x=0;
	set_motor1_dir(0);
	set_motor1_step(40000);
}
void set_motor2_Zero()
{
	set_motor2_en(1);
	local_y=0;
	set_motor2_dir(1);
	set_motor2_step(40000);
}
/**
  * @brief  步进电机1在绝对坐标系位移
  * @note   1——使能   0——关闭
  * @retval None
  */


void set_motor1_Position(uint32_t position)//绝对坐标  坐标范围(0-20000) 2cm  20mm 20000um
{
	if((position>=startx) && (position <=endx))
    {
		int error = position-local_x;
        stepx= (int)(umtostepx*error);
        UsartPrintf(huart1,"lastx=%d ,S=%d,step=%d,error=%d\r\n",local_x,position,stepx,error);
        local_x = position;
		
		if(stepx<0)
		{
			set_motor1_en(1);
			stepx = -stepx;
			set_motor1_dir(0);
				//为了可以实现高精度的位移，可以使用16细分或者32细分 对于A4988测试  采用16细分进行操作
				//对于测试电机 步距角18° 螺距3mm  电机转一圈 滑块移动3mm
			set_motor1_step(stepx);
			set_motor1_en(0);

		} else
		{
			set_motor1_en(1);
			set_motor1_dir(1);
			set_motor1_step(stepx);
			set_motor1_en(0);
		}
    }
	
	
}
void set_motor2_Position(uint32_t position)//绝对坐标  坐标范围(0-20000)
{
	if((position>=starty) && (position <=endy))
    {
		int error = position-local_y;
        stepy= (int)(umtostepy*error);
        UsartPrintf(huart1,"lasty=%d ,S=%d,step=%d,error=%d\r\n",local_y,position,stepy,error);
        local_y = position;
		
		if(stepy<0)
		{
			set_motor2_en(1);
			stepy = -stepy;
			set_motor2_dir(1);
				//为了可以实现高精度的位移，可以使用16细分或者32细分 对于A4988测试  采用16细分进行操作
				//对于测试电机 步距角18° 螺距3mm  电机转一圈 滑块移动3mm
			set_motor2_step(stepy);
			set_motor2_en(0);

		} else
		{
			set_motor2_en(1);
			set_motor2_dir(0);
			set_motor2_step(stepy);
			set_motor2_en(0);
		}
    }
	
	
}

/**
  * @brief  使能步进电机1
  * @note   1——使能   0——关闭
  * @retval None
  */
void set_motor1_en(uint8_t enable)
{

    if(enable==0)
		HAL_GPIO_WritePin(MOTOR1_EN_GPIO_Port,MOTOR1_EN_Pin,GPIO_PIN_SET);
	else
		HAL_GPIO_WritePin(MOTOR1_EN_GPIO_Port,MOTOR1_EN_Pin,GPIO_PIN_RESET);
  
}
/**
  * @brief  切换步进电机1方向
  * @note   1——顺时针   0——逆时针
  * @retval None
  */
void set_motor1_dir(uint8_t DIR)//set_motor1_dir(1); 物镜往下  set_motor1_dir(0); 物镜往上
{
    
	if(DIR==0)
		HAL_GPIO_WritePin(MOTOR1_DIR_GPIO_Port,MOTOR1_DIR_Pin,GPIO_PIN_RESET);
	else
		HAL_GPIO_WritePin(MOTOR1_DIR_GPIO_Port,MOTOR1_DIR_Pin,GPIO_PIN_SET);
}
/**
  * @brief  设置步进电机1脉冲个数
  * @note   1——顺时针   0——逆时针
  * @retval None
  */
void set_motor1_step(uint32_t step)
{
    int count = 0;
    for (count = 0; count <step; count++)
    {
		HAL_GPIO_WritePin(MOTOR1_STEP_GPIO_Port,MOTOR1_STEP_Pin,GPIO_PIN_SET);
		HAL_Delay_us(50);
		HAL_GPIO_WritePin(MOTOR1_STEP_GPIO_Port,MOTOR1_STEP_Pin,GPIO_PIN_RESET);
		HAL_Delay_us(49);
		if(x_sw_status == 1)
		{
			step=0;
			x_sw_status=0;
			break;
		}
    }   
}


/**
  * @brief  使能步进电机2
  * @note   1——使能   0——关闭
  * @retval None
  */
void set_motor2_en(uint8_t enable)
{
	if(enable==0)
		HAL_GPIO_WritePin(MOTOR2_EN_GPIO_Port,MOTOR2_EN_Pin,GPIO_PIN_SET);
	else
		HAL_GPIO_WritePin(MOTOR2_EN_GPIO_Port,MOTOR2_EN_Pin,GPIO_PIN_RESET);
}
/**
  * @brief  切换步进电机2方向
  * @note   1——顺时针   0——逆时针
  * @retval None
  */
void set_motor2_dir(uint8_t DIR)
{
    
	if(DIR==0)
		HAL_GPIO_WritePin(MOTOR2_DIR_GPIO_Port,MOTOR2_DIR_Pin,GPIO_PIN_RESET);
	else
		HAL_GPIO_WritePin(MOTOR2_DIR_GPIO_Port,MOTOR2_DIR_Pin,GPIO_PIN_SET);
}
/**
  * @brief  设置步进电机2脉冲个数
  * @note   
  * @retval None
  */
void set_motor2_step(uint32_t step)
{
    int count = 0;
    for (count = 0; count <step; count++)
    {
		HAL_GPIO_WritePin(MOTOR2_STEP_GPIO_Port,MOTOR2_STEP_Pin,GPIO_PIN_SET);
		HAL_Delay_us(50);
		HAL_GPIO_WritePin(MOTOR2_STEP_GPIO_Port,MOTOR2_STEP_Pin,GPIO_PIN_RESET);
		HAL_Delay_us(49);
		if(y_sw_status == 1)
		{
			step=0;
			y_sw_status=0;
			break;
		}
    }   
}











