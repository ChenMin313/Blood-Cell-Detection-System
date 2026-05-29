import serial
import serial.tools.list_ports
import threading
import time
from PyQt6.QtWidgets import QMessageBox, QPushButton, QComboBox, QLineEdit
from PyQt6.QtCore import QCoreApplication


class MotorController:
    def __init__(self, parent):
        self.parent = parent
        self.ser = None
        self.isSerialOpen = False

        self.dianjimax = 28400
        self.dianjimin = 0
        self.dianjiweizhiX_old = 19200
        self.dianjiweizhiX_now = 0
        self.dianjiweizhiY_old = 19200
        self.dianjiweizhiY_now = 0
        self.dianjiweizhiZ_old = 19200
        self.dianjiweizhiZ_now = 0

        parent_item = self.parent.treeWidget.topLevelItem(1)

        child_item_seialport = parent_item.child(0)
        self.comboBox_serial = QComboBox()
        self.parent.treeWidget.setItemWidget(child_item_seialport, 1, self.comboBox_serial)

        child_item_scan = parent_item.child(1)
        self.btn_serialScan = QPushButton("扫描串口")
        self.parent.treeWidget.setItemWidget(child_item_scan, 1, self.btn_serialScan)

        child_item_serialOn_Off = parent_item.child(2)
        self.btn_serialOn_Off = QPushButton("打开串口")
        self.parent.treeWidget.setItemWidget(child_item_serialOn_Off, 1, self.btn_serialOn_Off)

        child_item_motor = parent_item.child(3)
        self.comboBox_motorInit = QComboBox()
        self.comboBox_motorInit.addItem("MotorX")
        self.comboBox_motorInit.addItem("MotorY")
        self.comboBox_motorInit.addItem("MotorZ")
        self.parent.treeWidget.setItemWidget(child_item_motor, 1, self.comboBox_motorInit)

        child_item_motorInit = parent_item.child(4)
        self.btn_motorInit = QPushButton("电机使能")
        self.parent.treeWidget.setItemWidget(child_item_motorInit, 1, self.btn_motorInit)

        child_item_autoFocus = parent_item.child(5)
        self.btn_autoFocus = QPushButton("关闭电机")
        self.parent.treeWidget.setItemWidget(child_item_autoFocus, 1, self.btn_autoFocus)

        child_item_motor_x = parent_item.child(6)
        self.lineEdit_motor_x = QLineEdit()
        self.lineEdit_motor_x.setText(str(self.dianjiweizhiX_old))
        self.parent.treeWidget.setItemWidget(child_item_motor_x, 1, self.lineEdit_motor_x)

        child_item_motor_y = parent_item.child(7)
        self.lineEdit_motor_y = QLineEdit()
        self.lineEdit_motor_y.setText(str(self.dianjiweizhiY_old))
        self.parent.treeWidget.setItemWidget(child_item_motor_y, 1, self.lineEdit_motor_y)

        child_item_motor_z = parent_item.child(8)
        self.lineEdit_motor_z = QLineEdit()
        self.lineEdit_motor_z.setText(str(self.dianjiweizhiZ_old))
        self.parent.treeWidget.setItemWidget(child_item_motor_z, 1, self.lineEdit_motor_z)

        self.btn_serialScan.clicked.connect(self.serialScan)
        self.btn_serialOn_Off.clicked.connect(self.serialControl)
        self.btn_motorInit.clicked.connect(self.dianjiInit)
        self.btn_autoFocus.clicked.connect(self.autoFocus)
        self.lineEdit_motor_x.returnPressed.connect(self.dianjiX)
        self.lineEdit_motor_y.returnPressed.connect(self.dianjiY)
        self.lineEdit_motor_z.returnPressed.connect(self.dianjiZ)

        self.serialScan()

    def scan_ports(self):
        ports = serial.tools.list_ports.comports()
        available_ports = [port.device for port in ports]
        return available_ports

    def cleanUp(self):
        if self.isSerialOpen:
            try:
                self.serial_thread_running = False
                if self.serial_thread is not None:
                    self.serial_thread.join()
                self.ser.close()
                print("串口已关闭")
            except Exception as e:
                print(f"关闭串口时出现错误: {e}")
        QCoreApplication.quit()

    def read_serial(self):
        while self.serial_thread_running:
            if self.ser.in_waiting:
                data = self.ser.readline().decode('gbk', errors='ignore').strip()
                print(f"Received data: {data}")
            time.sleep(0.1)

    def serialScan(self):
        print("点击串口扫描按钮")
        self.comboBox_serial.clear()
        ports = self.scan_ports()
        for port in ports:
            self.comboBox_serial.addItem(port)

    def serialControl(self):
        print("点击串口开关按钮")
        if self.isSerialOpen:
            try:
                self.serial_thread_running = False
                if self.serial_thread is not None:
                    self.serial_thread.join()
                self.ser.close()
                self.isSerialOpen = False
                self.btn_serialOn_Off.setText("打开串口")
                print("串口已关闭")
            except Exception as e:
                QMessageBox.critical(self.parent, "错误", f"关闭串口失败: {e}")
        else:
            try:
                selectedPort = self.comboBox_serial.currentText()
                self.ser = serial.Serial(selectedPort, baudrate=115200, bytesize=8,
                                         parity='N', stopbits=1, timeout=1)
                self.isSerialOpen = True
                self.btn_serialOn_Off.setText("关闭串口")
                print(f"串口{selectedPort}已打开")
                self.serial_thread_running = True
                self.serial_thread = threading.Thread(target=self.read_serial)
                self.serial_thread.daemon = True
                self.serial_thread.start()
            except Exception as e:
                QMessageBox.critical(self.parent, "错误", f"打开串口失败: {e}")
                self.isSerialOpen = False

    def dianjiInit(self):
        try:
            print("点击电机使能按钮")
            if self.isSerialOpen:
                motor_name = self.comboBox_motorInit.currentText()
                if motor_name == 'MotorX':
                    self.ser.write("WJXEN\r\n".encode())
                    time.sleep(0.1)
                    self.lineEdit_motor_x.setText("19200")
                    self.dianjiweizhiX_old = 19200
                    print("初始化MotorX")
                elif motor_name == 'MotorY':
                    self.ser.write("WJYEN\r\n".encode())
                    time.sleep(0.1)
                    self.lineEdit_motor_y.setText("19200")
                    self.dianjiweizhiY_old = 19200
                    print("初始化MotorY")
                elif motor_name == 'MotorZ':
                    self.ser.write("WJXEN\r\n".encode())
                    time.sleep(0.1)
                    self.lineEdit_motor_z.setText("19200")
                    self.dianjiweizhiZ_old = 19200
                    print("初始化MotorZ")
            else:
                QMessageBox.critical(self.parent, "错误", "串口未打开无法初始化电机")
        except Exception as e:
            print("出现错误:", e)

    def autoFocus(self):
        try:
            print("点击电机关闭按钮")
            if self.isSerialOpen:
                motor_name = self.comboBox_motorInit.currentText()
                if motor_name == 'MotorX':
                    self.ser.write("WJXDN\r\n".encode())
                    time.sleep(0.1)
                    print("关闭电机MotorX")
                elif motor_name == 'MotorY':
                    self.ser.write("WJYDN\r\n".encode())
                    time.sleep(0.1)
                    print("关闭电机MotorY")
                elif motor_name == 'MotorZ':
                    self.ser.write("WJXDN\r\n".encode())
                    time.sleep(0.1)
                    print("关闭电机MotorZ")
            else:
                QMessageBox.critical(self.parent, "错误", "串口未打开无电机")
        except Exception as e:
            print("出现错误:", e)

    def dianjiX(self):
        if self.isSerialOpen:
            motor_x_value = int(self.lineEdit_motor_x.text())
            if self.dianjimin <= motor_x_value <= self.dianjimax:
                move_str = "WJX:" + format(motor_x_value) + "\r\n"
                self.ser.write(move_str.encode())
                print(f"已向串口发送：{move_str}")
            else:
                QMessageBox.warning(self.parent, "Warning", "X轴输入错误")
        else:
            QMessageBox.warning(self.parent, "Warning", "串口未打开")

    def dianjiY(self):
        if self.isSerialOpen:
            motor_y_value = int(self.lineEdit_motor_y.text())
            if self.dianjimin <= motor_y_value <= 28400:
                move_str = "WJY:" + format(motor_y_value) + "\r\n"
                self.ser.write(move_str.encode())
                print(f"已向串口发送：{move_str}")
            else:
                QMessageBox.warning(self.parent, "Warning", "Y轴输入错误")
        else:
            QMessageBox.warning(self.parent, "Warning", "串口未打开")

    def dianjiZ(self):
        if self.isSerialOpen:
            motor_z_value = int(self.lineEdit_motor_z.text())
            if 0 <= motor_z_value <= 40000:
                move_str = "WJX:" + format(motor_z_value) + "\r\n"
                self.ser.write(move_str.encode())
                print(f"已向串口发送：{move_str}")
            else:
                QMessageBox.warning(self.parent, "Warning", "Z轴输入错误")
        else:
            QMessageBox.warning(self.parent, "Warning", "串口未打开")
