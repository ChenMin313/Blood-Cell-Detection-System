# 项目清理报告 v3.1

## 更新日期
2026-05-27 (Phase 2 增量修复)

## Phase 2 修复范围
设备控制页连接原始控制器、批量检测多线程化、数据导出目录选择

## Phase 2 修改文件

| 文件 | 变更说明 |
|------|---------|
| `frontend/widgets/device_panel.py` | 重写：连接原始控制器（cameraControl/MotorController/ImageProcessing），通过隐藏 QTreeWidget 适配层兼容，保留卡片式 UI |
| `frontend/widgets/batch_panel.py` | 新增「停止批量检测」按钮，添加 batch_stop_clicked 信号 |
| `frontend/widgets/export_panel.py` | 新增「选择导出目录」按钮和当前目录显示标签，添加 choose_export_dir() 方法 |
| `frontend/main_window.py` | 批量检测改用 detection_service.detect_folder_async() (QThread)，新增 _on_batch_stop/_on_batch_progress/_on_batch_finished/_on_batch_error |
| `backend/detection_service.py` | BatchDetectWorker 添加 _running 标志和 stop() 方法；DetectionService 添加 stop_batch()；detect_folder_async 支持 error_callback 和 output_dir 参数 |
| `backend/export_service.py` | 新增 set_export_dir() 方法，支持自定义导出目录 |

## 保留未修改的核心文件

| 文件 | 说明 |
|------|------|
| `cameraControl.py` | 相机控制器原始逻辑，完全未修改 |
| `motor.py` | 电机控制器原始逻辑，完全未修改 |
| `imageProcess.py` | 图像处理原始逻辑，完全未修改 |
| `image.py` | 低通滤波工具，完全未修改 |

## Phase 2 目录整理

| 操作 | 说明 |
|------|------|
| 创建 `tests/` | 测试脚本统一目录 |
| 移动 `run_tests.py` → `tests/` | 后端模块测试脚本 |
| 移动 `smoke_test_gui.py` → `tests/` | GUI 组件冒烟测试 |

## Phase 1 清理范围（已完成）
全项目目录整理：前端/后端分离、废弃文件清理、残余代码归档

## 新增文件

| 文件 | 说明 |
|------|------|
| `frontend/__init__.py` | 前端包 |
| `frontend/widgets/__init__.py` | 组件包 |
| `frontend/main_window.py` | 主窗口（QSS 主题、左图像区、右功能Tab） |
| `frontend/widgets/image_viewer.py` | 图像显示控件（等比例缩放、拖放） |
| `frontend/widgets/video_player.py` | 视频播放控件（播放/暂停/继续/停止/帧导航/进度条） |
| `frontend/widgets/detection_panel.py` | 智能检测页（模型/图片/视频/记录预览） |
| `frontend/widgets/batch_panel.py` | 批量检测页（文件夹/进度/结果预览） |
| `frontend/widgets/statistics_panel.py` | 统计分析页（柱状图/饼图/折线图/直方图） |
| `frontend/widgets/export_panel.py` | 数据导出页（CSV/JSON/Excel） |
| `frontend/widgets/device_panel.py` | 设备控制页（卡片式：相机/电机/图像处理） |
| `frontend/styles/app_style.qss` | 全局样式表（字体/按钮/卡片/Tab/进度条等） |
| `backend/__init__.py` | 后端包 |
| `backend/detector.py` | 检测模块（YOLO/ONNX/PyTorch + fallback） |
| `backend/detection_service.py` | 检测调度服务（图片/视频/批量 QThread） |
| `backend/statistics_service.py` | 统计服务（图表数据整理） |
| `backend/export_service.py` | 导出服务（CSV/JSON/Excel） |
| `backend/camera_service.py` | 相机服务封装 |
| `backend/motor_service.py` | 电机服务封装 |
| `backend/image_process_service.py` | 图像处理服务封装（配准/相位恢复） |

## 修改文件

| 文件 | 变更说明 |
|------|---------|
| `main.py` | 重写为简洁入口，加载 QSS，启动 MainWindow |
| `requirements.txt` | 更新，标注必选/可选依赖 |
| `README_RUN.md` | 完整重写，包含所有功能说明 |
| `cleanup_report.md` | 本文件，更新为 v3.0 |

## 保留的关键文件（未修改）

| 文件 | 说明 |
|------|------|
| `cameraControl.py` | 相机控制器（原始逻辑完整保留） |
| `motor.py` | 电机/串口控制器（原始逻辑完整保留） |
| `imageProcess.py` | 图像处理模块（配准/相位恢复原始逻辑） |
| `image.py` | 低通滤波与傅里叶变换工具 |
| `MyUI.ui` | 原始 Qt Designer UI 文件（参考） |
| `transform_matrix.npy` | 配准变换矩阵 |
| `gxipy/` | 大恒相机 Python SDK |
| `DxImageProc.dll` | 大恒相机图像处理 DLL |
| `GxIAPI.dll` | 大恒相机 API DLL |
| `plugins/` | Qt 平台插件（打包时需要） |
| `image/` | 历史采集图像目录（用户数据） |

## 归档至 clean_archive_unused/ 的文件

| 文件 | 归档原因 |
|------|---------|
| `MyUI.py` | 旧版 pyuic5 生成的 UI 代码，已无引用 |
| `generate_test_assets.py` | 旧版测试工具脚本 |
| `run_tests.py` | 旧版测试脚本 |
| `test_core.py` | 旧版核心测试 |
| `test_core_output.txt` | 旧版测试输出 |
| `test_import.py` | 旧版导入测试 |
| `test_output.txt` | 旧版测试输出 |
| `ImgRegi_v2.m` | MATLAB 配准脚本（纯 Python 替代） |
| `image_registering.m` | MATLAB 配准脚本 |
| `focus.bmp` | 临时测试图像 |
| `img_minus.bmp` | 临时测试图像 |
| `img_plus.bmp` | 临时测试图像 |
| `phase.bmp` | 临时测试图像 |
| `phase.csv` | 临时测试数据 |
| `phase.tiff` | 临时测试图像 |

## 目录整理

| 操作 | 说明 |
|------|------|
| 创建 `frontend/` | 前端代码统一管理 |
| 创建 `frontend/widgets/` | 界面组件模块化 |
| 创建 `frontend/styles/` | QSS 样式独立文件 |
| 创建 `backend/` | 后端代码统一管理 |
| 创建 `resources/` | 资源文件（图标/主题/占位图） |
| 创建 `results/` | 检测结果输出 |
| 创建 `results/exports/` | 导出数据 |
| 创建 `test_assets/` | 测试资源 |
| 创建 `legacy/` | 旧版参考文件 |
| 保留 `gxipy/` | 相机 SDK |
| 保留 `plugins/` | Qt 平台插件 |
| 保留 `cameraControl.py` | 相机控制器原始文件 |
| 保留 `motor.py` | 电机控制器原始文件 |
| 保留 `imageProcess.py` | 图像处理原始文件 |
| 保留 `image.py` | 低通滤波工具 |

## 因硬件相关保留但未测试的文件

| 文件 | 原因 |
|------|------|
| `cameraControl.py` | 需要大恒相机硬件 + Galaxy SDK |
| `motor.py` | 需要串口电机硬件 |
| `gxipy/` | 大恒相机 SDK，无硬件无法测试 |
| `DxImageProc.dll` / `GxIAPI.dll` | 相机 DLL |
| `imageProcess.py` 中的配准/相位恢复 | 需要相机实时采集的双图像 |

## 无法确认用途的文件

| 文件 | 备注 |
|------|------|
| `transform_matrix.npy` | 配准矩阵，由 imageProcess.py 生成和使用，保留 |
| `plugins/` 目录 | Qt 平台插件，打包时可能依赖，保留 |

## 校正预览/相位预览判断结果

| 项目 | 是否空壳 | 判断依据 |
|------|---------|---------|
| 校正预览 | **否** | `imageProcess.py:142-143` — `image_display` 将图像配准结果写入 `correct_plus`/`correct_minus` |
| 相位预览 | **否** | `imageProcess.py:193-194` — `image_display` 将相位恢复结果写入 `label_focus`/`label_phase` |

处理方式：两个预览从左侧主工作区移至右侧「图像处理」页，更名为「配准/校正结果」和「相位恢复结果」，通过 ImageViewer 控件等比例显示。
