# 智能血细胞检测系统设计 v3.0

## 项目简介

智能血细胞检测系统是一个基于 PyQt6 的显微镜图像采集与智能分析软件。支持大恒工业相机实时预览与采集、三轴电动位移台控制、图像配准与相位恢复（TIE），以及基于深度学习的血细胞智能检测。

## 项目目录结构

```
try_project/
├── main.py                         # 程序入口
├── requirements.txt                # 依赖清单
├── README_RUN.md                   # 本文件
├── cleanup_report.md               # 清理报告
│
├── frontend/                       # 前端界面
│   ├── main_window.py              # 主窗口
│   ├── widgets/                    # 界面组件
│   │   ├── image_viewer.py         # 图像显示控件
│   │   ├── video_player.py         # 视频播放控件
│   │   ├── detection_panel.py      # 智能检测页
│   │   ├── batch_panel.py          # 批量检测页
│   │   ├── statistics_panel.py     # 统计分析页
│   │   ├── export_panel.py         # 数据导出页
│   │   └── device_panel.py         # 设备控制页
│   └── styles/
│       └── app_style.qss           # 全局样式表
│
├── backend/                        # 后端服务
│   ├── detector.py                 # 检测模块
│   ├── detection_service.py        # 检测调度服务
│   ├── statistics_service.py       # 统计服务
│   ├── export_service.py           # 导出服务
│   ├── camera_service.py           # 相机服务封装
│   ├── motor_service.py            # 电机服务封装
│   └── image_process_service.py    # 图像处理服务封装
│
├── cameraControl.py                # 相机控制器（原始文件）
├── motor.py                        # 电机控制器（原始文件）
├── imageProcess.py                 # 图像处理（原始文件）
├── image.py                        # 低通滤波工具
├── MyUI.ui                         # 原始 UI 设计文件（参考）
│
├── resources/                      # 资源文件
│   ├── icons/
│   ├── themes/
│   └── placeholder/
│
├── results/                        # 检测结果
│   ├── image_results/              # 图片检测结果
│   ├── video_results/              # 视频检测结果
│   ├── folder_results/             # 批量检测结果
│   └── exports/                    # 导出数据
│
├── test_assets/                    # 测试资源
│   ├── test_cell_image.png
│   ├── test_cell_video.mp4
│   └── test_folder_images/
│
├── tests/                           # 自动化测试脚本
│   ├── run_tests.py                 # 后端模块测试
│   └── smoke_test_gui.py            # GUI 组件检查
│
├── gxipy/                          # 大恒相机 SDK
├── plugins/                        # Qt 平台插件
├── legacy/                         # 旧版文件备份
└── clean_archive_unused/           # 废弃文件归档
```

## conda 环境启动方式

```powershell
conda activate py312
cd D:\zy\zy\try_project
python --version
```

## 依赖安装命令

```powershell
conda activate py312
cd D:\zy\zy\try_project
pip install -r requirements.txt
```

如需使用真实模型推理，额外安装：
```powershell
pip install torch ultralytics onnxruntime
```

## 程序运行命令

```powershell
conda activate py312
cd D:\zy\zy\try_project
python main.py
```

## 模型选择方法

1. 启动程序后，点击右侧「智能检测」页签
2. 点击「选择模型」按钮
3. 选择模型文件（`.pt` / `.onnx` / `.pth`）
4. 加载成功后在状态栏显示提示
5. 未加载模型时自动进入占位检测模式

## 图片检测方法

1. 点击「智能检测」→「选择图片」，或拖放图片到左侧原始图像区
2. 点击「图片检测」按钮执行检测
3. 左侧上方显示原始图像，下方显示检测结果（带标注框）
4. 检测结果自动保存至 `results/image_results/`
5. 最近检测记录显示在智能检测页底部

## 图片检测结果预览方法

1. 在智能检测页底部「最近检测记录」列表点击记录
2. 使用「上一张」「下一张」按钮切换
3. 点击「打开目录」查看所有结果文件

## 视频检测方法

1. 点击右侧「视频检测」页签
2. 点击「选择视频文件」加载视频（mp4/avi/mov/mkv）
3. 点击「播放」开始播放
4. 点击「开始视频检测」进行边播放边检测
5. 左侧实时显示原始帧和检测结果帧

## 视频播放控制

- **播放**：开始播放视频
- **暂停**：暂停播放（可拖动进度条查看不同帧）
- **继续**：从暂停位置恢复播放
- **停止**：停止播放并回到第一帧
- **上一帧** / **下一帧**：逐帧查看
- **进度条拖拽**：拖动进度条跳转到指定帧，松开后自动刷新预览

## 视频进度条拖拽方法

1. 鼠标按住进度条滑块拖动
2. 松开后自动跳转到对应帧并更新预览
3. 暂停状态下也可拖拽

## 文件夹批量检测方法

1. 点击「批量检测」页签
2. 选择包含图片的文件夹（jpg/jpeg/png/bmp/tif）
3. 点击「批量检测」按钮
4. 使用后台线程异步处理，不阻塞界面
5. 进度条显示处理进度
6. 点击「停止批量检测」可随时中断
7. 结果保存至 `results/folder_results/`

## 文件夹检测结果预览方法

1. 批量检测完成后，在「检测结果预览」列表中点击结果项
2. 左侧上方显示原始图像，下方显示检测结果图
3. 使用「上一张」「下一张」切换
4. 点击「打开目录」查看所有结果文件

## 统计分析图表说明

点击「统计分析」页签，可查看：
- **文本摘要**：检测图片/视频帧/批量图片数量、目标总数、平均置信度、最近耗时
- **类别数量柱状图**：各血细胞类别（RBC/WBC/Platelet）的目标数量
- **任务类型饼图**：图片检测/视频检测/批量检测的占比
- **检测耗时折线图**：最近若干次检测的耗时变化趋势
- **置信度分布直方图**：所有检测结果的置信度分布
- 点击「刷新统计」更新图表
- 点击「清空统计」重置所有数据

## 检测数据导出方法

点击「数据导出」页签：
- **选择导出目录**：自定义导出文件的保存位置
- **导出 CSV**：UTF-8 编码，Excel 可直接打开
- **导出 JSON**：结构化数据，方便程序化处理
- **导出 Excel**：需要安装 openpyxl
- **打开导出目录**：查看所有导出文件
- **清空检测记录**：清空前需确认

导出内容包括：任务类型、文件名、原始路径、结果路径、检测时间、耗时、目标数量、类别名、置信度、bbox 坐标、模型路径、是否占位检测。

## 结果保存路径

```
results/
├── image_results/    # 图片检测结果
├── video_results/    # 视频检测结果
├── folder_results/   # 批量检测结果
└── exports/          # 导出数据 (CSV/JSON/Excel)
```

## 设备控制页说明

设备控制页采用卡片式布局（相机控制/电机控制/图像处理），通过隐藏的 QTreeWidget 适配层连接到原始控制器（cameraControl.py / motor.py / imageProcess.py），保留全部原有功能逻辑：

- **相机控制**：扫描相机、打开/关闭相机、预览开关、图像采集、曝光/增益设置、定时采集、实时预览小窗
- **电机控制**：串口扫描/开关、电机使能/关闭、三轴位置控制
- **图像处理**：清晰度显示、更新配准矩阵、图像配准、相位恢复

## 硬件未连接时的说明

- 相机功能：需要大恒 Galaxy SDK。SDK 不可用时界面正常启动，相机相关按钮保持可用但操作会提示错误
- 电机功能：需要串口连接。无串口时界面正常启动
- 硬件缺失不影响图片/视频/批量检测功能

## 校正预览和相位预览处理说明

经过代码分析：

| 功能 | 是否为空壳 | 判断依据 | 处理方式 |
|------|-----------|---------|---------|
| 校正预览 | **否** | `imageProcess.py:142` 将配准结果写入 `correct_plus`/`correct_minus` | 移至「图像处理」页，更名为「配准/校正结果」 |
| 相位预览 | **否** | `imageProcess.py:193` 将相位恢复结果写入 `label_focus`/`label_phase` | 移至「图像处理」页，更名为「相位恢复结果」 |

两个功能均有真实的算法输出绑定（相位相关配准 + TIE 相位恢复），不是空壳。

## fallback 占位检测模式说明

未加载模型时，系统自动进入占位检测模式：
1. 随机生成 1-3 个模拟血细胞检测框
2. 类别包括 RBC、WBC、Platelet
3. 置信度范围 0.70-0.95
4. 检测框根据图像尺寸合理生成
5. 状态栏提示"当前为占位检测模式"
6. 导出数据中标记 `占位检测=是`
7. 此模式仅用于界面流程测试

## 常见问题

**Q: 启动后界面卡死？**
A: 使用 `conda activate py312` 确保环境正确，检查 PyQt6 版本。

**Q: 字体显示异常/乱码？**
A: 检查系统是否安装 Microsoft YaHei UI 字体。Windows 10/11 默认已安装。

**Q: 图片检测没有结果？**
A: 检查图片格式是否支持，图片是否损坏。占位模式下始终有结果。

**Q: 视频播放闪烁？**
A: 大分辨率视频可能导致显示延迟，可尝试降低分辨率。

**Q: 导出 Excel 失败？**
A: 需要安装 `pip install openpyxl`，或先导出 CSV/JSON。

**Q: 设备控制页控件不对齐？**
A: 所有右侧页面已统一宽度(390px+)和边距(14px)。

## exe 打包方法

### 安装 PyInstaller
```powershell
pip install pyinstaller
```

### 基础打包命令
```powershell
cd D:\zy\zy\try_project
pyinstaller -F -w main.py -n 智能血细胞检测系统 `
  --add-data "frontend;frontend" `
  --add-data "backend;backend" `
  --add-data "resources;resources" `
  --add-data "cameraControl.py;." `
  --add-data "motor.py;." `
  --add-data "imageProcess.py;." `
  --add-data "image.py;." `
  --add-data "gxipy;gxipy" `
  --add-data "DxImageProc.dll;." `
  --add-data "GxIAPI.dll;." `
  --hidden-import PyQt6.QtCore `
  --hidden-import PyQt6.QtGui `
  --hidden-import PyQt6.QtWidgets `
  --hidden-import cv2 `
  --hidden-import skimage.registration `
  --hidden-import serial.tools.list_ports `
  --hidden-import matplotlib.backends.backend_qtagg
```

### 部署说明

打包后 exe 位于 `dist\智能血细胞检测系统.exe`

需复制到 dist 目录（与 exe 同级）：
- `results/`（自动创建，也可手动复制）
- 模型文件（可选，按需放置）
- `plugins/` 目录（Qt 平台插件）

### 注意事项
- `-w` 隐藏控制台，调试时去掉
- `-F` 单文件模式，启动较慢但便于分发
- 打包前清理 test_assets 和 clean_archive_unused

## 右侧设备控制页等宽适配说明

所有右侧页面（设备控制/智能检测/视频检测/批量检测/统计分析/数据导出/图像处理）：
- 统一页面宽度：通过 QTabWidget#RightControlTabs 设置 min-width: 390px
- 统一内边距：全部页面 margin: 14px
- 统一卡片样式：QGroupBox#ControlCard / QGroupBox#ChartCard
- 统一按钮尺寸：min-height: 34px, QSizePolicy.Expanding
- 统一输入框尺寸：min-height: 32px
- 设备控制页放入 QScrollArea，防止内容溢出
- 卡片间间距：12px
- 设备控制页三卡片（相机/电机/图像处理）宽度一致
## 2026-05-27 增量修复说明：设备控制与统计图表

### 设备控制页位置与按钮

设备控制页位于主窗口右侧 `QTabWidget` 的“设备控制”页，页面使用 `QScrollArea`，内部保持当前蓝白卡片式美化风格，分为“相机控制模块”“电机控制模块”“图像处理模块”三个等宽卡片。各卡片采用两列表单布局：左侧为固定宽度说明标签，右侧为等宽按钮、输入框、下拉框或复选框。

相机控制模块包含：扫描相机、打开相机、开启预览、图像采集、曝光时间(us)、相机增益(dB)、采集时间(s)、定时采集、关闭相机。扫描相机调用原相机枚举逻辑；打开相机调用原相机打开逻辑；开启预览和图像采集会将当前图像同步到左侧“原始图像”区域。未检测到相机或驱动不可用时提示“未检测到相机或相机驱动不可用”；相机打开或采集失败时提示“相机打开失败或硬件未连接”，不会闪退。

电机控制模块包含：串口号、扫描串口、打开串口、电机选择、电机使能、关闭电机、电机X、电机Y、电机Z。电机选择默认包含 `MotorX`、`MotorY`、`MotorZ`。电机使能和关闭电机连接原 `motor.py` 中的对应逻辑；如果关闭逻辑或硬件不可用，会提示“关闭电机逻辑未检测到或硬件未连接”。

### 串口扫描逻辑

当前默认采用“启动扫描一次 + 手动扫描刷新”的串口策略：程序启动时扫描一次串口，用户点击“扫描串口”时刷新串口下拉框。默认不是实时自动扫描，也不建议一直实时扫描串口，以免影响界面稳定性。如果后续确需实时扫描，可增加可选定时扫描开关。

### 图像处理流程

推荐使用流程：

1. 打开相机或加载图像。
2. 在左侧“原始图像”区域确认图像正常。
3. 点击“更新配准”，将当前图像或标定图作为配准参考。
4. 点击“图像配准”，执行图像配准或校正。
5. 查看“配准/校正结果”。
6. 输入“离焦距离(mm)”。
7. 点击“相位恢复”。
8. 查看“相位恢复结果”。

功能说明：更新配准用于更新或设置配准参考状态，通常在采集到清晰图像或标定图后使用；图像配准用于将当前图像与参考图像对齐，减少位移、偏差或校正误差；离焦距离是相位恢复算法所需参数，单位为 mm；相位恢复根据当前图像、配准结果和离焦距离等参数计算相位恢复结果。

当前旧算法中“配准/校正结果”和“相位恢复结果”存在真实输出绑定：图像配准会写入 `correct_plus`/`correct_minus` 预览区，相位恢复会写入 `label_focus`/`label_phase` 预览区；如果没有可用相机图像或未先执行配准，界面会给出状态栏或弹窗提示。

### 统计分析图表说明

统计分析页使用滚动区域和独立图表卡片，包含类别数量分布、任务类型占比、检测耗时趋势、置信度分布。刷新图表时会先清空旧 Figure 再重新绘制，避免旧图叠加。

“任务类型占比”已改为环形图：图中只显示百分比，类别名称放在底部图例中，避免标签挤在扇区周围导致字体重叠。中文字体使用 Microsoft YaHei / SimHei 回退，窗口宽度较小时仍保持图例、标题、百分比不互相遮挡。

类别数量柱状图会在标签较长或类别较多时旋转 x 轴标签；检测耗时趋势在记录较多时减少 x 轴刻度；置信度分布图调整标题、坐标轴和边距，避免文字互相覆盖。

### 硬件未连接提示

硬件按钮保持可见且可点击。没有相机、串口、电机或驱动不可用时，界面会提示对应的硬件不可用信息，程序不应闪退，也不会影响图片检测、视频检测、批量检测、统计分析和数据导出功能。
