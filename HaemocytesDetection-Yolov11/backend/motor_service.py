"""
电机控制服务 - 封装 motor.MotorController
"""
import serial
import serial.tools.list_ports
import threading
import time
from PyQt6.QtWidgets import QMessageBox


class MotorService:
    def __init__(self):
        self.ser = None
        self.isSerialOpen = False
        self.serial_thread = None
        self.serial_thread_running = False

        self.dianjimax = 28400
        self.dianjimin = 0
        self.dianjiweizhiX_old = 19200
        self.dianjiweizhiY_old = 19200
        self.dianjiweizhiZ_old = 19200

    def scan_ports(self):
        ports = serial.tools.list_ports.comports()
        return [port.device for port in ports]

    def open_serial(self, port):
        try:
            self.ser = serial.Serial(port, baudrate=115200, bytesize=8,
                                     parity='N', stopbits=1, timeout=1)
            self.isSerialOpen = True
            self.serial_thread_running = True
            self.serial_thread = threading.Thread(target=self._read_serial, daemon=True)
            self.serial_thread.start()
            return True, f"串口 {port} 已打开"
        except Exception as e:
            self.isSerialOpen = False
            return False, f"打开串口失败: {e}"

    def close_serial(self):
        try:
            self.serial_thread_running = False
            if self.serial_thread is not None:
                self.serial_thread.join(timeout=1)
            if self.ser:
                self.ser.close()
            self.isSerialOpen = False
            return True, "串口已关闭"
        except Exception as e:
            return False, f"关闭串口失败: {e}"

    def _read_serial(self):
        while self.serial_thread_running:
            if self.ser and self.ser.in_waiting:
                data = self.ser.readline().decode('gbk', errors='ignore').strip()
                print(f"Received data: {data}")
            time.sleep(0.1)

    def motor_enable(self, motor_name):
        if not self.isSerialOpen:
            return False, "串口未打开"
        try:
            cmd_map = {
                'MotorX': ("WJXEN\r\n", 19200),
                'MotorY': ("WJYEN\r\n", 19200),
                'MotorZ': ("WJXEN\r\n", 19200),
            }
            if motor_name in cmd_map:
                cmd, pos = cmd_map[motor_name]
                self.ser.write(cmd.encode())
                time.sleep(0.1)
                return True, pos
        except Exception as e:
            return False, f"电机使能失败: {e}"
        return False, "未知电机"

    def motor_disable(self, motor_name):
        if not self.isSerialOpen:
            return False, "串口未打开"
        try:
            cmd_map = {
                'MotorX': "WJXDN\r\n",
                'MotorY': "WJYDN\r\n",
                'MotorZ': "WJXDN\r\n",
            }
            if motor_name in cmd_map:
                self.ser.write(cmd_map[motor_name].encode())
                time.sleep(0.1)
                return True, f"电机 {motor_name} 已关闭"
        except Exception as e:
            return False, f"电机关闭失败: {e}"
        return False, "未知电机"

    def move_motor(self, axis, value):
        if not self.isSerialOpen:
            return False, "串口未打开"
        try:
            value = int(value)
            if axis == 'X':
                if self.dianjimin <= value <= self.dianjimax:
                    self.ser.write(f"WJX:{value}\r\n".encode())
                    return True, f"X轴移动到 {value}"
            elif axis == 'Y':
                if self.dianjimin <= value <= self.dianjimax:
                    self.ser.write(f"WJY:{value}\r\n".encode())
                    return True, f"Y轴移动到 {value}"
            elif axis == 'Z':
                if 0 <= value <= 40000:
                    self.ser.write(f"WJX:{value}\r\n".encode())
                    return True, f"Z轴移动到 {value}"
            return False, "数值超出范围"
        except Exception as e:
            return False, f"移动失败: {e}"
